"""
vector_store.py
向量化与检索模块
使用 sentence-transformers 嵌入 + FAISS 向量数据库
支持持久化保存与加载，避免重复处理
"""

import os
import pickle
import hashlib
from pathlib import Path
from typing import List, Tuple

# ── 依赖检查 ───────────────────────────────────────────────────────────────────
try:
    import numpy as np
except ImportError:
    raise ImportError("请运行: pip install numpy")

try:
    import faiss
except ImportError:
    raise ImportError("请运行: pip install faiss-cpu")

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    raise ImportError("请运行: pip install sentence-transformers")

from pdf_loader import TextChunk


# ══════════════════════════════════════════════════════════════════════════════
#  配置
# ══════════════════════════════════════════════════════════════════════════════

# 多语言模型，支持中英文，模型大小约 120MB，首次运行自动下载
DEFAULT_EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# 索引持久化目录
INDEX_DIR = Path(".vector_cache")


# ══════════════════════════════════════════════════════════════════════════════
#  向量存储类
# ══════════════════════════════════════════════════════════════════════════════

class VectorStore:
    """
    封装 FAISS 索引 + 原始文本块的向量数据库

    工作流程:
    1. embed()   → 将文本块列表转为 numpy 向量矩阵
    2. build()   → 用 FAISS IndexFlatIP（内积/余弦相似度）建索引
    3. search()  → 给定查询文本，返回 Top-K 最相关文本块
    4. save()/load() → 持久化到磁盘
    """

    def __init__(self, model_name: str = DEFAULT_EMBED_MODEL):
        print(f"[VectorStore] 加载嵌入模型: {model_name}")
        print("[VectorStore] 首次运行将自动下载模型（约 120MB），请耐心等待...")
        self.model = SentenceTransformer(model_name)
        self.index: faiss.Index = None
        self.chunks: List[TextChunk] = []
        self.model_name = model_name

    # ── 构建索引 ──────────────────────────────────────────────────────────────

    def build_from_chunks(self, chunks: List[TextChunk], batch_size: int = 64) -> None:
        """
        将文本块列表向量化并构建 FAISS 索引。

        参数:
            chunks: 来自 pdf_loader 的 TextChunk 列表
            batch_size: 每批编码数量，内存不足时可调小

        注意:
            使用 L2 归一化后的内积 = 余弦相似度，比欧氏距离更适合文本检索
        """
        if not chunks:
            raise ValueError("文本块列表为空，请检查 PDF 是否能正常提取文本")

        self.chunks = chunks
        texts = [c.text for c in chunks]

        print(f"[VectorStore] 正在向量化 {len(texts)} 个文本块...")
        
        # encode 返回 numpy float32 矩阵，show_progress_bar 显示进度
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True,   # 归一化，使内积等于余弦相似度
        )

        dim = embeddings.shape[1]
        print(f"[VectorStore] 向量维度: {dim}")

        # FAISS IndexFlatIP: 精确内积搜索（无近似损失，适合中小规模数据）
        # 数据量 > 100万条时建议改用 IndexIVFFlat 加速
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(embeddings.astype(np.float32))
        print(f"[VectorStore] 索引构建完成，共 {self.index.ntotal} 条向量")

    # ── 检索 ──────────────────────────────────────────────────────────────────

    def search(self, query: str, top_k: int = 4) -> List[Tuple[TextChunk, float]]:
        """
        检索与查询最相关的 Top-K 文本块。

        返回: [(TextChunk, score), ...]，score 为余弦相似度 (0~1)，越高越相关
        """
        if self.index is None or self.index.ntotal == 0:
            raise RuntimeError("索引为空，请先调用 build_from_chunks()")

        # 查询向量化（同样归一化）
        q_vec = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,
        ).astype(np.float32)

        # FAISS 搜索
        scores, indices = self.index.search(q_vec, min(top_k, self.index.ntotal))

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0:  # FAISS 用 -1 表示无效结果
                results.append((self.chunks[idx], float(score)))

        return results

    # ── 持久化 ────────────────────────────────────────────────────────────────

    def save(self, cache_key: str) -> None:
        """将 FAISS 索引和文本块保存到磁盘"""
        INDEX_DIR.mkdir(exist_ok=True)
        prefix = INDEX_DIR / cache_key

        faiss.write_index(self.index, str(prefix) + ".faiss")
        with open(str(prefix) + ".chunks", "wb") as f:
            pickle.dump(self.chunks, f)

        print(f"[VectorStore] 索引已保存至 {prefix}.faiss")

    def load(self, cache_key: str) -> bool:
        """
        从磁盘加载缓存索引。
        返回 True 表示加载成功，False 表示缓存不存在
        """
        prefix = INDEX_DIR / cache_key
        faiss_path = str(prefix) + ".faiss"
        chunks_path = str(prefix) + ".chunks"

        if not (os.path.exists(faiss_path) and os.path.exists(chunks_path)):
            return False

        self.index = faiss.read_index(faiss_path)
        with open(chunks_path, "rb") as f:
            self.chunks = pickle.load(f)

        print(f"[VectorStore] 从缓存加载索引，共 {self.index.ntotal} 条向量")
        return True


# ══════════════════════════════════════════════════════════════════════════════
#  工具函数
# ══════════════════════════════════════════════════════════════════════════════

def compute_cache_key(pdf_bytes: bytes, chunk_size: int, overlap: int) -> str:
    """
    根据 PDF 内容 + 分块参数生成唯一缓存键（MD5 哈希）
    只要 PDF 内容或参数改变，就会触发重新索引
    """
    content = pdf_bytes + f"{chunk_size}_{overlap}".encode()
    return hashlib.md5(content).hexdigest()[:16]

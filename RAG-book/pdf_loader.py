"""
pdf_loader.py
PDF 加载与文本分块模块
支持中文 PDF，自动清洗、分块，附加元数据（页码、来源）
"""

import re
from pathlib import Path
from typing import List, Dict, Any

# ── 依赖检查 ───────────────────────────────────────────────────────────────────
try:
    import pdfplumber
except ImportError:
    raise ImportError("请运行: pip install pdfplumber")


# ══════════════════════════════════════════════════════════════════════════════
#  核心数据结构
# ══════════════════════════════════════════════════════════════════════════════

class TextChunk:
    """单个文本块，携带来源元数据"""

    def __init__(self, text: str, metadata: Dict[str, Any]):
        self.text = text
        self.metadata = metadata  # {"source": "xxx.pdf", "page": 3, "chunk_id": 7}

    def __repr__(self):
        return f"TextChunk(len={len(self.text)}, page={self.metadata.get('page')})"


# ══════════════════════════════════════════════════════════════════════════════
#  PDF 提取
# ══════════════════════════════════════════════════════════════════════════════

def extract_text_from_pdf(pdf_path: str) -> List[Dict[str, Any]]:
    """
    使用 pdfplumber 提取每页文本。
    返回: [{"page": 1, "text": "..."}, ...]

    常见错误：
    - 扫描版 PDF（无文字层）→ 文本为空 → 建议改用 OCR（如 pytesseract）
    - 加密 PDF → pdfplumber 会抛出异常 → 需先用 pikepdf 解密
    """
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            raw = page.extract_text() or ""
            cleaned = _clean_text(raw)
            if cleaned.strip():  # 跳过空页
                pages.append({"page": i, "text": cleaned})
    return pages


def _clean_text(text: str) -> str:
    """
    清洗文本：
    1. 去除多余空白行
    2. 修复中文段落被换行符截断的问题（中文行末不加空格）
    3. 保留段落间空行作为分段依据
    """
    # 统一换行符
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    lines = text.split("\n")
    result = []
    buffer = ""

    for line in lines:
        line = line.strip()
        if not line:
            # 空行 = 段落边界
            if buffer:
                result.append(buffer)
                buffer = ""
        else:
            # 中文行合并：若上一行末尾是中文字符，直接拼接；否则加空格
            if buffer:
                last_char = buffer[-1]
                if _is_cjk(last_char) and _is_cjk(line[0]):
                    buffer += line
                else:
                    buffer += " " + line
            else:
                buffer = line

    if buffer:
        result.append(buffer)

    return "\n\n".join(result)


def _is_cjk(char: str) -> bool:
    """判断字符是否为中日韩文字"""
    cp = ord(char)
    return (
        0x4E00 <= cp <= 0x9FFF   # CJK 统一汉字
        or 0x3400 <= cp <= 0x4DBF  # CJK 扩展A
        or 0xF900 <= cp <= 0xFAFF  # CJK 兼容汉字
    )


# ══════════════════════════════════════════════════════════════════════════════
#  文本分块
# ══════════════════════════════════════════════════════════════════════════════

def split_into_chunks(
    pages: List[Dict[str, Any]],
    source_name: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> List[TextChunk]:
    """
    滑动窗口分块策略：
    - chunk_size：每块最大字符数（中文约 500~700 个汉字）
    - overlap：相邻块重叠字符数，保证语义连续性

    优先在段落边界（双换行）处切割，避免语义断裂。
    """
    chunks: List[TextChunk] = []
    chunk_id = 0

    for page_info in pages:
        page_num = page_info["page"]
        text = page_info["text"]

        # 按段落预切割，再滑动合并
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        
        current = ""
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # 如果加入当前段落后超出 chunk_size，先保存当前块
            if len(current) + len(para) > chunk_size and current:
                chunks.append(TextChunk(
                    text=current.strip(),
                    metadata={"source": source_name, "page": page_num, "chunk_id": chunk_id}
                ))
                chunk_id += 1
                # overlap：保留末尾 overlap 个字符作为下一块开头
                current = current[-overlap:] + para if len(current) > overlap else para
            else:
                current = (current + "\n\n" + para).strip() if current else para

        # 页面最后剩余内容
        if current.strip():
            chunks.append(TextChunk(
                text=current.strip(),
                metadata={"source": source_name, "page": page_num, "chunk_id": chunk_id}
            ))
            chunk_id += 1
            current = ""

    return chunks


# ══════════════════════════════════════════════════════════════════════════════
#  对外接口
# ══════════════════════════════════════════════════════════════════════════════

def load_and_chunk_pdf(
    pdf_path: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> List[TextChunk]:
    """
    一站式接口：PDF → 清洗 → 分块

    参数:
        pdf_path: PDF 文件路径
        chunk_size: 每块最大字符数
        overlap: 相邻块重叠字符数

    返回:
        List[TextChunk]，每块携带 source/page/chunk_id 元数据
    """
    source_name = Path(pdf_path).name
    print(f"[PDF Loader] 正在读取: {source_name}")

    pages = extract_text_from_pdf(pdf_path)
    print(f"[PDF Loader] 共提取 {len(pages)} 页有效内容")

    chunks = split_into_chunks(pages, source_name, chunk_size, overlap)
    print(f"[PDF Loader] 生成 {len(chunks)} 个文本块 (chunk_size={chunk_size}, overlap={overlap})")

    return chunks


# ══════════════════════════════════════════════════════════════════════════════
#  调试入口
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "test.pdf"
    chunks = load_and_chunk_pdf(path)
    for c in chunks[:3]:
        print("─" * 60)
        print(f"[Page {c.metadata['page']} | Chunk #{c.metadata['chunk_id']}]")
        print(c.text[:200], "...")

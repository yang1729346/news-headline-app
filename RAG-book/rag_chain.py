"""
rag_chain.py
RAG 核心链路：检索 + 提示词构造 + LLM 生成
支持三种 LLM 后端：
  1. Ollama 本地模型（推荐，免费，支持 Qwen/Llama 等）
  2. OpenAI 兼容 API（任何支持 /v1/chat/completions 的服务）
  3. Anthropic Claude API（通过 claude.ai 环境的内置密钥）
"""

import os
import time
from typing import List, Tuple, Generator
from dataclasses import dataclass

from vector_store import VectorStore
from pdf_loader import TextChunk


# ══════════════════════════════════════════════════════════════════════════════
#  数据结构
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class RAGResult:
    """RAG 问答结果"""
    question: str
    answer: str
    sources: List[Tuple[TextChunk, float]]   # [(chunk, score), ...]
    elapsed_sec: float


# ══════════════════════════════════════════════════════════════════════════════
#  提示词构建
# ══════════════════════════════════════════════════════════════════════════════

SYSTEM_PROMPT = """你是一个专业的图书问答助手。请严格基于以下从书中检索到的内容来回答用户的问题。

规则：
1. 只使用提供的【书中内容】作为回答依据，不要引入书外知识。
2. 如果检索内容中没有足够信息，请明确回答："书中未找到与该问题直接相关的内容。"
3. 回答要准确、简洁，并适当引用书中原文来支撑观点。
4. 如果问题涉及多个方面，请分点列出。
5. 使用中文回答。"""


def build_prompt(question: str, context_chunks: List[Tuple[TextChunk, float]]) -> str:
    """
    将检索到的文本块组合为带上下文的提示词。

    格式：
    【书中内容】
    [第 X 页，相关度 Y%]
    <文本内容>
    ...
    【用户问题】
    <question>
    """
    context_parts = []
    for i, (chunk, score) in enumerate(context_chunks, 1):
        page = chunk.metadata.get("page", "?")
        relevance = int(score * 100)
        context_parts.append(
            f"[片段 {i} | 第 {page} 页 | 相关度 {relevance}%]\n{chunk.text}"
        )

    context_text = "\n\n---\n\n".join(context_parts)

    return f"""【书中内容】

{context_text}

---

【用户问题】
{question}

请基于以上书中内容回答问题："""


# ══════════════════════════════════════════════════════════════════════════════
#  LLM 客户端抽象
# ══════════════════════════════════════════════════════════════════════════════

class BaseLLMClient:
    """LLM 客户端基类"""

    def chat(self, system: str, user: str) -> str:
        raise NotImplementedError

    def stream_chat(self, system: str, user: str) -> Generator[str, None, None]:
        """流式输出（可选实现）"""
        yield self.chat(system, user)


class OllamaClient(BaseLLMClient):
    """
    Ollama 本地 LLM 客户端
    前提：已安装 Ollama 并拉取模型
    安装：https://ollama.ai
    拉取：ollama pull qwen2:7b
    """

    def __init__(self, model: str = "qwen2:7b", base_url: str = "http://localhost:11434"):
        try:
            import ollama as _ollama
            self._ollama = _ollama
        except ImportError:
            raise ImportError("请运行: pip install ollama")
        self.model = model
        self.base_url = base_url
        print(f"[LLM] Ollama 客户端初始化，模型: {model}")

    def chat(self, system: str, user: str) -> str:
        try:
            response = self._ollama.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            return response["message"]["content"]
        except Exception as e:
            if "connection" in str(e).lower():
                raise ConnectionError(
                    f"无法连接到 Ollama 服务（{self.base_url}）。\n"
                    "请确认：\n"
                    "1. 已安装 Ollama: https://ollama.ai\n"
                    "2. 服务正在运行: ollama serve\n"
                    f"3. 模型已下载: ollama pull {self.model}"
                ) from e
            raise

    def stream_chat(self, system: str, user: str) -> Generator[str, None, None]:
        """Ollama 流式输出"""
        stream = self._ollama.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            stream=True,
        )
        for chunk in stream:
            content = chunk["message"]["content"]
            if content:
                yield content


class OpenAICompatClient(BaseLLMClient):
    """
    OpenAI 兼容 API 客户端
    适用于：OpenAI、DeepSeek、Moonshot (Kimi)、智谱 AI、阿里云百炼 等
    配置方式：设置环境变量 OPENAI_API_KEY 和 OPENAI_BASE_URL
    """

    def __init__(
        self,
        model: str = None,
        api_key: str = None,
        base_url: str = None,
    ):
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("请运行: pip install openai")

        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        resolved_key = api_key or os.getenv("OPENAI_API_KEY", "")
        resolved_url = base_url or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

        if not resolved_key:
            raise ValueError(
                "缺少 API Key。请设置环境变量 OPENAI_API_KEY，\n"
                "或在 Streamlit 侧边栏中输入 API Key。"
            )

        self.client = OpenAI(api_key=resolved_key, base_url=resolved_url)
        print(f"[LLM] OpenAI 兼容客户端初始化，模型: {self.model}, URL: {resolved_url}")

    def chat(self, system: str, user: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.3,   # 较低温度，减少幻觉
            max_tokens=2000,
        )
        return response.choices[0].message.content

    def stream_chat(self, system: str, user: str) -> Generator[str, None, None]:
        """OpenAI 流式输出"""
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.3,
            max_tokens=2000,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta


class AnthropicClient(BaseLLMClient):
    """
    Anthropic Claude API 客户端
    配置：设置环境变量 ANTHROPIC_API_KEY
    """

    def __init__(self, model: str = "claude-3-5-haiku-20241022", api_key: str = None):
        try:
            import anthropic
        except ImportError:
            raise ImportError("请运行: pip install anthropic")

        resolved_key = api_key or os.getenv("ANTHROPIC_API_KEY", "")
        if not resolved_key:
            raise ValueError("缺少 ANTHROPIC_API_KEY 环境变量")

        self.client = anthropic.Anthropic(api_key=resolved_key)
        self.model = model
        print(f"[LLM] Anthropic 客户端初始化，模型: {model}")

    def chat(self, system: str, user: str) -> str:
        message = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return message.content[0].text

    def stream_chat(self, system: str, user: str) -> Generator[str, None, None]:
        with self.client.messages.stream(
            model=self.model,
            max_tokens=2000,
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as stream:
            for text in stream.text_stream:
                yield text


# ══════════════════════════════════════════════════════════════════════════════
#  RAG 主链路
# ══════════════════════════════════════════════════════════════════════════════

class RAGChain:
    """
    RAG 完整链路：检索 → 提示词构建 → LLM 生成

    使用示例：
        store = VectorStore()
        store.build_from_chunks(chunks)
        chain = RAGChain(store, llm_client)
        result = chain.query("什么是价值投资？")
        print(result.answer)
    """

    def __init__(
        self,
        vector_store: VectorStore,
        llm_client: BaseLLMClient,
        top_k: int = 4,
        min_score: float = 0.2,   # 低于此相关度的结果将被过滤
    ):
        self.store = vector_store
        self.llm = llm_client
        self.top_k = top_k
        self.min_score = min_score

    def query(self, question: str) -> RAGResult:
        """
        完整 RAG 查询（非流式）

        步骤：
        1. 向量检索 Top-K 相关块
        2. 过滤低相关度结果
        3. 构建提示词
        4. LLM 生成回答
        """
        start = time.time()

        # Step 1: 检索
        raw_results = self.store.search(question, top_k=self.top_k)

        # Step 2: 过滤（相关度过低则可能是不相关问题）
        filtered = [(c, s) for c, s in raw_results if s >= self.min_score]

        if not filtered:
            # 完全无相关内容
            return RAGResult(
                question=question,
                answer="书中未找到与该问题相关的内容。请换一种提问方式，或确认该问题是否在本书范围内。",
                sources=[],
                elapsed_sec=time.time() - start,
            )

        # Step 3: 构建提示词
        prompt = build_prompt(question, filtered)

        # Step 4: LLM 生成
        answer = self.llm.chat(system=SYSTEM_PROMPT, user=prompt)

        return RAGResult(
            question=question,
            answer=answer,
            sources=filtered,
            elapsed_sec=time.time() - start,
        )

    def stream_query(
        self, question: str
    ) -> Tuple[Generator[str, None, None], List[Tuple[TextChunk, float]]]:
        """
        流式 RAG 查询
        返回 (文字流生成器, 来源列表)
        在 Streamlit 中用 st.write_stream() 消费生成器
        """
        # 检索（同步）
        raw_results = self.store.search(question, top_k=self.top_k)
        filtered = [(c, s) for c, s in raw_results if s >= self.min_score]

        if not filtered:
            def _empty():
                yield "书中未找到与该问题相关的内容。请换一种提问方式，或确认该问题是否在本书范围内。"
            return _empty(), []

        prompt = build_prompt(question, filtered)

        return self.llm.stream_chat(system=SYSTEM_PROMPT, user=prompt), filtered


# ══════════════════════════════════════════════════════════════════════════════
#  工厂函数
# ══════════════════════════════════════════════════════════════════════════════

def create_llm_client(
    backend: str,
    model: str = None,
    api_key: str = None,
    base_url: str = None,
) -> BaseLLMClient:
    """
    LLM 客户端工厂

    backend 选项：
        "ollama"    - 本地 Ollama（免费，需本地安装）
        "openai"    - OpenAI API（需 API Key）
        "deepseek"  - DeepSeek API（需 API Key，兼容 OpenAI）
        "anthropic" - Anthropic Claude API（需 API Key）
    """
    backend = backend.lower()

    if backend == "ollama":
        return OllamaClient(model=model or "qwen2:7b")

    elif backend in ("openai", "deepseek", "moonshot", "zhipu", "compatible"):
        # DeepSeek、Moonshot 等均兼容 OpenAI 接口
        preset_urls = {
            "deepseek": "https://api.deepseek.com/v1",
            "moonshot": "https://api.moonshot.cn/v1",
            "zhipu":    "https://open.bigmodel.cn/api/paas/v4",
        }
        resolved_url = base_url or preset_urls.get(backend, "https://api.openai.com/v1")
        default_models = {
            "deepseek": "deepseek-chat",
            "moonshot": "moonshot-v1-8k",
            "zhipu":    "glm-4-flash",
        }
        resolved_model = model or default_models.get(backend, "gpt-4o-mini")
        return OpenAICompatClient(model=resolved_model, api_key=api_key, base_url=resolved_url)

    elif backend == "anthropic":
        return AnthropicClient(model=model or "claude-3-5-haiku-20241022", api_key=api_key)

    else:
        raise ValueError(f"不支持的 LLM 后端: {backend}。可选: ollama, openai, deepseek, anthropic")

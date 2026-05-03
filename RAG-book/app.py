"""
app.py
Streamlit 主应用：电子书智能问答机器人
功能：PDF 上传 → 向量索引构建（带缓存）→ 对话式问答 → 来源展示
"""

import os
import tempfile
import time
from pathlib import Path

import streamlit as st

# ── 页面基础配置（必须是第一个 st 调用）────────────────────────────────────────
st.set_page_config(
    page_title="📚 电子书智能问答",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── 本地模块 ──────────────────────────────────────────────────────────────────
from pdf_loader import load_and_chunk_pdf
from vector_store import VectorStore, compute_cache_key
from rag_chain import RAGChain, create_llm_client


# ══════════════════════════════════════════════════════════════════════════════
#  自定义 CSS 样式
# ══════════════════════════════════════════════════════════════════════════════

st.markdown("""
<style>
/* 整体字体 */
html, body, [class*="css"] {
    font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", sans-serif;
}

/* 标题区域 */
.main-title {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    color: white;
    padding: 2rem 2.5rem;
    border-radius: 16px;
    margin-bottom: 1.5rem;
    box-shadow: 0 8px 32px rgba(0,0,0,0.2);
}

/* 消息气泡：用户 */
.user-bubble {
    background: #e8f4fd;
    border-left: 4px solid #2196F3;
    padding: 1rem 1.2rem;
    border-radius: 0 12px 12px 0;
    margin: 0.8rem 0;
    font-size: 0.95rem;
}

/* 消息气泡：助手 */
.assistant-bubble {
    background: #f0faf5;
    border-left: 4px solid #4CAF50;
    padding: 1rem 1.2rem;
    border-radius: 0 12px 12px 0;
    margin: 0.8rem 0;
    font-size: 0.95rem;
    line-height: 1.7;
}

/* 来源引用卡片 */
.source-card {
    background: #fafafa;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    padding: 0.8rem 1rem;
    margin: 0.4rem 0;
    font-size: 0.85rem;
    color: #555;
}
.source-card strong {
    color: #1976D2;
}

/* 状态徽章 */
.badge-ready {
    background: #e8f5e9;
    color: #2e7d32;
    padding: 0.3rem 0.8rem;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
}
.badge-warning {
    background: #fff3e0;
    color: #e65100;
    padding: 0.3rem 0.8rem;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  Session State 初始化
# ══════════════════════════════════════════════════════════════════════════════

def init_session_state():
    defaults = {
        "messages": [],          # 对话历史 [{"role": "user"/"assistant", "content": "...", "sources": [...]}]
        "rag_chain": None,        # 已构建的 RAGChain 实例
        "current_pdf_key": None,  # 当前已索引 PDF 的缓存键
        "vector_store": None,     # VectorStore 实例（跨请求复用）
        "llm_client": None,       # LLM 客户端实例
        "pdf_info": None,         # {"name": ..., "chunks": ...}
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session_state()


# ══════════════════════════════════════════════════════════════════════════════
#  侧边栏：配置面板
# ══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## ⚙️ 配置")
    st.divider()

    # ── LLM 后端选择 ──────────────────────────────────────────────────────────
    st.markdown("### 🤖 大语言模型")
    llm_backend = st.selectbox(
        "选择 LLM 后端",
        options=["ollama", "deepseek", "openai", "moonshot", "anthropic"],
        index=0,
        help=(
            "• ollama: 本地运行，免费，需安装 Ollama\n"
            "• deepseek: 国内可用，性价比高\n"
            "• openai: GPT 系列\n"
            "• anthropic: Claude 系列"
        ),
    )

    # 根据后端显示对应配置
    if llm_backend == "ollama":
        ollama_model = st.text_input(
            "Ollama 模型名",
            value="qwen2:7b",
            help="运行 `ollama list` 查看已下载模型"
        )
        st.info(
            "💡 确保已运行 `ollama serve`\n\n"
            "下载模型：`ollama pull qwen2:7b`"
        )
        llm_model = ollama_model
        llm_api_key = None
        llm_base_url = None
    else:
        llm_api_key = st.text_input(
            "API Key",
            type="password",
            value=os.getenv(f"{llm_backend.upper()}_API_KEY", ""),
            placeholder="sk-...",
        )
        custom_model = st.text_input(
            "模型名（留空使用默认）",
            value="",
            placeholder={
                "deepseek": "deepseek-chat",
                "openai": "gpt-4o-mini",
                "moonshot": "moonshot-v1-8k",
                "anthropic": "claude-3-5-haiku-20241022",
            }.get(llm_backend, ""),
        )
        llm_model = custom_model if custom_model.strip() else None
        llm_base_url = None

    st.divider()

    # ── 检索参数 ──────────────────────────────────────────────────────────────
    st.markdown("### 🔍 检索参数")
    top_k = st.slider("Top-K 检索片段数", min_value=2, max_value=8, value=4, step=1)
    chunk_size = st.slider("分块大小（字符）", min_value=300, max_value=2000, value=1000, step=100)
    chunk_overlap = st.slider("分块重叠（字符）", min_value=0, max_value=400, value=200, step=50)
    show_sources = st.checkbox("📎 显示来源片段", value=True)

    st.divider()

    # ── 状态指示 ──────────────────────────────────────────────────────────────
    st.markdown("### 📊 当前状态")
    if st.session_state.pdf_info:
        info = st.session_state.pdf_info
        st.markdown(f'<span class="badge-ready">✅ 已就绪</span>', unsafe_allow_html=True)
        st.markdown(f"**文件：** {info['name']}")
        st.markdown(f"**文本块：** {info['chunks']} 个")
    else:
        st.markdown(f'<span class="badge-warning">⚠️ 未加载 PDF</span>', unsafe_allow_html=True)

    st.divider()

    # ── 清除历史 ──────────────────────────────────────────────────────────────
    if st.button("🗑️ 清空对话历史", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  主界面
# ══════════════════════════════════════════════════════════════════════════════

# ── 标题 ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-title">
    <h1 style="margin:0; font-size:2rem;">📚 电子书智能问答机器人</h1>
    <p style="margin:0.5rem 0 0; opacity:0.8; font-size:0.95rem;">
        基于 RAG（检索增强生成）技术 · 上传 PDF 即可开始提问
    </p>
</div>
""", unsafe_allow_html=True)

# ── PDF 上传区 ────────────────────────────────────────────────────────────────
uploaded_file = st.file_uploader(
    "📂 上传电子书（PDF 格式）",
    type=["pdf"],
    help="支持中文 PDF，文件将在本地处理，不会上传至服务器",
)

if uploaded_file is not None:
    pdf_bytes = uploaded_file.read()
    cache_key = compute_cache_key(pdf_bytes, chunk_size, chunk_overlap)

    # 仅在 PDF 或参数变化时重新构建索引
    if st.session_state.current_pdf_key != cache_key:
        with st.status("🔄 正在处理 PDF，请稍候...", expanded=True) as status:
            try:
                # 1. 保存到临时文件
                st.write("📄 读取 PDF 文件...")
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                    tmp.write(pdf_bytes)
                    tmp_path = tmp.name

                # 2. 加载分块
                st.write("✂️ 文本分块中...")
                chunks = load_and_chunk_pdf(tmp_path, chunk_size=chunk_size, overlap=chunk_overlap)
                os.unlink(tmp_path)  # 清理临时文件

                if not chunks:
                    st.error("❌ 未能从 PDF 中提取到文本。可能是扫描版 PDF，请使用带文字层的 PDF。")
                    st.stop()

                # 3. 构建/加载向量索引
                st.write("🧠 构建向量索引（首次约需 1~3 分钟）...")

                # 复用已有 VectorStore 实例（避免重复加载嵌入模型）
                if st.session_state.vector_store is None:
                    vs = VectorStore()
                    st.session_state.vector_store = vs
                else:
                    vs = st.session_state.vector_store

                # 尝试从磁盘缓存加载
                if not vs.load(cache_key):
                    vs.build_from_chunks(chunks)
                    vs.save(cache_key)

                # 4. 初始化 LLM（仅在后端/密钥变化时重建）
                st.write("🤖 初始化 LLM 客户端...")
                try:
                    llm = create_llm_client(
                        backend=llm_backend,
                        model=llm_model,
                        api_key=llm_api_key,
                        base_url=llm_base_url,
                    )
                    st.session_state.llm_client = llm
                except Exception as e:
                    st.warning(f"⚠️ LLM 初始化失败（{e}），已跳过。提交问题时将重试。")

                # 5. 组装 RAG 链
                rag = RAGChain(vs, st.session_state.llm_client, top_k=top_k)
                st.session_state.rag_chain = rag
                st.session_state.current_pdf_key = cache_key
                st.session_state.pdf_info = {
                    "name": uploaded_file.name,
                    "chunks": len(chunks),
                }
                st.session_state.messages = []  # 新 PDF 清空历史

                status.update(label=f"✅ 处理完成！共 {len(chunks)} 个文本块", state="complete")

            except Exception as e:
                st.error(f"❌ 处理失败：{e}")
                st.exception(e)
                st.stop()
    else:
        st.success(
            f"✅ **{uploaded_file.name}** 已加载（使用缓存索引）· "
            f"{st.session_state.pdf_info['chunks']} 个文本块"
        )

        # 如果 LLM 客户端不存在或参数变化，重新初始化
        if st.session_state.llm_client is None or st.session_state.rag_chain is None:
            try:
                llm = create_llm_client(
                    backend=llm_backend,
                    model=llm_model,
                    api_key=llm_api_key,
                    base_url=llm_base_url,
                )
                st.session_state.llm_client = llm
                st.session_state.rag_chain = RAGChain(
                    st.session_state.vector_store, llm, top_k=top_k
                )
            except Exception as e:
                st.warning(f"LLM 初始化失败：{e}")


# ══════════════════════════════════════════════════════════════════════════════
#  对话区
# ══════════════════════════════════════════════════════════════════════════════

st.divider()

# ── 渲染历史消息 ──────────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "📚"):
        st.markdown(msg["content"])

        # 展示来源（仅助手消息）
        if show_sources and msg["role"] == "assistant" and msg.get("sources"):
            with st.expander(f"📎 查看引用来源（共 {len(msg['sources'])} 处）", expanded=False):
                for i, (chunk, score) in enumerate(msg["sources"], 1):
                    page = chunk.metadata.get("page", "?")
                    relevance = int(score * 100)
                    st.markdown(
                        f'<div class="source-card">'
                        f'<strong>片段 {i} · 第 {page} 页 · 相关度 {relevance}%</strong><br>'
                        f'{chunk.text[:300]}{"..." if len(chunk.text) > 300 else ""}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )


# ── 问题输入 ──────────────────────────────────────────────────────────────────
if prompt := st.chat_input(
    "💬 请输入你的问题...",
    disabled=(st.session_state.rag_chain is None),
):
    # 检查就绪状态
    if st.session_state.rag_chain is None:
        st.warning("⚠️ 请先上传 PDF 并等待索引构建完成")
        st.stop()

    # 记录用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)

    # 生成回答（流式）
    with st.chat_message("assistant", avatar="📚"):
        rag: RAGChain = st.session_state.rag_chain
        # 动态更新 top_k（侧边栏可能已调整）
        rag.top_k = top_k

        answer_placeholder = st.empty()
        sources_ref = []

        try:
            start = time.time()
            stream, sources = rag.stream_query(prompt)
            sources_ref = sources

            # 流式渲染
            full_answer = ""
            for token in stream:
                full_answer += token
                answer_placeholder.markdown(full_answer + "▌")  # 光标效果
            answer_placeholder.markdown(full_answer)  # 最终结果（无光标）

            elapsed = time.time() - start
            st.caption(f"⏱️ 响应时间：{elapsed:.1f}s · 检索到 {len(sources_ref)} 个相关片段")

        except ConnectionError as e:
            full_answer = f"❌ **连接错误**\n\n{e}"
            answer_placeholder.error(full_answer)
        except ValueError as e:
            full_answer = f"❌ **配置错误**\n\n{e}"
            answer_placeholder.error(full_answer)
        except Exception as e:
            full_answer = f"❌ **生成失败**\n\n{type(e).__name__}: {e}"
            answer_placeholder.error(full_answer)

        # 展示来源
        if show_sources and sources_ref:
            with st.expander(f"📎 查看引用来源（共 {len(sources_ref)} 处）", expanded=False):
                for i, (chunk, score) in enumerate(sources_ref, 1):
                    page = chunk.metadata.get("page", "?")
                    relevance = int(score * 100)
                    st.markdown(
                        f'<div class="source-card">'
                        f'<strong>片段 {i} · 第 {page} 页 · 相关度 {relevance}%</strong><br>'
                        f'{chunk.text[:300]}{"..." if len(chunk.text) > 300 else ""}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

    # 保存助手消息到历史
    st.session_state.messages.append({
        "role": "assistant",
        "content": full_answer,
        "sources": sources_ref,
    })


# ── 未上传时的引导提示 ────────────────────────────────────────────────────────
if not uploaded_file:
    st.markdown("""
    <div style="text-align:center; padding:3rem; color:#888;">
        <div style="font-size:3rem;">📖</div>
        <h3 style="color:#555;">上传一本 PDF 电子书开始提问</h3>
        <p>支持中文 PDF · 自动分块向量化 · 基于书中内容精准回答</p>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("🚀 快速开始指南"):
        st.markdown("""
        **第一步：配置 LLM（在左侧边栏）**
        - **本地免费**：安装 [Ollama](https://ollama.ai)，运行 `ollama pull qwen2:7b`
        - **云端 API**：选择 DeepSeek/OpenAI，填入 API Key

        **第二步：上传 PDF**
        - 点击上方「Browse files」选择 PDF 文件
        - 首次处理需要 1~3 分钟构建索引（之后有缓存，秒级加载）

        **第三步：提问**
        - 在底部输入框输入问题
        - 点击 📎 可查看引用的书中原文

        **常见问题：**
        - 扫描版 PDF 无文字层 → 提取文本为空 → 需 OCR 处理
        - 内存不足 → 调小「分块大小」或「Top-K」
        - Ollama 连接失败 → 确认 `ollama serve` 正在运行
        """)

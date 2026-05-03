# 📚 电子书智能问答机器人

基于 **RAG（检索增强生成）** 技术构建，支持上传任意中文 PDF 电子书，通过向量检索 + 大语言模型实现精准问答。

---

## 🏗️ 项目架构

```
ebook_qa/
├── app.py              # Streamlit 主应用（前端 + 流程控制）
├── pdf_loader.py       # PDF 读取、清洗、分块
├── vector_store.py     # 向量化（sentence-transformers）+ FAISS 索引
├── rag_chain.py        # RAG 链路：检索 + 提示词 + LLM 调用
├── requirements.txt    # Python 依赖
├── .env.example        # 环境变量模板
├── .streamlit/
│   └── config.toml     # Streamlit 主题配置
└── .vector_cache/      # 自动创建，存储持久化向量索引
```

### 数据流向

```
PDF 文件
  │
  ▼
[pdf_loader.py]
  pdfplumber 提取文本 → 清洗（修复中文换行）→ 滑动窗口分块
  │
  ▼
[vector_store.py]
  sentence-transformers 向量化 → FAISS IndexFlatIP 建索引 → 磁盘缓存
  │
  ▼ 用户提问
[rag_chain.py]
  查询向量化 → Top-K 检索 → 构建提示词 → LLM 生成 → 流式返回
  │
  ▼
[app.py]
  Streamlit 流式渲染 + 来源展示
```

---

## 🚀 快速开始

### 1. 环境准备

```bash
# 克隆/下载项目
cd ebook_qa

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

> ⚠️ **首次安装注意**：
> - `torch` 约 2GB，建议使用国内镜像：`pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple`
> - `sentence-transformers` 首次运行会自动下载嵌入模型（约 120MB）

### 2. 配置 LLM

**方案 A：Ollama 本地模型（免费，推荐）**
```bash
# 1. 安装 Ollama：https://ollama.ai
# 2. 拉取模型
ollama pull qwen2:7b          # 推荐，4.4GB，中文效果好
# ollama pull llama3.1:8b     # 英文为主
# ollama pull qwen2.5:14b     # 效果更好，需要更多显存

# 3. 启动服务（保持此窗口开启）
ollama serve
```

**方案 B：DeepSeek API（国内可用，性价比极高）**
```bash
# 获取 API Key：https://platform.deepseek.com
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY
```

**方案 C：OpenAI API**
```bash
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY
```

### 3. 启动应用

```bash
streamlit run app.py
```

浏览器访问 `http://localhost:8501`

---

## 🌐 部署到 Streamlit Community Cloud（免费）

1. 将代码推送到 GitHub 公开仓库
2. 访问 [share.streamlit.io](https://share.streamlit.io)，连接 GitHub 仓库
3. 在 **Secrets** 中添加 API Key：
   ```toml
   OPENAI_API_KEY = "sk-..."
   OPENAI_BASE_URL = "https://api.openai.com/v1"
   ```
4. 点击 Deploy

> ⚠️ Streamlit Cloud 不支持 Ollama（本地模型），请使用云端 API 部署。

---

## ⚙️ 参数调优指南

| 参数 | 默认值 | 调大效果 | 调小效果 |
|------|--------|---------|---------|
| chunk_size | 1000 | 上下文更完整，但噪音增加 | 检索更精准，但可能截断语义 |
| overlap | 200 | 语义连续性更好 | 内存占用更少 |
| top_k | 4 | 覆盖更多相关内容 | 减少噪音，回答更聚焦 |
| min_score | 0.2 | 过滤更严格 | 允许更多候选 |

---

## 🐛 常见问题

### Q: PDF 提取文本为空
**A:** 可能是扫描版 PDF（无文字层）。解决方案：
```bash
pip install pytesseract pillow pdf2image
# 需要安装 Tesseract OCR：https://github.com/tesseract-ocr/tesseract
```

### Q: 内存不足（OOM）
**A:**
1. 调小 `chunk_size`（500 以下）
2. 调小 `top_k`（2~3）
3. 使用更小的嵌入模型（如 `all-MiniLM-L6-v2`，仅 22MB）

### Q: Ollama 连接失败
**A:** 检查 `ollama serve` 是否运行，端口 11434 是否被占用：
```bash
curl http://localhost:11434/api/tags  # 测试连通性
```

### Q: 中文回答质量差
**A:** 优先使用中文模型：
- Ollama：`qwen2:7b` 或 `qwen2.5:14b`
- API：DeepSeek-V3、GLM-4、Qwen-Plus

### Q: 向量索引重建很慢
**A:** 正常，首次需要向量化所有文本块。之后使用缓存（`.vector_cache/` 目录），同一 PDF 秒级加载。

---

## 📦 技术栈

| 组件 | 技术选型 | 说明 |
|------|---------|------|
| PDF 解析 | pdfplumber | 支持中文，提取文字层 |
| 文本嵌入 | paraphrase-multilingual-MiniLM-L12-v2 | 多语言，含中文，384 维 |
| 向量数据库 | FAISS (IndexFlatIP) | 余弦相似度精确搜索 |
| LLM 接口 | Ollama / OpenAI / Anthropic | 可插拔设计 |
| 前端框架 | Streamlit | 快速构建数据应用 |

import os
from pathlib import Path
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.chat_models.tongyi import ChatTongyi

# ==========================================
# 0. 配置千问 API 密钥
# ==========================================
# 优先加载项目根目录下的 .env 文件中的密钥。
# 如果 .env 文件不存在，则使用系统环境变量中的 DASHSCOPE_API_KEY。

def load_dotenv(dotenv_path: Path) -> None:
    if not dotenv_path.exists():
        return
    with dotenv_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value

load_dotenv(Path(__file__).parent / ".env")

api_key = os.getenv("DASHSCOPE_API_KEY")
if not api_key:
    raise ValueError(
        "请先在项目根目录的 .env 文件或系统环境变量中设置 DASHSCOPE_API_KEY。"
    )

os.environ["DASHSCOPE_API_KEY"] = api_key

# ==========================================
# 1. 准备数据 (加载)
# ==========================================
raw_documents = [
    Document(page_content="《平安护航者重大疾病保险》条款：本合同的等待期为90天。若被保险人在等待期内因非意外伤害原因导致罹患重疾，本公司不承担保险责任，并无息退还已交保费。"),
    Document(page_content="《平安护航者重大疾病保险》条款：若被保险人在等待期后，经医院专科医生首次确诊患有合同约定的120种重大疾病之一，本公司将按基本保险金额的100%给付重大疾病保险金。"),
    Document(page_content="《某某理财两全保险》条款：满期生存保险金为基本保额的120%。附加权益包括保单贷款，最高可贷现金价值的80%。")
]

# ==========================================
# 2. 文本分割 (Split)
# ==========================================
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=100,
    chunk_overlap=20,
)
splits = text_splitter.split_documents(raw_documents)
print(f"[*] 原始文档被切分成了 {len(splits)} 个文本块。")

# ==========================================
# 3. 向量化并存入 Chroma (使用千问的 Embedding)
# ==========================================
embeddings = DashScopeEmbeddings(dashscope_api_key=api_key)
vectorstore = Chroma.from_documents(
    documents=splits,
    embedding=embeddings,
    persist_directory="./chroma_db_qwen",
)
print("[*] 向量数据库构建完成。")

# ==========================================
# 4. 构建检索器 (Retriever)
# ==========================================
retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

# ==========================================
# 5. 构建 RAG 生成链 (使用千问的 LLM)
# ==========================================
llm = ChatTongyi(model="qwen-plus", temperature=0, dashscope_api_key=api_key)

system_prompt = (
    "你是一个专业的业务问答助手。\n"
    "请使用以下提供的上下文信息来回答用户的问题。\n"
    "如果你不知道答案，请直接说你不知道，不要凭空编造。\n\n"
    "上下文信息：\n{context}\n\n"
    "用户问题：\n{question}"
)

# ==========================================
# 6. 进行提问测试 (Retrieve & Generate)
# ==========================================
question = "如果客户在购买护航者重疾险后的第30天确诊了重疾，保险公司会怎么赔付？"
print(f"\n--- 测试开始 ---")
print(f"用户提问: {question}")

retrieved_docs = vectorstore.similarity_search(question, k=2)
context_text = "\n\n".join(doc.page_content for doc in retrieved_docs)

prompt = system_prompt.format(context=context_text, question=question)
response = llm.invoke(prompt)

# 兼容不同 LangChain 返回类型
answer = getattr(response, "output_text", None)
if answer is None:
    generations = getattr(response, "generations", None)
    if generations and len(generations) > 0 and len(generations[0]) > 0:
        answer = getattr(generations[0][0], "text", str(generations[0][0]))
    else:
        answer = str(response)

print("\nAI 回答 (基于检索到的上下文):")
print(answer)

print("\n--- (Debug) Chroma 检索到的参考文档 ---")
for i, doc in enumerate(retrieved_docs):
    print(f"[{i+1}] {doc.page_content}")

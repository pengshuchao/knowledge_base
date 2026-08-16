# 导入 FastAPI 相关类
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse  # 用于直接返回 HTML 内容
from pydantic import BaseModel  # 用于定义请求体模型

# 导入文件操作相关库
import os
import shutil

# 导入文档解析库
from PyPDF2 import PdfReader
import docx

# 导入 ChromaDB 库，用于向量存储
import chromadb

# 导入 requests 用于调用 DeepSeek API
import requests

# 从环境变量读取 DeepSeek API Key
from dotenv import load_dotenv
import os

# 加载 .env 文件中的环境变量
load_dotenv()

# 创建 FastAPI 应用实例
app = FastAPI()

# 临时文件保存目录
TEMP_DIR = "./temp"
# 确保临时目录存在
os.makedirs(TEMP_DIR, exist_ok=True)

# 初始化 ChromaDB 客户端，数据保存在本地 chroma_db 目录
client = chromadb.PersistentClient(path="./chroma_db")
# 创建或获取集合（类似数据库中的表），用于存储文档块
collection = client.get_or_create_collection(name="kb_documents")

# DeepSeek API 配置
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_MODEL = "deepseek-chat"


# ========== 文档解析函数 ==========

def extract_text(file_path: str) -> str:
    """
    根据文件扩展名判断类型，提取纯文字内容。
    支持：PDF、Word(.docx)、TXT、Markdown(.md)
    返回：字符串形式的纯文本
    """
    # 获取文件扩展名，并转成小写
    ext = os.path.splitext(file_path)[1].lower()

    # 根据扩展名分发到对应的读取逻辑
    if ext == ".pdf":
        # 读取 PDF 文件
        reader = PdfReader(file_path)
        # 遍历每一页，提取文字
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        # 用换行符连接所有页的文字
        return "\n".join(text_parts)

    elif ext == ".docx":
        # 读取 Word 文档
        doc = docx.Document(file_path)
        # 遍历所有段落，提取非空段落文字
        text_parts = [para.text for para in doc.paragraphs if para.text.strip()]
        # 用换行符连接段落
        return "\n".join(text_parts)

    elif ext == ".txt":
        # 读取纯文本文件，先尝试 UTF-8 编码
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            # 如果 UTF-8 失败，尝试 GBK 编码
            with open(file_path, "r", encoding="gbk") as f:
                return f.read()

    elif ext == ".md":
        # 读取 Markdown 文件
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    else:
        # 不支持的类型，返回空字符串
        return ""


# ========== 分块函数 ==========

def chunk_text(text: str, chunk_size: int = 500) -> list:
    """
    将长文本按指定字符数切分成多个块。
    默认每块约500个字符。
    返回一个列表，每个元素是一个文本块字符串。
    """
    # 如果文本为空，返回空列表
    if not text:
        return []

    # 使用列表推导式切分：
    # 从索引0开始，每次取 chunk_size 个字符，步长为 chunk_size
    chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]

    return chunks


# ========== 路由接口 ==========

@app.get("/")
def root():
    """
    根路径接口：
    直接读取 templates/index.html 文件内容并返回 HTML 页面。
    不用 Jinja2 模板，避免兼容性问题。
    """
    # 读取 HTML 文件
    html_file = os.path.join("templates", "index.html")
    try:
        with open(html_file, "r", encoding="utf-8") as f:
            html_content = f.read()
        # 返回 HTML 内容
        return HTMLResponse(content=html_content)
    except Exception as e:
        # 如果读取失败，返回一个简单的错误提示
        return HTMLResponse(content=f"<h1>页面加载失败</h1><p>{e}</p>", status_code=500)


@app.get("/health")
def health():
    """
    健康检查接口。
    返回 JSON，确认服务状态正常。
    """
    return {"status": "ok"}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    文档上传接口：
    1. 接收上传的文件
    2. 临时保存到 ./temp 目录
    3. 根据扩展名判断类型并提取纯文字
    4. 将文字按约500字切分成多个块
    5. 每个块生成唯一ID并存入 ChromaDB，同时记录来源文件名
    6. 删除临时文件
    7. 返回文件名、块数量、第一块前200字预览
    """
    # 生成临时文件路径：目录 + 原始文件名
    temp_path = os.path.join(TEMP_DIR, file.filename)

    # 将上传的文件内容写入临时文件
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # 调用解析函数提取文字
        text = extract_text(temp_path)

        # 将文字分块
        chunks = chunk_text(text)

        # 遍历每个块，存入 ChromaDB
        for i, chunk in enumerate(chunks):
            # 生成唯一 ID：文件名_序号
            chunk_id = f"{file.filename}_{i}"
            # 将块内容、ID、来源信息存入集合
            collection.add(
                documents=[chunk],                  # 文档块内容
                ids=[chunk_id],                     # 唯一ID
                metadatas=[{"source": file.filename}]  # 记录来源文件名
            )

        # 计算块数量
        chunks_count = len(chunks)

        # 预览：第一块的前200字（如果没有块则返回空字符串）
        preview = chunks[0][:200] if chunks else ""

    except Exception as e:
        # 如果解析或存储失败，返回错误信息
        return {"error": f"文档处理失败：{e}"}
    finally:
        # 无论处理成功或失败，都删除临时文件
        if os.path.exists(temp_path):
            os.remove(temp_path)

    # 返回处理结果
    return {
        "filename": file.filename,
        "chunks": chunks_count,
        "preview": preview
    }


# 定义查询请求体模型
class QueryRequest(BaseModel):
    question: str  # 用户问题，字符串类型


@app.post("/query")
async def query_knowledge(request: QueryRequest):
    """
    检索问答接口：
    1. 接收用户问题
    2. 在 ChromaDB 中检索最相关的3个块
    3. 为每个块拼接来源标记
    4. 构造提示词，要求模型仅根据这些内容回答
    5. 调用 DeepSeek API 生成回答
    6. 返回回答内容
    """
    # 获取用户问题
    question = request.question.strip()

    # 如果问题为空，返回提示
    if not question:
        return {"answer": "问题不能为空。"}

    # 在集合中检索最相关的3个块
    results = collection.query(
        query_texts=[question],
        n_results=3
    )

    # 提取检索到的文档块和元数据
    documents = results.get("documents", [[]])[0]   # 第一行查询结果
    metadatas = results.get("metadatas", [[]])[0]  # 对应的元数据列表

    # 如果没有检索到任何内容，直接返回
    if not documents:
        return {"answer": "知识库中没有找到相关信息。"}

    # 拼接上下文：为每个块添加来源标记
    context_parts = []
    for doc, meta in zip(documents, metadatas):
        # 获取来源文件名，如果没有则用"未知来源"
        source = meta.get("source", "未知来源")
        # 拼接格式：[来源：文件名]\n内容...
        context_parts.append(f"[来源：{source}]\n{doc}")

    # 用换行符连接所有上下文块
    context = "\n\n".join(context_parts)

    # 构造系统提示词，严格限制模型只能根据提供的上下文回答
    system_prompt = (
        "你是一个知识库助手。请仅根据提供的上下文回答用户问题。"
        "如果上下文中没有相关信息，请直接回答“知识库中没有找到相关信息”。"
        "不要使用外部知识，不要编造内容。"
    )

    # 构造 DeepSeek API 请求
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"上下文：\n{context}\n\n问题：{question}"}
        ],
        "temperature": 0.3,  # 低温度，减少随机性，更准确
        "max_tokens": 1000
    }

    try:
        # 调用 DeepSeek API
        response = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        # 解析返回的 JSON
        result = response.json()
        answer = result["choices"][0]["message"]["content"]
        return {"answer": answer}
    except Exception as e:
        # 如果调用失败，返回错误信息
        return {"answer": f"DeepSeek API 调用失败：{e}"}

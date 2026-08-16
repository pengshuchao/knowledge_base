# 📚 FastAPI 私有知识库 RAG 系统

基于 FastAPI 从零构建的完整 RAG（检索增强生成）系统。支持多格式文档上传、向量化存储、语义检索与智能问答。

对标企业级文档处理和知识管理场景，是我（彭书超）独立开发的第二个 AI 项目。

## ✨ 核心功能

- **文档上传**：支持 PDF / Word / TXT / Markdown 多格式
- **文本提取**：PyPDF2 / python-docx 解析，自动文本清洗
- **分块存储**：按 500 字/块切分，记录来源元数据
- **向量检索**：ChromaDB 语义检索，精准命中相关段落
- **RAG 问答**：仅基于知识库内容回答，防止 AI 幻觉
- **来源溯源**：每个回答都能追溯到原始文档

## 🛠️ 技术栈

| 类别 | 技术 |
|------|------|
| 后端 | Python / FastAPI |
| 向量数据库 | ChromaDB |
| 大模型 | DeepSeek API |
| 文档解析 | PyPDF2 / python-docx |
| 前端 | HTML / CSS / JavaScript |

## 🔄 RAG 完整流程

\`\`\`
用户上传文档
    ↓
提取纯文字
    ↓
按500字切块
    ↓
向量化存入ChromaDB
    ↓
用户提问
    ↓
语义检索最相关的3个块
    ↓
拼接来源标记
    ↓
DeepSeek基于内容生成回答
    ↓
返回答案+来源
\`\`\`

## 🚀 安装运行

### 环境要求

- Python 3.10+
- DeepSeek API Key

### 步骤

1. 克隆项目
\`\`\`bash
git clone https://github.com/pengshuchao/knowledge_base.git
cd knowledge_base
\`\`\`

2. 创建虚拟环境并安装依赖
\`\`\`bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn python-multipart PyPDF2 python-docx markdown chromadb
\`\`\`

3. 配置 API Key
\`\`\`bash
# 创建 .env 文件，填入 DEEPSEEK_API_KEY=你的Key
\`\`\`

4. 运行
\`\`\`bash
uvicorn main:app --reload
\`\`\`

打开 `http://127.0.0.1:8000` 使用网页界面

## 📁 项目结构

\`\`\`
knowledge_base/
├── main.py          # FastAPI 主程序
├── loader.py        # 文档解析逻辑
├── .env             # 环境变量（不提交）
└── chroma_db/       # 向量数据库存储（不提交）
\`\`\`

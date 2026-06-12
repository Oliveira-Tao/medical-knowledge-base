# Medical Knowledge Base Assistant

基于 RAG（检索增强生成）的医学知识库问答系统。上传医学文献、临床指南、药品说明书后，可进行智能问答。

## Features

- BM25 keyword-based retrieval optimized for Chinese medical text
- Streamlit web interface
- Supports PDF, TXT, MD document uploads
- All answers sourced from uploaded documents, no fabrication

## Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/medical-knowledge-base.git
cd medical-knowledge-base
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your LLM API key
streamlit run app.py
```

## Configuration

Copy `.env.example` to `.env` and fill in your API key:

```
LLM_API_KEY=sk-your-key-here
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

Recommended: [DeepSeek](https://platform.deepseek.com/) — cheap, China-accessible.

## Project Structure

```
app.py              # Streamlit web interface
rag_pipeline.py     # RAG pipeline: loading, chunking, BM25 retrieval, QA chain
config.py           # Configuration loader
requirements.txt    # Python dependencies
.env.example        # Environment template (NO real keys)
```

## Usage

1. Start with `streamlit run app.py`
2. Upload medical documents in the sidebar (PDF/TXT/MD)
3. Ask questions in Chinese — the system finds relevant passages and answers

## Tech Stack

- **LLM**: DeepSeek (OpenAI-compatible API)
- **Embedding**: sentence-transformers/all-MiniLM-L6-v2 (local)
- **Vector DB**: ChromaDB
- **Retrieval**: BM25 (keyword-based, optimized for Chinese medical text)
- **Framework**: LangChain + Streamlit
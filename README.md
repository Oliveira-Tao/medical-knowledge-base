# Medical Knowledge Base Assistant

基于 RAG（检索增强生成）的医学知识库问答系统，配备沉浸式流体动画登入页和 Three.js AI 虚拟形象。

![screenshot](https://img.shields.io/badge/stack-FastAPI%20%2B%20LangChain%20%2B%20Three.js-blue)

## Features

- **Fluid animation login page** — particle flow field reacts to mouse movement
- **AI avatar** — 3D geometric head (Three.js) with eye tracking, breathing, and state-aware animations
- **BM25 keyword retrieval** — optimized for Chinese medical text
- **Medical theme** — dark, professional UI across all pages
- Supports PDF, TXT, MD document uploads
- All answers sourced from uploaded documents

## Quick Start

```bash
git clone https://github.com/Oliveira-Tao/medical-knowledge-base.git
cd medical-knowledge-base
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your LLM API key
python server.py
```

Then open http://localhost:8500

Or double-click `start.bat` on Windows.

## Configuration

Copy `.env.example` to `.env` and fill in your API key:

```
LLM_API_KEY=sk-your-key-here
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
HF_ENDPOINT=https://hf-mirror.com
```

Recommended: [DeepSeek](https://platform.deepseek.com/) — cheap, China-accessible.

## Project Structure

```
server.py            # FastAPI backend
rag_pipeline.py      # RAG pipeline: loading, chunking, BM25 retrieval, QA chain
config.py            # Configuration loader (offline HF mode)
requirements.txt     # Python dependencies
.env.example         # Environment template (NO real keys)
start.bat            # One-click launcher (Windows)
static/
  index.html         # Login page with fluid particle animation
  main.html          # Main page: sidebar + chat + AI avatar
  css/style.css      # Shared medical-theme styles
  js/
    fluid.js         # Flow-field particle system
    avatar.js        # Three.js 3D AI avatar
    chat.js          # Chat interaction logic
```

## Tech Stack

- **Backend**: FastAPI + Uvicorn
- **LLM**: DeepSeek (OpenAI-compatible API)
- **Embedding**: sentence-transformers/all-MiniLM-L6-v2 (local, offline)
- **Vector DB**: ChromaDB
- **Retrieval**: BM25 (keyword-based, optimized for Chinese)
- **Frontend**: Vanilla HTML/CSS/JS + Three.js
- **Framework**: LangChain
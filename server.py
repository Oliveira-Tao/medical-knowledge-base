"""Medical Knowledge Base Assistant - FastAPI Backend"""
import os
import sys
import json
import shutil
import logging
from pathlib import Path
from typing import List

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DATA_DIR, CHROMA_DIR, LLM_API_KEY

logger.info("Server starting...")
logger.info(f"DATA_DIR: {DATA_DIR}")
logger.info(f"CHROMA_DIR: {CHROMA_DIR}")

# Preload embedding model at startup
logger.info("Preloading embedding model (this may take a few seconds)...")
try:
    from rag_pipeline import get_embedding_model
    _embedding_model = get_embedding_model()
    _ = _embedding_model.embed_query("test")
    logger.info("Embedding model loaded successfully")
except Exception as e:
    logger.warning(f"Failed to preload embedding model: {e}. Will retry on first request.")
    _embedding_model = None

app = FastAPI(title="Medical Knowledge Base")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class ChatRequest(BaseModel):
    question: str


@app.get("/")
async def login_page():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/main")
async def main_page():
    return FileResponse(STATIC_DIR / "main.html")


@app.get("/api/status")
async def kb_status():
    exists = os.path.exists(CHROMA_DIR) and len(os.listdir(CHROMA_DIR)) > 0
    return {"ready": exists}


@app.post("/api/chat")
async def chat(req: ChatRequest):
    if not LLM_API_KEY:
        raise HTTPException(500, "API Key not configured")
    if not (os.path.exists(CHROMA_DIR) and os.listdir(CHROMA_DIR)):
        raise HTTPException(400, "Knowledge base is empty. Please upload documents first.")

    try:
        from rag_pipeline import create_qa_chain, ask_question
        logger.info(f"Chat question: {req.question[:80]}")
        qa_chain = create_qa_chain()
        result = ask_question(qa_chain, req.question)
        sources = []
        for doc in result.get("source_documents", []):
            sources.append({
                "source": doc.metadata.get("source", "Unknown"),
                "snippet": doc.page_content[:300]
            })
        logger.info(f"Chat answer generated, {len(sources)} sources")
        return {"answer": result["answer"], "sources": sources}
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(500, str(e))


@app.post("/api/upload")
async def upload(files: List[UploadFile] = File(...)):
    os.makedirs(DATA_DIR, exist_ok=True)
    saved = []
    for f in files:
        path = os.path.join(DATA_DIR, f.filename)
        content = await f.read()
        with open(path, "wb") as fp:
            fp.write(content)
        saved.append(path)
    try:
        from rag_pipeline import add_documents_to_db
        add_documents_to_db(saved)
        logger.info(f"Uploaded {len(saved)} files")
        return {"ok": True, "count": len(saved)}
    except Exception as e:
        logger.error(f"Upload error: {e}", exc_info=True)
        raise HTTPException(500, str(e))


@app.post("/api/clear")
async def clear():
    logger.info("Clearing knowledge base")
    if os.path.exists(CHROMA_DIR):
        shutil.rmtree(CHROMA_DIR)
    if os.path.exists(DATA_DIR):
        shutil.rmtree(DATA_DIR)
    os.makedirs(DATA_DIR, exist_ok=True)
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8502, log_level="info")
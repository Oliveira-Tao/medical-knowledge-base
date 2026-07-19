"""IVD Enterprise Knowledge Assistant - FastAPI application."""

import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from config import APP_ACCESS_TOKEN, PORT
from ivd_scenarios import list_scenarios

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    scenario: str = "general"

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be blank")
        return value.strip()


@lru_cache(maxsize=1)
def get_knowledge_base():
    from knowledge_base import KnowledgeBase

    return KnowledgeBase()


def create_app(knowledge_base=None) -> FastAPI:
    app = FastAPI(
        title="IVD Enterprise Knowledge Assistant",
        version="1.0.0",
        description="Private knowledge retrieval for IVD business workflows.",
    )
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    def kb():
        return knowledge_base or get_knowledge_base()

    def authorize(authorization: Annotated[str | None, Header()] = None) -> None:
        token = os.getenv("APP_ACCESS_TOKEN", APP_ACCESS_TOKEN)
        if not token:
            return
        if authorization != f"Bearer {token}":
            raise HTTPException(401, "Missing or invalid access token")

    @app.get("/")
    async def login_page():
        return FileResponse(STATIC_DIR / "main.html")

    @app.get("/main")
    async def main_page():
        return FileResponse(STATIC_DIR / "main.html")

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "ivd-knowledge-assistant"}

    @app.get("/api/status", dependencies=[Depends(authorize)])
    async def knowledge_status(store=Depends(kb)):
        return store.status()

    @app.get("/api/scenarios", dependencies=[Depends(authorize)])
    async def scenarios():
        return {"items": list_scenarios()}

    @app.post("/api/chat", dependencies=[Depends(authorize)])
    async def chat(request: ChatRequest, store=Depends(kb)):
        try:
            return store.ask(request.question, request.scenario)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        except Exception as exc:
            logger.exception("Chat request failed")
            raise HTTPException(502, "Knowledge service request failed") from exc

    @app.post("/api/upload", dependencies=[Depends(authorize)])
    async def upload(
        files: Annotated[list[UploadFile], File()],
        store=Depends(kb),
    ):
        try:
            return await store.ingest(files)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/api/clear", dependencies=[Depends(authorize)])
    async def clear(store=Depends(kb)):
        store.clear()
        return {"ok": True}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")

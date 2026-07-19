import asyncio
import os
import shutil
from functools import lru_cache
from pathlib import Path

from config import (
    CHROMA_DIR,
    DATA_DIR,
    EMBEDDING_MODEL,
    HF_OFFLINE,
    LLM_API_KEY,
    LLM_BASE_URL,
    LLM_MODEL,
    MAX_UPLOAD_MB,
)
from langchain_chroma import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI

from ivd_scenarios import get_scenario
from rag_pipeline import _tokenize_chinese, load_document, split_documents

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}


def safe_upload_name(filename: str) -> str:
    return filename.replace("\\", "/").rsplit("/", 1)[-1]


def _document_key(document: Document) -> tuple[str, str, str]:
    return (
        document.page_content,
        str(document.metadata.get("source", "")),
        str(document.metadata.get("page", "")),
    )


def reciprocal_rank_fusion(result_sets, limit=8, rank_constant=60):
    scores = {}
    documents = {}
    appearances = {}
    for results in result_sets:
        for rank, document in enumerate(results, 1):
            key = _document_key(document)
            scores[key] = scores.get(key, 0.0) + 1 / (rank_constant + rank)
            appearances[key] = appearances.get(key, 0) + 1
            documents[key] = document
    ranked = sorted(
        documents,
        key=lambda key: (appearances[key], scores[key]),
        reverse=True,
    )
    return [documents[key] for key in ranked[:limit]]


@lru_cache(maxsize=1)
def get_embedding_model():
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu", "local_files_only": HF_OFFLINE},
        encode_kwargs={"normalize_embeddings": True},
    )


class KnowledgeBase:
    def __init__(self):
        self._vector_store = None
        self._read_store = None

    def _store(self):
        if self._vector_store is None:
            self._vector_store = Chroma(
                persist_directory=CHROMA_DIR,
                embedding_function=get_embedding_model(),
            )
        return self._vector_store

    def _reader(self):
        if self._read_store is None:
            self._read_store = Chroma(persist_directory=CHROMA_DIR)
        return self._read_store

    def _documents(self):
        if not Path(CHROMA_DIR).exists():
            return []
        results = self._reader().get(include=["documents", "metadatas"])
        metadatas = results.get("metadatas") or []
        return [
            Document(
                page_content=content,
                metadata=metadatas[index] or {} if index < len(metadatas) else {},
            )
            for index, content in enumerate(results.get("documents") or [])
        ]

    def status(self):
        documents = self._documents()
        sources = {str(doc.metadata.get("source", "")) for doc in documents}
        return {
            "ready": bool(documents),
            "documents": len(sources - {""}),
            "chunks": len(documents),
            "retrieval": "hybrid",
        }

    async def ingest(self, files):
        Path(DATA_DIR).mkdir(parents=True, exist_ok=True)
        paths = []
        for upload in files:
            filename = safe_upload_name(upload.filename or "")
            extension = Path(filename).suffix.lower()
            if extension not in ALLOWED_EXTENSIONS:
                raise ValueError(f"Unsupported format: {extension or 'unknown'}")
            content = await upload.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
            if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
                raise ValueError(f"File exceeds {MAX_UPLOAD_MB} MB limit")
            path = Path(DATA_DIR) / filename
            path.write_bytes(content)
            paths.append(path)

        chunks = await asyncio.to_thread(self._index_files, paths)
        return {"ok": True, "count": len(paths), "chunks": chunks}

    def _index_files(self, paths):
        chunks = []
        for path in paths:
            loaded = load_document(str(path))
            for document in loaded:
                document.metadata["source"] = path.name
            chunks.extend(split_documents(loaded))
        if chunks:
            self._store().add_documents(chunks)
        return len(chunks)

    def retrieve(self, question, limit=8):
        documents = self._documents()
        if not documents:
            raise ValueError("Knowledge base is empty. Upload documents first.")
        semantic = self._store().similarity_search(question, k=min(limit, len(documents)))
        keyword = BM25Retriever.from_documents(
            documents,
            preprocess_func=_tokenize_chinese,
            k=min(limit, len(documents)),
        ).invoke(question)
        return reciprocal_rank_fusion([semantic, keyword], limit=limit)

    def ask(self, question, scenario_id="general"):
        if not LLM_API_KEY:
            raise ValueError("LLM_API_KEY is not configured")
        scenario = get_scenario(scenario_id)
        documents = self.retrieve(question)
        context = "\n\n".join(
            f"[资料 {index}] {doc.page_content}" for index, doc in enumerate(documents, 1)
        )
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "你是第三方医学检验企业的内部知识助手。只能依据给定资料作答；"
                    "资料不足时必须明确说明，不得编造检测要求、诊断结论或营销承诺。"
                    "回答应给出可执行步骤，并用[资料 N]标注依据。医疗内容仅供专业人员参考，"
                    "不能替代临床诊断。\n当前场景要求：{instruction}\n\n{context}",
                ),
                ("human", "{question}"),
            ]
        )
        llm = ChatOpenAI(
            api_key=LLM_API_KEY,
            base_url=LLM_BASE_URL,
            model=LLM_MODEL,
            temperature=0.2,
            max_tokens=2048,
        )
        answer = (prompt | llm).invoke(
            {
                "instruction": scenario["instruction"],
                "context": context,
                "question": question,
            }
        ).content
        sources = [
            {
                "source": Path(str(doc.metadata.get("source", "未知来源"))).name,
                "page": doc.metadata.get("page"),
                "snippet": doc.page_content[:300],
            }
            for doc in documents
        ]
        return {"answer": answer, "sources": sources, "scenario": scenario_id}

    def clear(self):
        self._vector_store = None
        self._read_store = None
        for directory in (CHROMA_DIR, DATA_DIR):
            if os.path.exists(directory):
                shutil.rmtree(directory)
        Path(DATA_DIR).mkdir(parents=True, exist_ok=True)

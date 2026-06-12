"""
RAG 管道核心模块 - 医学知识库助手
使用 BM25 关键词检索，专为中文医学文献优化
"""

import os
import re
from typing import List

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_community.retrievers import BM25Retriever

from config import BASE_DIR, DATA_DIR, CHROMA_DIR


def _get_llm_config():
    return {
        "api_key": os.environ.get("LLM_API_KEY", ""),
        "base_url": os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1"),
        "model": os.environ.get("LLM_MODEL", "deepseek-chat"),
    }


def load_document(file_path: str):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        loader = PyPDFLoader(file_path)
    elif ext in (".txt", ".md"):
        loader = TextLoader(file_path, encoding="utf-8")
    else:
        raise ValueError(f"Unsupported format: {ext}")
    return loader.load()


def split_documents(documents, chunk_size=800, chunk_overlap=100):
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n\n", "\n\n", "\n", ".", "!", "?", ";", ",", " ", ""],
    )
    return text_splitter.split_documents(documents)


def _tokenize_chinese(text: str) -> List[str]:
    tokens = []
    chinese_segments = re.findall(r'[\u4e00-\u9fff]+', text)
    for seg in chinese_segments:
        tokens.extend(list(seg))
        if len(seg) >= 2:
            tokens.extend(seg[i:i+2] for i in range(len(seg) - 1))
    english_tokens = re.findall(r'[a-zA-Z0-9]+', text.lower())
    tokens.extend(english_tokens)
    return tokens


def get_embedding_model():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def get_vector_store():
    return Chroma(
        persist_directory=CHROMA_DIR,
        embedding_function=get_embedding_model(),
    )


def add_documents_to_db(file_paths: List[str]):
    vectordb = Chroma(
        persist_directory=CHROMA_DIR,
        embedding_function=get_embedding_model(),
    )
    all_chunks = []
    for fp in file_paths:
        print(f"  Loading: {fp}")
        docs = load_document(fp)
        chunks = split_documents(docs)
        print(f"  Split into {len(chunks)} chunks")
        all_chunks.extend(chunks)
    if all_chunks:
        vectordb.add_documents(all_chunks)
        print(f"  Done, {len(all_chunks)} chunks total")
    return vectordb


def _get_all_documents():
    vectordb = get_vector_store()
    results = vectordb.get(include=["documents", "metadatas"])
    from langchain_core.documents import Document
    docs = []
    for i, content in enumerate(results.get("documents", [])):
        meta = results["metadatas"][i] if results.get("metadatas") else {}
        docs.append(Document(page_content=content, metadata=meta or {}))
    return docs


def create_qa_chain():
    cfg = _get_llm_config()

    if not cfg["api_key"]:
        raise ValueError("LLM_API_KEY not configured in .env")

    llm = ChatOpenAI(
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
        model=cfg["model"],
        temperature=0.3,
        max_tokens=2048,
    )

    all_docs = _get_all_documents()
    retriever = BM25Retriever.from_documents(
        all_docs,
        preprocess_func=_tokenize_chinese,
        k=8,
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a senior medical knowledge assistant. Answer based on the retrieved medical documents.\n"
            "Be professional and rigorous. If info is not found, say so clearly. Never fabricate medical content.\n"
            "Answer in Chinese. Cite sources when possible.\n\n"
            "Retrieved medical literature:\n{context}",
        ),
        ("human", "{input}"),
    ])

    combine_docs_chain = create_stuff_documents_chain(llm, prompt)
    return create_retrieval_chain(retriever, combine_docs_chain)


def ask_question(qa_chain, question: str) -> dict:
    result = qa_chain.invoke({"input": question})
    return {
        "answer": result["answer"],
        "source_documents": result.get("context", []),
    }


if __name__ == "__main__":
    print("=" * 50)
    print("RAG Pipeline Test")
    print("=" * 50)
    print("\n[1] Embedding model...")
    emb = get_embedding_model()
    v = emb.embed_query("test")
    print(f"  Vector dim: {len(v)}")
    print("\n[2] Knowledge base status...")
    if os.path.exists(CHROMA_DIR) and os.listdir(CHROMA_DIR):
        all_docs = _get_all_documents()
        print(f"  Has KB, {len(all_docs)} chunks")
    else:
        print("  Empty, upload docs via Web UI")
    print("\nStart: streamlit run app.py")
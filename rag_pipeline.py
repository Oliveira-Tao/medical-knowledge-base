"""Document loading, chunking, and Chinese tokenization utilities."""

import os
import re
from typing import List

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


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

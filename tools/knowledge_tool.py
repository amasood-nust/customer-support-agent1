import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Type

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
INDEX_PATH = DATA_DIR / "faiss.index"
CHUNKS_PATH = DATA_DIR / "chunks.json"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EXPECTED_DIMENSION = 384

def _normalize_enabled() -> bool:
    # Streamlit secrets take precedence; environment variable supports other hosts.
    try:
        import streamlit as st
        value = st.secrets.get("EMBEDDING_NORMALIZE", None)
        if value is not None:
            return str(value).lower() == "true"
    except Exception:
        pass
    return os.getenv("EMBEDDING_NORMALIZE", "false").lower() == "true"

@lru_cache(maxsize=1)
def load_resources():
    if not INDEX_PATH.is_file() or not CHUNKS_PATH.is_file():
        raise FileNotFoundError(
            "Missing data/faiss.index or data/chunks.json. "
            "Upload both files to the repository's data/ folder."
        )

    index = faiss.read_index(str(INDEX_PATH))
    with CHUNKS_PATH.open("r", encoding="utf-8") as f:
        chunks = json.load(f)

    if not isinstance(chunks, list):
        raise ValueError("chunks.json must contain a JSON list.")
    if index.d != EXPECTED_DIMENSION:
        raise ValueError(
            f"FAISS dimension is {index.d}; expected {EXPECTED_DIMENSION}."
        )
    if index.ntotal != len(chunks):
        raise ValueError(
            f"FAISS has {index.ntotal} vectors but chunks.json has "
            f"{len(chunks)} records."
        )

    # The supplied chunks use chunk_id 0..12. This confirms positional mapping.
    ids = [int(c["chunk_id"]) for c in chunks]
    if ids != list(range(len(chunks))):
        raise ValueError(
            "Chunk IDs are not sequential from zero. The current positional "
            "mapping cannot safely map FAISS results to chunks.json."
        )
    if any(not isinstance(c.get("text"), str) for c in chunks):
        raise ValueError("Every chunk must contain a text string.")

    model = SentenceTransformer(MODEL_NAME)
    return index, chunks, model

def search_knowledge(query: str, top_k: int = 4) -> str:
    if not query or not query.strip():
        return "Please provide a non-empty search query."
    try:
        index, chunks, model = load_resources()
        vector = model.encode(
            [query.strip()],
            convert_to_numpy=True,
            normalize_embeddings=_normalize_enabled()
        )
        vector = np.ascontiguousarray(vector, dtype=np.float32)
        if vector.shape[1] != index.d:
            return (
                f"Query embedding dimension {vector.shape[1]} does not match "
                f"FAISS dimension {index.d}."
            )

        k = max(1, min(int(top_k), 8, index.ntotal))
        distances, positions = index.search(vector, k)
        results = []
        for rank, pos in enumerate(positions[0], start=1):
            if pos < 0:
                continue
            chunk = chunks[int(pos)]
            results.append(
                f"Result {rank}\n"
                f"Chunk ID: {chunk.get('chunk_id')}\n"
                f"Source: {chunk.get('source', 'Unknown')}\n"
                f"FAISS score: {float(distances[0][rank-1]):.4f}\n"
                f"Text:\n{chunk['text']}"
            )
        return "\n\n---\n\n".join(results) if results else (
            "No knowledge chunks were returned."
        )
    except Exception as exc:
        return f"Knowledge search error: {type(exc).__name__}: {exc}"

class KnowledgeInput(BaseModel):
    query: str = Field(..., description="Question or topic to search in ShopEase policies.")
    top_k: int = Field(4, ge=1, le=8, description="Number of chunks to retrieve.")

class CompanyKnowledgeTool(BaseTool):
    name: str = "Company Knowledge Search"
    description: str = (
        "Search ShopEase company policies and information: shipping, delivery, "
        "returns, exchanges, refunds, payments, cancellation, warranty, privacy, "
        "support hours, and escalation rules. Use for general policy questions."
    )
    args_schema: Type[BaseModel] = KnowledgeInput

    def _run(self, query: str, top_k: int = 4) -> str:
        return search_knowledge(query, top_k)

company_knowledge_tool = CompanyKnowledgeTool()

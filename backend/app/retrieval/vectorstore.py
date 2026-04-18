"""
vectorstore.py — Single ChromaDB connection shared across the app.

WHY singleton pattern:
  If retriever.py AND rag_chain.py both create their own ChromaDB
  connections, we waste memory and risk data inconsistency.
  Instead, both import `get_vectorstore()` which always returns
  the SAME instance.
"""

from functools import lru_cache
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from app.config import settings


@lru_cache(maxsize=1)
def get_embedding_function() -> HuggingFaceEmbeddings:
    """
    Returns the embedding function (cached after first call).

    WHY lru_cache: Loading the sentence-transformer model takes ~3 seconds.
    We never want to load it more than once per app lifecycle.
    """
    print("🔄 Loading embedding model...")
    embeddings = HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )
    print("✅ Embedding model ready.")
    return embeddings


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    """
    Returns the ChromaDB vectorstore (cached after first call).

    WHY lru_cache: ChromaDB loads the persisted index from disk.
    We only want to do this once, not on every API request.
    """
    return Chroma(
        collection_name=settings.chroma_collection_name,
        embedding_function=get_embedding_function(),
        persist_directory=settings.chroma_persist_dir,
    )


def get_collection_count() -> int:
    """Returns number of chunks currently stored."""
    vs = get_vectorstore()
    return vs._collection.count()
"""
embedder.py — Converts code chunks into vectors and stores in ChromaDB.

WHY local embeddings (sentence-transformers) over OpenAI embeddings:
  - FREE (no API cost, runs on your machine)
  - FAST (no network latency)
  - PRIVATE (code never leaves your machine)
  - Good enough quality for code search

The model 'all-MiniLM-L6-v2' produces 384-dimensional vectors.
Each chunk becomes one vector in ChromaDB.
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from chromadb.config import Settings
from langchain_core.documents import Document

from app.config import settings
from app.ingestion.chunker import CodeChunk


class CodeEmbedder:
    """
    Embeds CodeChunk objects and stores them in ChromaDB.

    Internally uses LangChain's Chroma wrapper because:
    - It handles batching automatically
    - It gives us LangChain-compatible retriever for free later
    - Less boilerplate than raw ChromaDB client

    Usage:
        embedder = CodeEmbedder()
        embedder.embed_and_store(chunks)
        # Later:
        results = embedder.similarity_search("how is password hashed?")
    """

    def __init__(self):
        print("🔄 Loading embedding model (first time may take ~1 min to download)...")
        self.embedding_function = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},   # Use CPU (no GPU needed)
            encode_kwargs={"normalize_embeddings": True}
            # WHY normalize: Cosine similarity works best with unit vectors
        )
        print(f"✅ Embedding model loaded: {settings.embedding_model}")

        # Initialize ChromaDB with LangChain wrapper
        self.vectorstore = Chroma(
            collection_name=settings.chroma_collection_name,
            embedding_function=self.embedding_function,
            persist_directory=settings.chroma_persist_dir,
        )
        print(f"✅ ChromaDB initialized at: {settings.chroma_persist_dir}")

    def embed_and_store(self, chunks: list[CodeChunk], batch_size: int = 50) -> int:
        """
        Converts chunks to vectors and stores them in ChromaDB.

        Args:
            chunks: List of CodeChunk objects to embed
            batch_size: Process this many chunks at a time.
                       WHY: Embedding all at once can OOM on low-RAM machines.

        Returns:
            Number of chunks successfully stored.
        """
        if not chunks:
            print("⚠️  No chunks to embed.")
            return 0

        # Convert CodeChunk → LangChain Document
        # WHY Document: LangChain's Chroma wrapper expects this format
        documents = []
        for chunk in chunks:
            doc = Document(
                page_content=chunk.content,
                metadata={
                    "chunk_id":   chunk.chunk_id,
                    "source":     chunk.source_file,
                    "filename":   chunk.metadata.get("filename", ""),
                    "language":   chunk.language,
                    "chunk_type": chunk.chunk_type,
                    "chunk_name": chunk.chunk_name,
                    "start_line": chunk.start_line,
                    "end_line":   chunk.end_line,
                }
            )
            documents.append(doc)

        # Store in batches
        total_stored = 0
        for i in range(0, len(documents), batch_size):
            batch = documents[i: i + batch_size]
            ids = [chunk.chunk_id for chunk in chunks[i: i + batch_size]]

            # WHY custom IDs: If we re-index a file, same chunk_id
            # means ChromaDB UPDATES instead of creating duplicates
            self.vectorstore.add_documents(documents=batch, ids=ids)
            total_stored += len(batch)
            print(f"  💾 Stored batch {i // batch_size + 1}: {total_stored}/{len(documents)} chunks")

        print(f"\n✅ Embedding complete! {total_stored} chunks stored in ChromaDB.")
        return total_stored

    def get_collection_stats(self) -> dict:
        """Returns info about what's currently stored in ChromaDB."""
        count = self.vectorstore._collection.count()
        return {
            "total_chunks": count,
            "collection_name": settings.chroma_collection_name,
            "persist_dir": settings.chroma_persist_dir,
        }

    def clear_collection(self) -> None:
        """
        Deletes all stored chunks.
        WHY: Useful when re-indexing a repo from scratch to avoid
        stale/duplicate data from old versions of files.
        """
        self.vectorstore._collection.delete(
            where={"chunk_type": {"$in": [
                "function", "class", "module",
                "async_function", "block"
            ]}}
        )
        print("🗑️  Collection cleared.")
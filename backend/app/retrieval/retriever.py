"""
retriever.py — Finds relevant code chunks for a given query.

WHY this layer exists:
  rag_chain.py shouldn't know HOW retrieval works — only that it
  gets relevant documents back. This separation means we could swap
  ChromaDB for Pinecone tomorrow and rag_chain.py wouldn't change.

  This is the Dependency Inversion principle — depend on interfaces,
  not implementations.
"""

from dataclasses import dataclass
from langchain_chroma import Chroma
from app.retrieval.vectorstore import get_vectorstore


@dataclass
class RetrievedChunk:
    """
    Clean result object returned by the retriever.

    WHY not return raw LangChain Documents?
    Our API layer shouldn't depend on LangChain internals.
    This dataclass is our own type — stable even if LangChain changes.
    """
    content: str
    source_file: str
    chunk_name: str
    chunk_type: str
    start_line: int
    end_line: int
    language: str
    relevance_score: float  # Lower = more similar in ChromaDB


class CodeRetriever:
    """
    Retrieves relevant code chunks from ChromaDB for a given query.

    Usage:
        retriever = CodeRetriever()
        chunks = retriever.retrieve("how is password hashed?")
        for chunk in chunks:
            print(chunk.source_file, chunk.chunk_name)
    """

    def __init__(self, k: int = 4):
        """
        Args:
            k: Number of chunks to retrieve per query.
               WHY 4: Enough context without overwhelming the LLM's
               context window. Groq's LLaMA has 8k tokens — 4 code
               chunks fit comfortably with room for the answer.
        """
        self.k = k
        self.vectorstore: Chroma = get_vectorstore()

    def retrieve(self, query: str, k: int = None) -> list[RetrievedChunk]:
        """
        Finds the most semantically relevant chunks for a query.

        Args:
            query: Natural language question about the codebase
            k: Override default k if needed

        Returns:
            List of RetrievedChunk objects, sorted by relevance
        """
        if not query or not query.strip():
            return []

        num_results = k or self.k

        # similarity_search_with_score returns (Document, score) tuples
        # WHY with_score: We can filter out irrelevant results below threshold
        results = self.vectorstore.similarity_search_with_score(
            query=query.strip(),
            k=num_results
        )

        retrieved = []
        for doc, score in results:
            # ChromaDB uses L2 distance — lower score = more similar
            # WHY threshold 1.5: Empirically, scores > 1.5 are usually
            # irrelevant matches (querying something not in the codebase)
            if score > 2.0:
                continue

            chunk = RetrievedChunk(
                content=doc.page_content,
                source_file=doc.metadata.get("source", "unknown"),
                chunk_name=doc.metadata.get("chunk_name", "unknown"),
                chunk_type=doc.metadata.get("chunk_type", "unknown"),
                start_line=doc.metadata.get("start_line", 0),
                end_line=doc.metadata.get("end_line", 0),
                language=doc.metadata.get("language", "unknown"),
                relevance_score=round(score, 4),
            )
            retrieved.append(chunk)

        return retrieved

    def retrieve_by_file(
        self, query: str, filename: str, k: int = None
    ) -> list[RetrievedChunk]:
        """
        Retrieves chunks filtered to a specific file.

        WHY: Sometimes users ask "In user_auth.py, how does X work?"
        We use ChromaDB metadata filtering to scope the search.
        """
        num_results = k or self.k

        results = self.vectorstore.similarity_search_with_score(
            query=query.strip(),
            k=num_results,
            filter={"filename": filename}   # ChromaDB metadata filter
        )

        retrieved = []
        for doc, score in results:
            chunk = RetrievedChunk(
                content=doc.page_content,
                source_file=doc.metadata.get("source", "unknown"),
                chunk_name=doc.metadata.get("chunk_name", "unknown"),
                chunk_type=doc.metadata.get("chunk_type", "unknown"),
                start_line=doc.metadata.get("start_line", 0),
                end_line=doc.metadata.get("end_line", 0),
                language=doc.metadata.get("language", "unknown"),
                relevance_score=round(score, 4),
            )
            retrieved.append(chunk)

        return retrieved

    def get_all_sources(self) -> list[str]:
        """
        Returns list of all indexed source files.
        WHY: Useful for the frontend to show "indexed files" panel.
        """
        vs = self.vectorstore
        results = vs.get(include=["metadatas"])
        sources = list({
            m.get("source", "")
            for m in results["metadatas"]
            if m.get("source")
        })
        return sorted(sources)
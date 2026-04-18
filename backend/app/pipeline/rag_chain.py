"""
rag_chain.py — The core RAG pipeline that answers questions about code.

HOW IT WORKS:
  1. Retrieve relevant chunks from ChromaDB (done by retriever.py)
  2. Format chunks into a context string
  3. Build a prompt: "Given this code context, answer the question"
  4. Send to Groq LLM (LLaMA 3.1)
  5. Return answer + source citations

WHY LangChain here:
  LangChain's prompt templates and chain abstractions let us swap
  the LLM (Groq → OpenAI → local Ollama) with ONE line change.
"""

from dataclasses import dataclass, field
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

from app.config import settings
from app.retrieval.retriever import CodeRetriever, RetrievedChunk


@dataclass
class RAGResponse:
    """
    Structured response returned by the RAG pipeline.

    WHY structured: The API layer gets a clean object, not a raw string.
    We can add fields (confidence, follow_up_questions) without breaking
    existing code.
    """
    answer: str
    sources: list[dict] = field(default_factory=list)
    query: str = ""
    chunks_used: int = 0
    model_used: str = ""


# ------------------------------------------------------------------
# The Prompt — most important part of any RAG system
# ------------------------------------------------------------------
# WHY this specific prompt structure:
# 1. "Senior software engineer" persona → more technical, precise answers
# 2. Explicit instruction to cite files → forces source attribution
# 3. "If not in context, say so" → prevents hallucination
# 4. Code block formatting → clean output for our React UI
# ------------------------------------------------------------------

CODESENSEI_PROMPT = ChatPromptTemplate.from_template("""
You are CodeSensei, an expert AI assistant that answers questions about \
codebases. You help developers understand code quickly and accurately.

CONTEXT (relevant code chunks retrieved from the codebase):
{context}

QUESTION: {question}

INSTRUCTIONS:
1. Answer based ONLY on the code provided in the context above.
2. Always mention which file and function the answer comes from.
3. If the answer requires code, format it in a markdown code block.
4. If the context doesn't contain enough information, say:
   "I couldn't find relevant code for this in the indexed files."
5. Be concise but complete. Think like a senior engineer explaining
   to a junior developer.

ANSWER:
""")


class RAGChain:
    """
    Orchestrates the full RAG pipeline: retrieve → prompt → LLM → answer.

    Usage:
        chain = RAGChain()
        response = chain.query("How is the password hashed?")
        print(response.answer)
        print(response.sources)
    """

    def __init__(self):
        # Initialize Groq LLM
        # WHY temperature=0.1: We want factual, consistent answers about code.
        # Higher temperature → more creative but less accurate for code Q&A.
        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model_name=settings.groq_model_name,
            temperature=0.1,
            max_tokens=1024,
        )

        self.retriever = CodeRetriever(k=4)
        self.output_parser = StrOutputParser()
        print(f"✅ RAGChain initialized with model: {settings.groq_model_name}")

    def query(self, question: str) -> RAGResponse:
        """
        Main method — answers a question about the codebase.

        Args:
            question: Natural language question from the user

        Returns:
            RAGResponse with answer + source citations
        """
        if not question or not question.strip():
            return RAGResponse(
                answer="Please provide a valid question.",
                query=question
            )

        # Step 1: Retrieve relevant chunks
        chunks = self.retriever.retrieve(question)

        if not chunks:
            return RAGResponse(
                answer=(
                    "I couldn't find relevant code for this question "
                    "in the indexed files. Try rephrasing or make sure "
                    "the relevant files have been indexed."
                ),
                query=question,
                chunks_used=0,
                model_used=settings.groq_model_name,
            )

        # Step 2: Format chunks into context string
        context = self._format_context(chunks)

        # Step 3: Build and run the chain
        # WHY LCEL (LangChain Expression Language):
        # The | pipe syntax creates a composable chain.
        # Each step's output becomes the next step's input.
        chain = (
            {
                "context": lambda _: context,
                "question": RunnablePassthrough()
            }
            | CODESENSEI_PROMPT
            | self.llm
            | self.output_parser
        )

        # Step 4: Invoke chain
        answer = chain.invoke(question)

        # Step 5: Build source citations
        sources = self._build_sources(chunks)

        return RAGResponse(
            answer=answer.strip(),
            sources=sources,
            query=question,
            chunks_used=len(chunks),
            model_used=settings.groq_model_name,
        )

    def query_with_file_filter(
        self, question: str, filename: str
    ) -> RAGResponse:
        """
        Answers a question scoped to a specific file.
        e.g. "In user_auth.py, what does generate_token do?"
        """
        chunks = self.retriever.retrieve_by_file(question, filename)

        if not chunks:
            return RAGResponse(
                answer=f"No relevant code found in '{filename}' for this question.",
                query=question,
                model_used=settings.groq_model_name,
            )

        context = self._format_context(chunks)

        chain = (
            {
                "context": lambda _: context,
                "question": RunnablePassthrough()
            }
            | CODESENSEI_PROMPT
            | self.llm
            | self.output_parser
        )

        answer = chain.invoke(question)

        return RAGResponse(
            answer=answer.strip(),
            sources=self._build_sources(chunks),
            query=question,
            chunks_used=len(chunks),
            model_used=settings.groq_model_name,
        )

    def _format_context(self, chunks: list[RetrievedChunk]) -> str:
        """
        Formats retrieved chunks into a readable context string for the LLM.

        WHY this format: We include file name, function name, and line numbers
        so the LLM can reference them in its answer naturally.
        """
        context_parts = []

        for i, chunk in enumerate(chunks, 1):
            part = (
                f"--- Chunk {i} ---\n"
                f"File: {chunk.source_file}\n"
                f"Function/Class: {chunk.chunk_name}\n"
                f"Lines: {chunk.start_line}–{chunk.end_line}\n"
                f"Language: {chunk.language}\n"
                f"Code:\n{chunk.content}\n"
            )
            context_parts.append(part)

        return "\n".join(context_parts)

    def _build_sources(self, chunks: list[RetrievedChunk]) -> list[dict]:
        """
        Builds a clean list of source citations for the API response.
        Deduplicates by source file + chunk name.
        """
        seen = set()
        sources = []

        for chunk in chunks:
            key = f"{chunk.source_file}::{chunk.chunk_name}"
            if key not in seen:
                seen.add(key)
                sources.append({
                    "file": chunk.source_file,
                    "function": chunk.chunk_name,
                    "type": chunk.chunk_type,
                    "lines": f"{chunk.start_line}–{chunk.end_line}",
                    "language": chunk.language,
                    "relevance_score": chunk.relevance_score,
                })

        return sources
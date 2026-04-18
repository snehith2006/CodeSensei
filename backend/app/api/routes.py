"""
routes.py — All FastAPI route handlers.

WHY separate routes from main.py:
  main.py should only handle app setup (CORS, middleware, startup).
  routes.py handles business logic routing.
  This keeps main.py clean and lets us add more route files later
  (e.g., routes_auth.py, routes_admin.py) without touching main.py.

Endpoints:
  GET  /health          → Check API is alive + ChromaDB stats
  POST /query           → Ask a question about the codebase
  POST /index           → Index a repository
  GET  /sources         → List all indexed files
  DELETE /index/clear   → Clear the index
"""

import os
from fastapi import APIRouter, HTTPException, status
from app.api.schemas import (
    QueryRequest, QueryResponse,
    IndexRequest, IndexResponse,
    SourcesResponse, HealthResponse,
    ErrorResponse, SourceCitation
)
from app.retrieval.vectorstore import get_vectorstore, get_collection_count
from app.retrieval.retriever import CodeRetriever
from app.pipeline.rag_chain import RAGChain

# APIRouter = a mini-app we attach to the main FastAPI app
# WHY prefix="/api/v1": Versioning from day 1. When we release v2,
# old clients still work on /api/v1.
router = APIRouter(prefix="/api/v1", tags=["CodeSensei"])

# ------------------------------------------------------------------
# Lazy-loaded singletons
# WHY lazy: Don't load models at import time — only when first request
# arrives. This makes startup faster and errors more visible.
# ------------------------------------------------------------------
_rag_chain: RAGChain | None = None
_retriever: CodeRetriever | None = None


def get_rag_chain() -> RAGChain:
    global _rag_chain
    if _rag_chain is None:
        _rag_chain = RAGChain()
    return _rag_chain


def get_retriever() -> CodeRetriever:
    global _retriever
    if _retriever is None:
        _retriever = CodeRetriever()
    return _retriever


# ------------------------------------------------------------------
# Routes
# ------------------------------------------------------------------

@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Check if the API is running and ChromaDB has indexed data."
)
async def health_check():
    """
    WHY a health endpoint: Frontend checks this on load to show
    'Ready' or 'No files indexed yet' state to the user.
    Also used by deployment platforms (Railway, Render) to verify
    the service is alive.
    """
    try:
        count = get_collection_count()
        return HealthResponse(
            status="ok",
            message="CodeSensei API is running",
            chunks_indexed=count,
            model="llama-3.1-8b-instant"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service unavailable: {str(e)}"
        )


@router.post(
    "/query",
    response_model=QueryResponse,
    summary="Query the Codebase",
    description="Ask a natural language question about the indexed codebase."
)
async def query_codebase(request: QueryRequest):
    """
    Main endpoint — answers questions about the codebase.

    Flow:
      1. Validate request (Pydantic does this automatically)
      2. Check ChromaDB has data
      3. Run RAG pipeline
      4. Return structured response
    """
    # Guard: ensure something is indexed
    count = get_collection_count()
    if count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No code has been indexed yet. Use POST /api/v1/index first."
        )

    try:
        chain = get_rag_chain()

        # Route to file-scoped query if filename provided
        if request.filename:
            response = chain.query_with_file_filter(
                request.question,
                request.filename
            )
        else:
            response = chain.query(request.question)

        # Convert source dicts → SourceCitation Pydantic models
        sources = [SourceCitation(**s) for s in response.sources]

        return QueryResponse(
            success=True,
            answer=response.answer,
            sources=sources,
            query=response.query,
            chunks_used=response.chunks_used,
            model_used=response.model_used,
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}"
        )


@router.post(
    "/index",
    response_model=IndexResponse,
    summary="Index a Repository",
    description="Ingest and index a codebase directory into ChromaDB."
)
async def index_repository(request: IndexRequest):
    """
    Indexes a repository directory.

    WHY this endpoint exists: The frontend needs a way to trigger
    re-indexing when new files are added to the repo.

    Steps:
      1. Validate repo path exists
      2. Load all code files
      3. Chunk them
      4. Embed + store in ChromaDB
    """
    # Resolve path
    repo_path = os.path.abspath(request.repo_path)

    if not os.path.exists(repo_path):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository path does not exist: {repo_path}"
        )

    if not os.path.isdir(repo_path):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Path is not a directory: {repo_path}"
        )

    try:
        from app.ingestion.loader import RepoLoader
        from app.ingestion.chunker import CodeChunker
        from app.ingestion.embedder import CodeEmbedder

        # Load
        loader = RepoLoader(repo_path)
        files = loader.load()

        if not files:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No supported code files found in the repository."
            )

        # Chunk
        chunker = CodeChunker()
        chunks = chunker.chunk_many(files)

        # Embed + store
        embedder = CodeEmbedder()

        # Replace-only indexing policy:
        # every new indexing run starts from a clean collection so stale
        # files from older repositories never remain in sidebar results.
        embedder.clear_collection()

        count = embedder.embed_and_store(chunks)

        return IndexResponse(
            success=True,
            message=f"Successfully indexed {len(files)} files into {count} chunks.",
            files_indexed=len(files),
            chunks_created=count,
            repo_path=repo_path,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Indexing failed: {str(e)}"
        )


@router.get(
    "/sources",
    response_model=SourcesResponse,
    summary="List Indexed Sources",
    description="Returns all source files currently indexed in ChromaDB."
)
async def get_sources():
    """
    WHY this endpoint: The React frontend uses this to show the user
    which files are indexed and allow file-scoped queries.
    """
    try:
        retriever = get_retriever()
        sources = retriever.get_all_sources()
        count = get_collection_count()

        return SourcesResponse(
            success=True,
            sources=sources,
            total_files=len(sources),
            total_chunks=count,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch sources: {str(e)}"
        )


@router.delete(
    "/index/clear",
    summary="Clear Index",
    description="Deletes all indexed chunks from ChromaDB."
)
async def clear_index():
    """
    WHY: When a user wants to re-index a completely different repo,
    they should clear stale data first.
    """
    try:
        from app.ingestion.embedder import CodeEmbedder
        embedder = CodeEmbedder()
        embedder.clear_collection()

        return {
            "success": True,
            "message": "Index cleared successfully."
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear index: {str(e)}"
        )
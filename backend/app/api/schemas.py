"""
schemas.py — Pydantic models for API request/response validation.

WHY Pydantic:
  1. Auto-validates incoming request data (wrong types → 422 error)
  2. Auto-generates OpenAPI docs (visible at /docs)
  3. Gives us type hints throughout the codebase
  4. Serializes Python objects → JSON automatically

Think of schemas as contracts between frontend and backend.
"""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional


# ------------------------------------------------------------------
# Request Models (what the frontend sends TO us)
# ------------------------------------------------------------------

class QueryRequest(BaseModel):
    """Request body for asking a question about the codebase."""

    question: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Natural language question about the codebase",
        examples=["How is the password hashed?"]
    )
    filename: Optional[str] = Field(
        default=None,
        description="Optional: scope the search to a specific file",
        examples=["user_auth.py"]
    )
    k: Optional[int] = Field(
        default=4,
        ge=1,
        le=10,
        description="Number of chunks to retrieve (1-10)"
    )

    @field_validator("question")
    @classmethod
    def question_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Question cannot be empty or whitespace")
        return v.strip()


class IndexRequest(BaseModel):
    """Request body for indexing a repository."""

    repo_path: str = Field(
        ...,
        description="Absolute or relative path to the repository to index",
        examples=["./sample_repo"]
    )
    clear_existing: bool = Field(
        default=False,
        description="If True, clears existing index before re-indexing"
    )

    @field_validator("repo_path")
    @classmethod
    def path_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("repo_path cannot be empty")
        return v.strip()


# ------------------------------------------------------------------
# Response Models (what we send BACK to frontend)
# ------------------------------------------------------------------

class SourceCitation(BaseModel):
    """A single source file citation."""
    file: str
    function: str
    type: str
    lines: str
    language: str
    relevance_score: float


class QueryResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    """Response for a codebase question."""
    success: bool
    answer: str
    sources: list[SourceCitation]
    query: str
    chunks_used: int
    model_used: str


class IndexResponse(BaseModel):
    """Response after indexing a repository."""
    success: bool
    message: str
    files_indexed: int
    chunks_created: int
    repo_path: str


class SourcesResponse(BaseModel):
    """Response listing all indexed source files."""
    success: bool
    sources: list[str]
    total_files: int
    total_chunks: int


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    message: str
    chunks_indexed: int
    model: str


class ErrorResponse(BaseModel):
    """Standard error response shape."""
    success: bool = False
    error: str
    detail: Optional[str] = None
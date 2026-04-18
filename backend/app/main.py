"""
main.py — FastAPI application entry point.

WHY this file is kept minimal:
  main.py only does 3 things:
  1. Creates the FastAPI app instance
  2. Configures CORS (so React frontend can call us)
  3. Registers routers

  All business logic lives in routes.py and below.
  This separation makes the app easy to test and extend.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.routes import router
from app.config import settings


# ------------------------------------------------------------------
# Lifespan: runs on startup and shutdown
# WHY lifespan over @app.on_event: on_event is deprecated in
# FastAPI 0.93+. Lifespan is the modern recommended approach.
# ------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: pre-load the embedding model so the first API request
    isn't slow (model loading takes ~3 seconds).
    """
    print("\n🚀 CodeSensei API starting up...")
    print(f"   Model: {settings.groq_model_name}")
    print(f"   ChromaDB: {settings.chroma_persist_dir}")
    print(f"   Debug: {settings.debug}")

    # Pre-load embedding model into cache
    from app.retrieval.vectorstore import get_embedding_function
    get_embedding_function()
    print("✅ Embedding model pre-loaded.")
    print("✅ API ready at http://localhost:8000\n")

    yield  # App runs here

    # Shutdown cleanup (if needed)
    print("\n👋 CodeSensei API shutting down...")


# ------------------------------------------------------------------
# App instance
# ------------------------------------------------------------------
app = FastAPI(
    title="CodeSensei API",
    description=(
        "AI-powered codebase Q&A and onboarding tool. "
        "Index any repository and ask natural language questions about it."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",       # Swagger UI at /docs
    redoc_url="/redoc",     # ReDoc UI at /redoc
)


# ------------------------------------------------------------------
# CORS Middleware
# WHY CORS: Browsers block requests from one origin (localhost:3000)
# to another (localhost:8000) by default. CORS headers tell the
# browser "this is allowed".
# ------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",    # React dev server
        "http://localhost:5173",    # Vite dev server
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],            # GET, POST, PUT, DELETE, OPTIONS
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# Register routes
# ------------------------------------------------------------------
app.include_router(router)


# ------------------------------------------------------------------
# Root endpoint
# ------------------------------------------------------------------
@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to CodeSensei API",
        "docs": "http://localhost:8000/docs",
        "health": "http://localhost:8000/api/v1/health",
    }
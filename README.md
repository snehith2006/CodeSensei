# 🤖 CodeSensei — AI-Powered Codebase Q&A Tool

> Ask natural language questions about any codebase and get answers
> with source citations, powered by RAG + LLaMA 3.

## ✨ Features
- 🧠 RAG pipeline with ChromaDB vector search
- 🌳 AST-based code chunking (not naive text splitting)
- ⚡ Groq LLaMA 3 for fast, accurate answers  
- 📄 Source citations with file + line numbers
- 🔍 File-scoped queries
- 🎨 Dark developer UI built with React

## 🛠 Tech Stack
| Layer | Technology |
|-------|------------|
| LLM | Groq (LLaMA 3.1 8B) |
| RAG Framework | LangChain |
| Vector DB | ChromaDB |
| Embeddings | HuggingFace sentence-transformers |
| Backend | FastAPI + Python |
| Frontend | React.js + Vite |

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 20.19+ or 22+
- Groq API key (free at console.groq.com)

### Backend Setup
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt

cp .env.example .env
# Edit .env and add your GROQ_API_KEY

uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000**

## 📖 How It Works
1. **Index** — Point at any local repo, AST chunker splits code
   by functions and classes
2. **Embed** — sentence-transformers converts chunks to vectors
   stored in ChromaDB  
3. **Retrieve** — User question matched against stored vectors
4. **Generate** — Top chunks sent to LLaMA 3 with answer + citations

## 📁 Project Structure
```
codesensei/
├── backend/
│   ├── app/
│   │   ├── ingestion/    ← File loader + AST chunker + embedder
│   │   ├── retrieval/    ← ChromaDB vector store + retriever
│   │   ├── pipeline/     ← LangChain RAG chain
│   │   └── api/          ← FastAPI routes + schemas
│   └── requirements.txt
└── frontend/
    └── src/
        ├── components/   ← Chat, Sidebar, Index panel
        └── services/     ← API service layer
```
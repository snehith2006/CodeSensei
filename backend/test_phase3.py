"""
test_phase3.py — Tests the full RAG query pipeline.

Run with: python test_phase3.py
Tests: vectorstore → retriever → rag_chain → answer
"""

import sys
sys.path.insert(0, ".")

from dotenv import load_dotenv
load_dotenv()


def test_vectorstore():
    print("\n" + "="*50)
    print("  TEST 1: VectorStore Connection")
    print("="*50)

    from app.retrieval.vectorstore import get_vectorstore, get_collection_count

    vs = get_vectorstore()
    count = get_collection_count()

    assert count > 0, (
        "ChromaDB is empty! Run test_phase2.py first to populate it."
    )
    print(f"✅ ChromaDB connected — {count} chunks indexed")


def test_retriever():
    print("\n" + "="*50)
    print("  TEST 2: CodeRetriever")
    print("="*50)

    from app.retrieval.retriever import CodeRetriever

    retriever = CodeRetriever(k=3)

    # Test 1: Basic retrieval
    print("\n🔍 Query: 'how is password hashed?'")
    results = retriever.retrieve("how is password hashed?")
    assert len(results) > 0, "No results returned"
    print(f"✅ Retrieved {len(results)} chunks")
    for r in results:
        print(f"   📄 {r.source_file}::{r.chunk_name} "
              f"(score: {r.relevance_score})")

    # Test 2: Division/error handling query
    print("\n🔍 Query: 'what happens when dividing by zero?'")
    results2 = retriever.retrieve("what happens when dividing by zero?")
    assert len(results2) > 0, "No results for division query"
    print(f"✅ Retrieved {len(results2)} chunks")
    for r in results2:
        print(f"   📄 {r.source_file}::{r.chunk_name} "
              f"(score: {r.relevance_score})")

    # Test 3: Get all sources
    print("\n📁 All indexed sources:")
    sources = retriever.get_all_sources()
    assert len(sources) > 0, "No sources found"
    for s in sources:
        print(f"   - {s}")

    print("\n✅ Retriever test passed!")


def test_rag_chain():
    print("\n" + "="*50)
    print("  TEST 3: RAG Chain (LLM Answer Generation)")
    print("="*50)

    from app.pipeline.rag_chain import RAGChain

    chain = RAGChain()

    # Test 1: Password hashing question
    print("\n💬 Question: 'How is the password hashed in this codebase?'")
    print("⏳ Calling Groq API...\n")

    response = chain.query("How is the password hashed in this codebase?")

    assert response.answer, "Empty answer returned"
    assert response.chunks_used > 0, "No chunks were used"
    assert len(response.sources) > 0, "No sources cited"

    print(f"🤖 Answer:\n{response.answer}")
    print(f"\n📚 Sources cited ({len(response.sources)}):")
    for s in response.sources:
        print(f"   📄 {s['file']} → {s['function']} "
              f"(lines {s['lines']})")
    print(f"\n📊 Chunks used: {response.chunks_used}")
    print(f"🤖 Model: {response.model_used}")

    # Test 2: Division by zero question
    print("\n" + "-"*40)
    print("\n💬 Question: 'What happens if I divide by zero?'")
    print("⏳ Calling Groq API...\n")

    response2 = chain.query("What happens if I divide by zero?")
    assert response2.answer, "Empty answer for division question"

    print(f"🤖 Answer:\n{response2.answer}")
    print(f"\n📚 Sources: {[s['function'] for s in response2.sources]}")

    # Test 3: Out-of-scope question
    print("\n" + "-"*40)
    print("\n💬 Question: 'How do I connect to a database?'")
    print("⏳ Calling Groq API...\n")

    response3 = chain.query("How do I connect to a database?")
    print(f"🤖 Answer:\n{response3.answer}")
    # Should say it couldn't find relevant code

    print("\n✅ RAG Chain test passed!")


def run_all():
    print("\n🚀 Phase 3 — RAG Query Pipeline Tests\n")

    try:
        test_vectorstore()
        test_retriever()
        test_rag_chain()

        print("\n" + "="*50)
        print("🎉 ALL PHASE 3 TESTS PASSED!")
        print("="*50)
        print("\nRAG pipeline is working end-to-end.")
        print("CodeSensei can now answer questions about code!")
        print("Ready for Phase 4: FastAPI Backend.\n")

    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    run_all()
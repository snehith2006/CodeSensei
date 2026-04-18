"""
test_phase2.py — Tests the full ingestion pipeline.

Run with: python test_phase2.py
Tests: loader → chunker → embedder → ChromaDB
"""

import sys
import os
sys.path.insert(0, ".")

from dotenv import load_dotenv
load_dotenv()


def test_loader():
    print("\n" + "="*50)
    print("  TEST 1: RepoLoader")
    print("="*50)

    from app.ingestion.loader import RepoLoader

    loader = RepoLoader("./sample_repo")
    files = loader.load()

    assert len(files) >= 2, f"Expected 2+ files, got {len(files)}"
    print(f"✅ Loaded {len(files)} files")

    for f in files:
        print(f"   📄 {f.relative_path} | lang={f.language} | size={f.file_size}B")
        assert f.content, f"File content is empty: {f.filename}"
        assert f.language in ["python", "javascript", "markdown", "text"], \
            f"Unexpected language: {f.language}"

    print("✅ Loader test passed!")
    return files


def test_chunker(files):
    print("\n" + "="*50)
    print("  TEST 2: CodeChunker")
    print("="*50)

    from app.ingestion.chunker import CodeChunker

    chunker = CodeChunker()
    all_chunks = chunker.chunk_many(files)

    assert len(all_chunks) > 0, "No chunks created"
    print(f"\n✅ Created {len(all_chunks)} total chunks")

    # Verify Python AST chunking worked
    python_chunks = [c for c in all_chunks if c.language == "python"]
    function_chunks = [c for c in python_chunks if c.chunk_type == "function"]

    print(f"\n📊 Chunk breakdown:")
    chunk_types: dict = {}
    for c in all_chunks:
        chunk_types[c.chunk_type] = chunk_types.get(c.chunk_type, 0) + 1
    for ctype, count in chunk_types.items():
        print(f"   {ctype}: {count}")

    # Show sample chunk
    if function_chunks:
        sample = function_chunks[0]
        print(f"\n📌 Sample function chunk:")
        print(f"   ID:    {sample.chunk_id}")
        print(f"   Name:  {sample.chunk_name}")
        print(f"   Lines: {sample.start_line}–{sample.end_line}")
        print(f"   Preview: {sample.content[:100]}...")

    assert len(function_chunks) >= 4, \
        f"Expected 4+ function chunks from calculator.py + user_auth.py, got {len(function_chunks)}"

    print("\n✅ Chunker test passed!")
    return all_chunks


def test_embedder(chunks):
    print("\n" + "="*50)
    print("  TEST 3: CodeEmbedder")
    print("="*50)

    from app.ingestion.embedder import CodeEmbedder

    embedder = CodeEmbedder()

    # Clear first to avoid duplicates during testing
    embedder.clear_collection()

    # Embed all chunks
    count = embedder.embed_and_store(chunks)
    assert count == len(chunks), f"Expected {len(chunks)} stored, got {count}"

    # Verify stats
    stats = embedder.get_collection_stats()
    print(f"\n📊 ChromaDB stats: {stats}")
    assert stats["total_chunks"] > 0

    # Test similarity search
    print("\n🔍 Testing similarity search...")
    results = embedder.vectorstore.similarity_search(
        "how is password hashed?",
        k=2
    )
    assert len(results) > 0, "Similarity search returned no results"
    print(f"✅ Similarity search returned {len(results)} results")
    for r in results:
        print(f"   📄 Source: {r.metadata.get('source')} | "
              f"Chunk: {r.metadata.get('chunk_name')}")
        print(f"   Preview: {r.page_content[:80]}...")

    print("\n✅ Embedder test passed!")


def run_all():
    print("\n🚀 Phase 2 — Ingestion Pipeline Tests\n")

    try:
        files = test_loader()
        chunks = test_chunker(files)
        test_embedder(chunks)

        print("\n" + "="*50)
        print("🎉 ALL PHASE 2 TESTS PASSED!")
        print("="*50)
        print("\nChromaDB is populated and ready for querying.")
        print("You can now move to Phase 3.\n")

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
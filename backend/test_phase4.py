"""
test_phase4.py — Tests all FastAPI endpoints.

Run with: python test_phase4.py
Uses httpx to make real HTTP requests to a live server.
"""

import sys
import time
import threading
import uvicorn
import httpx

sys.path.insert(0, ".")
from dotenv import load_dotenv
load_dotenv()

BASE_URL = "http://localhost:8000"

def start_server():
    """Starts FastAPI server in a background thread for testing."""
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, ".")

    config = uvicorn.Config(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        log_level="error"
    )
    server = uvicorn.Server(config)
    server.run()

def wait_for_server(timeout: int = 60) -> bool:
    """Waits until the server is accepting connections."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            httpx.get(f"{BASE_URL}/", timeout=2)
            return True
        except Exception:
            time.sleep(1)
    return False


def test_root():
    print("\n" + "="*50)
    print("  TEST 1: Root Endpoint")
    print("="*50)

    r = httpx.get(f"{BASE_URL}/")
    assert r.status_code == 200
    data = r.json()
    assert "message" in data
    print(f"✅ GET / → {data['message']}")


def test_health():
    print("\n" + "="*50)
    print("  TEST 2: Health Check")
    print("="*50)

    r = httpx.get(f"{BASE_URL}/api/v1/health", timeout=30)  # ← add timeout
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    print(f"✅ GET /health → status: {data['status']}")
    print(f"   Chunks indexed: {data['chunks_indexed']}")
    print(f"   Model: {data['model']}")


def test_sources():
    print("\n" + "="*50)
    print("  TEST 3: Get Sources")
    print("="*50)

    r = httpx.get(f"{BASE_URL}/api/v1/sources", timeout=30)  # ← add timeout
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["total_files"] > 0
    print(f"✅ GET /sources → {data['total_files']} files indexed")
    for s in data["sources"]:
        print(f"   📄 {s}")


def test_query():
    print("\n" + "="*50)
    print("  TEST 4: Query Endpoint")
    print("="*50)

    # Test 1: Valid question
    print("\n💬 Testing valid question...")
    r = httpx.post(
        f"{BASE_URL}/api/v1/query",
        json={"question": "How is the password hashed?"},
        timeout=30
    )
    assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
    data = r.json()
    assert data["success"] is True
    assert len(data["answer"]) > 0
    assert len(data["sources"]) > 0

    print(f"✅ POST /query → success")
    print(f"   Answer preview: {data['answer'][:100]}...")
    print(f"   Sources: {[s['function'] for s in data['sources']]}")
    print(f"   Chunks used: {data['chunks_used']}")

    # Test 2: File-scoped query
    print("\n💬 Testing file-scoped question...")
    r2 = httpx.post(
        f"{BASE_URL}/api/v1/query",
        json={
            "question": "What functions are available?",
            "filename": "calculator.py"
        },
        timeout=30
    )
    assert r2.status_code == 200
    data2 = r2.json()
    assert data2["success"] is True
    print(f"✅ File-scoped query → success")
    print(f"   Answer preview: {data2['answer'][:100]}...")

    # Test 3: Validation — question too short
    print("\n💬 Testing validation (short question)...")
    r3 = httpx.post(
        f"{BASE_URL}/api/v1/query",
        json={"question": "hi"},
        timeout=10
    )
    assert r3.status_code == 422, f"Expected 422, got {r3.status_code}"
    print(f"✅ Validation working → 422 for too-short question")


def test_index():
    print("\n" + "="*50)
    print("  TEST 5: Index Endpoint")
    print("="*50)

    r = httpx.post(
        f"{BASE_URL}/api/v1/index",
        json={
            "repo_path": "./sample_repo",
            "clear_existing": True
        },
        timeout=120   # Indexing can take a while
    )
    assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
    data = r.json()
    assert data["success"] is True
    assert data["files_indexed"] >= 2
    assert data["chunks_created"] > 0

    print(f"✅ POST /index → success")
    print(f"   Files indexed: {data['files_indexed']}")
    print(f"   Chunks created: {data['chunks_created']}")


def run_all():
    print("\n🚀 Phase 4 — FastAPI Endpoint Tests\n")
    print("Starting test server...")

    # Start server in background thread
    thread = threading.Thread(target=start_server, daemon=True)
    thread.start()

    # Wait for it to be ready
    if not wait_for_server():
        print("❌ Server failed to start within 30 seconds")
        sys.exit(1)

    print("✅ Server is running\n")

    try:
        test_root()
        test_health()
        test_sources()
        test_query()
        test_index()

        print("\n" + "="*50)
        print("🎉 ALL PHASE 4 TESTS PASSED!")
        print("="*50)
        print("\nFastAPI backend is fully working.")
        print("Visit http://localhost:8000/docs to explore the API.")
        print("Ready for Phase 5: React Frontend!\n")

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
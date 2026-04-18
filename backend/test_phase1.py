"""
test_phase1.py — Verifies Phase 1 setup is correct.

Run with: python test_phase1.py
ALL checks must pass before moving to Phase 2.
"""

import sys
import os


def check(label: str, condition: bool, fix: str = ""):
    status = "✅ PASS" if condition else "❌ FAIL"
    print(f"{status} — {label}")
    if not condition and fix:
        print(f"       FIX: {fix}")
    return condition


def run_all_checks():
    print("\n" + "="*50)
    print("  CodeSensei — Phase 1 Verification")
    print("="*50 + "\n")

    results = []

    # 1. Python version
    version = sys.version_info
    results.append(check(
        f"Python version is 3.10+ (you have {version.major}.{version.minor})",
        version.major == 3 and version.minor >= 10,
        "Install Python 3.10+ from python.org"
    ))

    # 2. Required packages
    packages = [
        ("fastapi", "fastapi"),
        ("langchain", "langchain"),
        ("chromadb", "chromadb"),
        ("sentence_transformers", "sentence-transformers"),
        ("groq", "groq"),
        ("dotenv", "python-dotenv"),
        ("pydantic_settings", "pydantic-settings"),
    ]
    for import_name, pip_name in packages:
        try:
            __import__(import_name)
            results.append(check(f"Package '{pip_name}' installed", True))
        except ImportError:
            results.append(check(
                f"Package '{pip_name}' installed", False,
                f"Run: pip install {pip_name}"
            ))

    # 3. .env file exists
    env_exists = os.path.exists(".env")
    results.append(check(
        ".env file exists",
        env_exists,
        "Create backend/.env with your GROQ_API_KEY"
    ))

    # 4. GROQ_API_KEY is set and not placeholder
    if env_exists:
        from dotenv import load_dotenv
        load_dotenv()
        key = os.getenv("GROQ_API_KEY", "")
        results.append(check(
            "GROQ_API_KEY is set in .env",
            bool(key) and key != "gsk_your_actual_key_here",
            "Replace the placeholder with your real Groq API key"
        ))

    # 5. config.py loads without error
    try:
        sys.path.insert(0, ".")
        from app.config import settings
        results.append(check("config.py loads successfully", True))
        results.append(check(
            f"Groq model: {settings.groq_model_name}",
            bool(settings.groq_model_name)
        ))
    except Exception as e:
        results.append(check("config.py loads successfully", False, str(e)))

    # 6. Folder structure
    required_paths = [
        "app/__init__.py",
        "app/ingestion/__init__.py",
        "app/retrieval/__init__.py",
        "app/pipeline/__init__.py",
        "app/api/__init__.py",
        "sample_repo/calculator.py",
        "sample_repo/user_auth.py",
    ]
    for path in required_paths:
        results.append(check(
            f"Path exists: {path}",
            os.path.exists(path),
            f"Create the file/folder: {path}"
        ))

    # Summary
    passed = sum(results)
    total = len(results)
    print(f"\n{'='*50}")
    print(f"  Result: {passed}/{total} checks passed")
    print("="*50)

    if passed == total:
        print("\n🎉 Phase 1 Complete! You're ready for Phase 2.\n")
    else:
        print(f"\n⚠️  Fix the {total - passed} failing check(s) above first.\n")


if __name__ == "__main__":
    run_all_checks()
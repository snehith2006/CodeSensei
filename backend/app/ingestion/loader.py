"""
loader.py — Reads source code files from a repository.

WHY: Before we can index code, we need to:
1. Walk the repo directory recursively
2. Filter only supported code file types
3. Read file contents
4. Attach metadata (path, language, filename) to each file
   so ChromaDB can filter/cite sources later.
"""

import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass


# Supported file extensions and their language names
# WHY: We tag each file with its language so the LLM has context
SUPPORTED_EXTENSIONS = {
    ".py":   "python",
    ".js":   "javascript",
    ".ts":   "typescript",
    ".jsx":  "javascript",
    ".tsx":  "typescript",
    ".java": "java",
    ".cpp":  "cpp",
    ".c":    "c",
    ".go":   "go",
    ".rs":   "rust",
    ".md":   "markdown",
    ".txt":  "text",
}

# Folders to always skip
# WHY: These contain dependencies or generated code, not our actual codebase
SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".venv",
    "venv", "dist", "build", ".idea", ".vscode",
    "chroma_store", "eggs", ".eggs"
}


@dataclass
class CodeFile:
    """
    Represents a single source file loaded from the repo.

    WHY a dataclass: Clean, typed container. Much better than
    passing raw dicts around — prevents KeyError bugs.
    """
    file_path: str        # Full absolute path
    relative_path: str    # Path relative to repo root (used in citations)
    filename: str         # Just the filename e.g. "calculator.py"
    language: str         # e.g. "python", "javascript"
    content: str          # Full file content as string
    file_size: int        # In bytes (to skip huge generated files)


class RepoLoader:
    """
    Loads all supported source files from a given repository path.

    Usage:
        loader = RepoLoader("/path/to/repo")
        files = loader.load()
        for f in files:
            print(f.relative_path, f.language)
    """

    def __init__(self, repo_path: str, max_file_size_kb: int = 500):
        """
        Args:
            repo_path: Path to the repository root directory
            max_file_size_kb: Skip files larger than this (avoids huge
                              minified JS files etc.). Default 500KB.
        """
        self.repo_path = Path(repo_path).resolve()
        self.max_file_size_bytes = max_file_size_kb * 1024

        if not self.repo_path.exists():
            raise ValueError(f"Repo path does not exist: {self.repo_path}")
        if not self.repo_path.is_dir():
            raise ValueError(f"Repo path is not a directory: {self.repo_path}")

    def load(self) -> list[CodeFile]:
        """
        Walks the repo and returns a list of CodeFile objects.

        Returns:
            List of CodeFile objects for all supported files found.
        """
        files = []

        for root, dirs, filenames in os.walk(self.repo_path):
            # Modify dirs IN-PLACE to skip unwanted folders
            # WHY in-place: os.walk respects this and won't descend into them
            dirs[:] = [
                d for d in dirs
                if d not in SKIP_DIRS and not d.startswith(".")
            ]

            for filename in filenames:
                file_path = Path(root) / filename
                ext = file_path.suffix.lower()

                # Skip unsupported file types
                if ext not in SUPPORTED_EXTENSIONS:
                    continue

                # Skip files that are too large
                try:
                    file_size = file_path.stat().st_size
                    if file_size > self.max_file_size_bytes:
                        print(f"  ⚠️  Skipping large file: {filename} ({file_size // 1024}KB)")
                        continue
                    if file_size == 0:
                        continue  # Skip empty files
                except OSError:
                    continue

                # Read file content
                content = self._read_file(file_path)
                if content is None:
                    continue

                # Build relative path for clean citations
                relative_path = str(file_path.relative_to(self.repo_path))

                code_file = CodeFile(
                    file_path=str(file_path),
                    relative_path=relative_path,
                    filename=filename,
                    language=SUPPORTED_EXTENSIONS[ext],
                    content=content,
                    file_size=file_size,
                )
                files.append(code_file)

        print(f"✅ Loaded {len(files)} files from {self.repo_path}")
        return files

    def _read_file(self, file_path: Path) -> Optional[str]:
        """
        Reads a file and returns its content as a string.
        Handles encoding errors gracefully.
        """
        # Try UTF-8 first, fall back to latin-1
        # WHY: Some files have mixed encodings (especially legacy code)
        for encoding in ["utf-8", "latin-1"]:
            try:
                return file_path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue
            except OSError as e:
                print(f"  ⚠️  Could not read {file_path.name}: {e}")
                return None

        print(f"  ⚠️  Encoding error, skipping: {file_path.name}")
        return None

    def get_summary(self) -> dict:
        """Returns a summary of what's in the repo before full loading."""
        files = self.load()
        language_counts: dict[str, int] = {}
        for f in files:
            language_counts[f.language] = language_counts.get(f.language, 0) + 1

        return {
            "total_files": len(files),
            "languages": language_counts,
            "repo_path": str(self.repo_path),
        }
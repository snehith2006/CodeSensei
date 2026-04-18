"""
chunker.py — Splits code files into meaningful chunks.

WHY AST-based chunking matters:
  NAIVE splitting:  "Split every 500 chars"
    → Cuts a function in half at line 12
    → LLM gets incomplete, confusing context
    → Bad answers

  AST-based splitting: "Split at function/class boundaries"
    → Each chunk is a COMPLETE function or class
    → LLM gets full context for each unit
    → Much better answers

  This is what makes CodeSensei stand out in interviews.
"""

import ast
from dataclasses import dataclass, field
from app.ingestion.loader import CodeFile


@dataclass
class CodeChunk:
    """
    Represents a single meaningful chunk of code ready for embedding.

    Each chunk = one function, one class, or one logical block.
    """
    chunk_id: str          # Unique ID: "relative/path.py::function_name"
    content: str           # The actual code text
    language: str          # "python", "javascript", etc.
    source_file: str       # Relative path to source file
    chunk_type: str        # "function", "class", "module", "block"
    chunk_name: str        # Name of function/class, or "module_level"
    start_line: int        # Starting line number in original file
    end_line: int          # Ending line number in original file
    metadata: dict = field(default_factory=dict)  # Extra info


class CodeChunker:
    """
    Splits CodeFile objects into CodeChunk objects.

    Strategy:
    - Python files → AST parsing (extract functions & classes)
    - Other languages → Smart line-based splitting (respects structure)

    Usage:
        chunker = CodeChunker()
        chunks = chunker.chunk(code_file)
    """

    def __init__(self, max_chunk_lines: int = 60, overlap_lines: int = 5):
        """
        Args:
            max_chunk_lines: Max lines per chunk for non-Python files.
                             60 lines ≈ one logical unit of code.
            overlap_lines: Lines of overlap between chunks.
                           WHY: Prevents losing context at chunk boundaries.
        """
        self.max_chunk_lines = max_chunk_lines
        self.overlap_lines = overlap_lines

    def chunk(self, code_file: CodeFile) -> list[CodeChunk]:
        """
        Main entry point. Dispatches to language-specific chunker.
        """
        if code_file.language == "python":
            chunks = self._chunk_python(code_file)
        elif code_file.language in {"javascript", "java", "csharp","cpp","c"}:
            chunks = self._chunk_by_functions(code_file)
        else:
            chunks = self._chunk_by_lines(code_file)

        # Filter out empty or tiny chunks (< 3 lines)
        # WHY: Single-line chunks like `import os` add noise without value
        chunks = [c for c in chunks if len(c.content.strip().splitlines()) >= 1]

        print(f"  📦 {code_file.filename}: {len(chunks)} chunks")
        return chunks

    def chunk_many(self, code_files: list[CodeFile]) -> list[CodeChunk]:
        """Chunks a list of CodeFiles. Convenience method."""
        all_chunks = []
        for code_file in code_files:
            all_chunks.extend(self.chunk(code_file))
        print(f"\n✅ Total chunks created: {len(all_chunks)}")
        return all_chunks

    # ------------------------------------------------------------------
    # Python-specific: AST-based chunking
    # ------------------------------------------------------------------

    def _chunk_python(self, code_file: CodeFile) -> list[CodeChunk]:
        """
        Uses Python's built-in ast module to extract functions and classes.

        WHY ast over regex: AST understands code STRUCTURE.
        Regex would match 'def ' anywhere — even in strings/comments.
        AST only matches actual function definitions.
        """
        chunks = []
        lines = code_file.content.splitlines()

        try:
            tree = ast.parse(code_file.content)
        except SyntaxError as e:
            # If file has syntax errors, fall back to line-based splitting
            print(f"  ⚠️  AST parse failed for {code_file.filename}: {e}")
            return self._chunk_by_lines(code_file)

        # Track which lines are covered by functions/classes
        covered_lines = set()

        # Extract top-level functions and classes
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                # Only process TOP-LEVEL definitions
                # WHY: Methods inside classes are captured WITH the class
                if not self._is_nested(node, tree):
                    chunk = self._extract_python_node(node, lines, code_file)
                    if chunk:
                        chunks.append(chunk)
                        covered_lines.update(
                            range(node.lineno - 1, node.end_lineno)
                        )

        # Capture module-level code not inside any function/class
        # WHY: Things like imports, constants, module docstrings matter too
        module_lines = [
            line for i, line in enumerate(lines)
            if i not in covered_lines
        ]
        module_content = "\n".join(module_lines).strip()

        if module_content and len(module_content.splitlines()) >= 3:
            chunk_id = f"{code_file.relative_path}::module_level"
            chunks.insert(0, CodeChunk(
                chunk_id=chunk_id,
                content=module_content,
                language=code_file.language,
                source_file=code_file.relative_path,
                chunk_type="module",
                chunk_name="module_level",
                start_line=1,
                end_line=len(lines),
                metadata={
                    "filename": code_file.filename,
                    "language": code_file.language,
                }
            ))

        return chunks

    def _extract_python_node(
        self,
        node: ast.AST,
        lines: list[str],
        code_file: CodeFile
    ) -> CodeChunk | None:
        """Extracts source code for a single AST node."""
        try:
            # ast gives us line numbers (1-indexed)
            start = node.lineno - 1      # Convert to 0-indexed
            end = node.end_lineno        # end_lineno is already correct

            node_lines = lines[start:end]
            content = "\n".join(node_lines)

            if not content.strip():
                return None

            # Determine chunk type
            if isinstance(node, ast.ClassDef):
                chunk_type = "class"
            elif isinstance(node, ast.AsyncFunctionDef):
                chunk_type = "async_function"
            else:
                chunk_type = "function"

            chunk_id = f"{code_file.relative_path}::{node.name}"

            return CodeChunk(
                chunk_id=chunk_id,
                content=(
        f"File: {code_file.filename}\n"
        f"Function: {node.name}\n"
        f"Language: python\n"
        f"Code:\n{content}"
    ),
                language=code_file.language,
                source_file=code_file.relative_path,
                chunk_type=chunk_type,
                chunk_name=node.name,
                start_line=node.lineno,
                end_line=node.end_lineno,
                metadata={
                    "filename": code_file.filename,
                    "language": code_file.language,
                    "chunk_name": node.name,
                    "chunk_type": chunk_type,
                }
            )
        except Exception as e:
            print(f"  ⚠️  Could not extract node {getattr(node, 'name', '?')}: {e}")
            return None

    def _is_nested(self, node: ast.AST, tree: ast.AST) -> bool:
        """
        Returns True if a node is nested inside another function/class.
        WHY: We don't want to extract methods separately from their class —
        the class chunk already contains them.
        """
        for parent in ast.walk(tree):
            if parent is node:
                continue
            if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for child in ast.walk(parent):
                    if child is node and child is not parent:
                        return True
        return False

    # ------------------------------------------------------------------
    # Fallback: Line-based chunking for non-Python files
    # ------------------------------------------------------------------

    def _chunk_by_lines(self, code_file: CodeFile) -> list[CodeChunk]:
        """
        Splits non-Python files into overlapping line-based chunks.

        WHY overlap: If a function spans lines 55-70 and our chunk
        boundary is at line 60, overlap ensures both chunks contain
        enough context to answer questions about that function.
        """
        lines = code_file.content.splitlines()
        chunks = []
        chunk_index = 0
        start = 0

        while start < len(lines):
            end = min(start + self.max_chunk_lines, len(lines))
            chunk_lines = lines[start:end]
            content = "\n".join(chunk_lines)

            chunk_id = f"{code_file.relative_path}::block_{chunk_index}"

            chunks.append(CodeChunk(
                chunk_id=chunk_id,
                content=(
        f"File: {code_file.filename}\n"
        f"Language: {code_file.language}\n"
        f"Code:\n{content}"
    ),
                language=code_file.language,
                source_file=code_file.relative_path,
                chunk_type="block",
                chunk_name=f"block_{chunk_index}",
                start_line=start + 1,
                end_line=end,
                metadata={
                    "filename": code_file.filename,
                    "language": code_file.language,
                    "chunk_index": chunk_index,
                }
            ))

            # Move forward, but overlap with previous chunk
            start += self.max_chunk_lines - self.overlap_lines
            chunk_index += 1

        return chunks
    
    def _chunk_by_functions(self, code_file: CodeFile) -> list[CodeChunk]:
        """
        Splits C++/C/Java files by detecting function boundaries using
        simple brace counting. Not as precise as AST but much better
        than random line splitting.

        WHY: These languages use { } blocks. We detect function-like
        blocks by looking for patterns like 'type name(...) {' and
        collecting everything until the matching closing brace.
        """
        import re
        lines = code_file.content.splitlines()
        chunks = []
        chunk_index = 0

        # Pattern to detect function/method definitions
        # Matches: return_type function_name(...) {
        func_pattern = re.compile(
            r'^\s*[\w\*\&\<\>:]+\s+\w+\s*\([^;]*\)\s*(const\s*)?\s*\{'
        )

        i = 0
        while i < len(lines):
            line = lines[i]

            # Check if this looks like a function start
            if func_pattern.match(line) or (
                '{' in line and
                any(kw in line for kw in ['void ', 'int ', 'bool ', 'string ',
                                        'auto ', 'char ', 'float ', 'double ',
                                        'vector', 'return'])
            ):
                # Collect lines until braces balance
                brace_count = line.count('{') - line.count('}')
                start_line = i
                block_lines = [line]
                i += 1

                while i < len(lines) and brace_count > 0:
                    block_lines.append(lines[i])
                    brace_count += lines[i].count('{') - lines[i].count('}')
                    i += 1

                content = '\n'.join(block_lines)

                # Extract function name before building enriched content
                name_match = re.search(r'\b(\w+)\s*\(', line)
                func_name = name_match.group(1) if name_match else f"block_{chunk_index}"

                # Skip common keywords mistaken as function names
                keywords = {'if', 'while', 'for', 'switch', 'catch', 'return'}
                if func_name in keywords:
                    func_name = f"block_{chunk_index}"

                enriched_content = (
                                    f"File: {code_file.filename}\n"
                                    f"Function: {func_name}\n"
                                    f"Language: {code_file.language}\n"
                                    f"Code:\n{content}"
                                    )

                chunk_id = f"{code_file.relative_path}::{func_name}_{chunk_index}"


                chunks.append(CodeChunk(
                        chunk_id=chunk_id,
                        content=enriched_content,   # ← use enriched_content
                        language=code_file.language,
                        source_file=code_file.relative_path,
                        chunk_type="function",
                        chunk_name=func_name,
                        start_line=start_line + 1,
                        end_line=i,
                        metadata={
                            "filename": code_file.filename,
                            "language": code_file.language,
                            "chunk_name": func_name,
                            "chunk_type": "function",
                        }
                    ))
                chunk_index += 1
            else:
                i += 1

        # If no functions detected, fall back to line-based
        if not chunks:
            print(f"  ⚠️  No functions found in {code_file.filename}, using line-based chunking")
            return self._chunk_by_lines(code_file)

        return chunks
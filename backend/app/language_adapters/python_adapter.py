import ast
from pathlib import Path

from app.language_adapters.base import LanguageAdapter


class PythonAdapter(LanguageAdapter):
    language = "Python"

    def detect_project(self, root: Path) -> dict:
        return {
            "supported": any(root.rglob("*.py")),
            "language": self.language,
            "framework": "pytest",
            "dependency_installation": "not_automatic",
        }

    def extract_symbols(self, source: str) -> list[dict]:
        tree = ast.parse(source)
        return [
            {"name": node.name, "kind": type(node).__name__, "line": node.lineno}
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        ]

    def parse_files(self, root: Path) -> dict:
        files, budget, limited = {}, 200000, False
        for path in sorted(root.rglob("*.py")):
            if path.is_symlink() or path.stat().st_size > 100000 or len(files) >= 50:
                limited = True
                continue
            text = path.read_bytes().decode("utf-8", errors="replace")
            if len(text) > budget:
                limited = True
                continue
            budget -= len(text)
            try:
                symbols = self.extract_symbols(text)
                syntax_error = None
            except (SyntaxError, RecursionError, ValueError) as error:
                symbols, syntax_error = [], type(error).__name__
            files[path.relative_to(root).as_posix()] = {
                "source": text,
                "symbols": symbols,
                "syntax_error": syntax_error,
            }
        return {"files": files, "context_limited": limited}

    def extract_dependencies(self, root: Path) -> dict:
        return {
            name: (root / name).read_text(encoding="utf-8", errors="replace")[:20000]
            for name in ("requirements.txt", "pyproject.toml", "pytest.ini", "setup.cfg")
            if (root / name).is_file() and not (root / name).is_symlink()
        }

    def run_linter(self):
        return "lint"

    def run_tests(self):
        return "existing_tests"

    def compile_project(self):
        return "compile"

    def validate_patch(self, paths):
        return all(path.endswith(".py") for path in paths)

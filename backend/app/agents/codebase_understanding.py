from app.language_adapters.python_adapter import PythonAdapter


class CodebaseAgent:
    def run(self, root):
        adapter = PythonAdapter()
        return {
            **adapter.detect_project(root),
            **adapter.parse_files(root),
            "dependencies": adapter.extract_dependencies(root),
        }

from app.language_adapters.python_adapter import PythonAdapter


class JavaAdapter(PythonAdapter):
    language = "Java"

    def detect_project(self, root):
        return {
            "language": self.language,
            "supported": False,
            "build_system": "maven"
            if (root / "pom.xml").exists()
            else "gradle"
            if any(root.glob("build.gradle*"))
            else "unknown",
            "reason": "Java execution and parsing are pending Phase 7",
        }

    def parse_files(self, root):
        return {"supported": False, "files": {}}

    def extract_symbols(self, source):
        raise NotImplementedError("Java parser not installed")

    def extract_dependencies(self, root):
        return self.detect_project(root)

    def run_linter(self):
        raise NotImplementedError("Java sandbox tooling unavailable")

    def run_tests(self):
        raise NotImplementedError("Java sandbox tooling unavailable")

    def compile_project(self):
        raise NotImplementedError("Java sandbox tooling unavailable")

    def validate_patch(self, paths):
        return False

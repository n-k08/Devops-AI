import json

from app.language_adapters.java_adapter import JavaAdapter


class JavaScriptAdapter(JavaAdapter):
    language = "JavaScript/TypeScript"

    def detect_project(self, root):
        manifest = root / "package.json"
        try:
            data = json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}
        except (ValueError, OSError):
            data = {}
        return {
            "language": self.language,
            "supported": False,
            "scripts": data.get("scripts", {}),
            "reason": "JavaScript/TypeScript execution and parsing are pending Phase 7",
        }

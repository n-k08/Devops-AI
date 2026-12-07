import Editor, { DiffEditor, loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor/editor/editor.api.js";
import EditorWorker from "monaco-editor/editor/editor.worker.js?worker";
import "monaco-editor/languages/definitions/python/register.js";
import "monaco-editor/languages/definitions/java/register.js";
import "monaco-editor/languages/definitions/javascript/register.js";
import "monaco-editor/languages/definitions/typescript/register.js";

globalThis.MonacoEnvironment = { getWorker: () => new EditorWorker() };
loader.config({ monaco });
export function DiffView({ before, after }: { before: string; after: string }) {
  return (
    <DiffEditor
      height="450px"
      original={before}
      modified={after}
      language="python"
      theme="vs-dark"
      options={{
        readOnly: true,
        minimap: { enabled: false },
        fontSize: 14,
        automaticLayout: true,
        renderSideBySide: true,
        scrollBeyondLastLine: false,
      }}
    />
  );
}
export default function SourceEditor({
  path,
  content,
  language,
}: {
  path: string;
  content: string;
  language: string | null;
}) {
  return (
    <Editor
      height="100%"
      path={path}
      value={content}
      language={language?.toLowerCase() || "plaintext"}
      theme="vs-dark"
      options={{
        readOnly: true,
        minimap: { enabled: false },
        fontSize: 14,
        padding: { top: 18 },
        scrollBeyondLastLine: false,
        automaticLayout: true,
        wordWrap: "on",
      }}
    />
  );
}

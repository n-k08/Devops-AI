import { lazy, Suspense, useRef, useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  FileCode2,
  FolderGit2,
  Pencil,
  Search,
  Trash2,
  Upload,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { projectsApi } from "../api/projects.api";
import { repositoriesApi } from "../api/repositories.api";
import { errorMessage } from "../api/client";
import { ErrorBox, Loading } from "../components/Feedback";
import { FileTree } from "../components/FileTree";
const SourceEditor = lazy(() => import("../components/SourceEditor"));

export function ProjectDetail() {
  const { projectId = "" } = useParams();
  const cache = useQueryClient();
  const navigate = useNavigate();
  const fileInput = useRef<HTMLInputElement>(null);
  const [progress, setProgress] = useState(0);
  const [selected, setSelected] = useState("");
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState(false);
  const [githubToken, setGithubToken] = useState("");
  const project = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => projectsApi.get(projectId),
  });
  const repoId = project.data?.repository?.id;
  const stack = useQuery({
    queryKey: ["stack", projectId, repoId],
    queryFn: () => repositoriesApi.stack(projectId),
    enabled: !!repoId,
  });
  const structure = useQuery({
    queryKey: ["structure", projectId, repoId],
    queryFn: () => repositoriesApi.structure(projectId, repoId),
    enabled: !!repoId,
  });
  const source = useQuery({
    queryKey: ["source", projectId, repoId, selected],
    queryFn: () => repositoriesApi.file(projectId, selected, repoId!),
    enabled: !!selected && !!repoId,
  });
  function invalidate() {
    cache.invalidateQueries({ queryKey: ["project", projectId] });
    cache.invalidateQueries({ queryKey: ["projects"] });
  }
  const upload = useMutation({
    mutationFn: (file: File) =>
      repositoriesApi.upload(projectId, file, setProgress),
    onSuccess: () => {
      setSelected("");
      invalidate();
    },
  });
  const rename = useMutation({
    mutationFn: (data: { name: string; description: string }) =>
      projectsApi.rename(projectId, data),
    onSuccess: () => {
      setEditing(false);
      invalidate();
    },
  });
  const github = useMutation({
    mutationFn: (data: { url: string; ref: string; token?: string }) =>
      repositoriesApi.github(projectId, data),
    onSettled: () => setGithubToken(""),
    onSuccess: () => {
      setSelected("");
      invalidate();
    },
  });
  const remove = useMutation({
    mutationFn: () => projectsApi.delete(projectId),
    onSuccess: () => {
      cache.invalidateQueries({ queryKey: ["projects"] });
      navigate("/app/projects");
    },
  });
  function submitRename(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    rename.mutate({
      name: String(data.get("name")),
      description: String(data.get("description")),
    });
  }
  if (project.isPending) return <Loading>Loading project…</Loading>;
  if (project.isError)
    return <ErrorBox message={errorMessage(project.error)} />;
  const data = project.data;
  return (
    <>
      <Link className="back-link" to="/app/projects">
        Projects / {data.name}
      </Link>
      <div className="page-title">
        <div>
          <h1>{data.name}</h1>
          <p>
            {data.description ||
              "Add a description to give this project context."}
          </p>
        </div>
        <div className="action-row">
          <button
            className="button secondary small"
            onClick={() => setEditing(!editing)}
          >
            <Pencil size={15} />
            Edit
          </button>
          <button
            className="icon-button danger"
            aria-label="Delete project"
            disabled={remove.isPending}
            onClick={() => {
              if (
                window.confirm(
                  `Delete “${data.name}” and its uploaded repository copies? This cannot be undone.`,
                )
              )
                remove.mutate();
            }}
          >
            <Trash2 size={18} />
          </button>
        </div>
      </div>
      {remove.isError && <ErrorBox message={errorMessage(remove.error)} />}
      {editing && (
        <section className="panel project-form">
          <h2>Edit project</h2>
          {rename.isError && <ErrorBox message={errorMessage(rename.error)} />}
          <form onSubmit={submitRename}>
            <label>
              Project name
              <input
                name="name"
                required
                maxLength={120}
                defaultValue={data.name}
              />
            </label>
            <label>
              Description
              <textarea
                name="description"
                maxLength={2000}
                rows={2}
                defaultValue={data.description}
              />
            </label>
            <button className="button primary" disabled={rename.isPending}>
              {rename.isPending ? "Saving…" : "Save changes"}
            </button>
          </form>
        </section>
      )}
      <section className="panel repository-upload">
        <div>
          <span className="project-icon">
            <FolderGit2 size={24} />
          </span>
          <div>
            <h2>{repoId ? "Repository snapshot" : "Connect your codebase"}</h2>
            <p>
              {data.repository
                ? `${data.repository.file_count} files · ${data.repository.languages.join(", ") || "Language not detected"} · ${(data.repository.total_bytes / 1024).toFixed(1)} KiB`
                : "Import from GitHub or upload a ZIP. Files stay in a managed project copy."}
            </p>
            {repoId && (
              <small>Revision {data.repository!.revision.slice(0, 12)}</small>
            )}
            {stack.data?.stack && <p>Detected stack: {stack.data.stack}</p>}
          </div>
        </div>
        <input
          ref={fileInput}
          type="file"
          accept=".zip,application/zip"
          aria-label="ZIP repository"
          hidden
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) {
              setProgress(0);
              upload.mutate(file);
            }
            event.target.value = "";
          }}
        />
        <button
          className="button primary"
          disabled={upload.isPending}
          onClick={() => fileInput.current?.click()}
        >
          <Upload size={17} />
          {upload.isPending
            ? `Uploading ${progress}%`
            : repoId
              ? "Upload new snapshot"
              : "Upload ZIP"}
        </button>
      </section>
      <section className="panel project-form">
        <h2>Import from GitHub</h2>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            const fields = new FormData(event.currentTarget);
            github.mutate({
              url: String(fields.get("url")).trim(),
              ref: String(fields.get("ref")).trim(),
              token: githubToken || undefined,
            });
          }}
        >
          <label>
            Repository URL
            <input
              name="url"
              type="url"
              placeholder="https://github.com/owner/repository"
              required
              maxLength={300}
            />
          </label>
          <label>
            Branch, tag or commit (optional)
            <input name="ref" placeholder="Default branch" maxLength={200} />
          </label>
          <label>
            GitHub token (private repositories)
            <input
              type="password"
              autoComplete="off"
              value={githubToken}
              onChange={(event) => setGithubToken(event.target.value)}
              maxLength={500}
            />
          </label>
          <p>
            Public repositories need no token. For private repositories, use a
            fine-grained token with Contents: read access to the selected
            repository. The token is used only for this import and is not saved.
          </p>
          <button className="button primary" disabled={github.isPending}>
            {github.isPending ? "Importing…" : "Import repository"}
          </button>
        </form>
        {github.isError && <ErrorBox message={errorMessage(github.error)} />}
        {github.isSuccess && (
          <p className="success-text" role="status">
            GitHub repository imported successfully.
          </p>
        )}
      </section>
      <p className="repository-limits">
        ZIP up to 20 MiB · 3,000 entries · 100 MiB extracted · GitHub imports
        use the same safety limits. MERN source browsing is supported; automated
        repairs currently require Python.
      </p>
      {upload.isError && <ErrorBox message={errorMessage(upload.error)} />}
      {upload.isSuccess && (
        <p className="success-text" role="status">
          Repository uploaded and scanned successfully.
        </p>
      )}
      {!repoId ? (
        <section className="panel empty-state">
          <FileCode2 size={38} strokeWidth={1.2} />
          <h2>A place to understand your code.</h2>
          <p>
            Upload a Python, Java, or JavaScript/TypeScript repository to browse
            its source.
          </p>
        </section>
      ) : (
        <section className="explorer">
          <aside className="explorer-sidebar">
            <div className="explorer-heading">
              <strong>FILES</strong>
              <span>{data.repository!.file_count}</span>
            </div>
            <div className="file-search">
              <Search size={15} />
              <input
                aria-label="Search files"
                placeholder="Find a file…"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>
            {structure.isPending ? (
              <Loading />
            ) : structure.isError ? (
              <ErrorBox message={errorMessage(structure.error)} />
            ) : (
              <FileTree
                key={search}
                entries={structure.data.entries.filter((file) =>
                  file.path.toLowerCase().includes(search.toLowerCase()),
                )}
                selected={selected}
                onSelect={setSelected}
              />
            )}
          </aside>
          <div className="editor-pane">
            <div className="editor-path">
              <FileCode2 size={15} />
              <span>{selected || "Select a source file"}</span>
              <span className="tag">READ ONLY</span>
            </div>
            <div className="editor-content">
              {!selected ? (
                <div className="editor-empty">
                  <FileCode2 size={35} />
                  <p>Select a file to inspect its source.</p>
                </div>
              ) : source.isPending ? (
                <Loading>Loading source…</Loading>
              ) : source.isError ? (
                <ErrorBox message={errorMessage(source.error)} />
              ) : (
                <Suspense fallback={<Loading>Loading editor…</Loading>}>
                  <SourceEditor
                    path={`${repoId}/${selected}`}
                    content={source.data.content}
                    language={source.data.language}
                  />
                </Suspense>
              )}
            </div>
          </div>
        </section>
      )}
    </>
  );
}

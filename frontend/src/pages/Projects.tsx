import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderGit2, Plus, X } from "lucide-react";
import { Link } from "react-router-dom";
import { projectsApi } from "../api/projects.api";
import { errorMessage } from "../api/client";
import { ErrorBox, Loading } from "../components/Feedback";

export function Projects() {
  const [page, setPage] = useState(1);
  const [creating, setCreating] = useState(false);
  const cache = useQueryClient();
  const query = useQuery({
    queryKey: ["projects", page],
    queryFn: () => projectsApi.list(page),
  });
  const create = useMutation({
    mutationFn: projectsApi.create,
    onSuccess: () => {
      cache.invalidateQueries({ queryKey: ["projects"] });
      setCreating(false);
    },
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    create.mutate({
      name: String(data.get("name")),
      description: String(data.get("description")),
    });
  }
  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">REPOSITORY WORKSPACE</span>
          <h1>Projects</h1>
          <p>Organize your codebases and explore their source.</p>
        </div>
        <button
          className="button primary"
          onClick={() => {
            create.reset();
            setCreating(!creating);
          }}
        >
          {creating ? <X size={17} /> : <Plus size={17} />}
          {creating ? "Cancel" : "New project"}
        </button>
      </div>
      {creating && (
        <section className="panel project-form">
          <h2>Create a project</h2>
          {create.isError && <ErrorBox message={errorMessage(create.error)} />}
          <form onSubmit={submit}>
            <label>
              Project name
              <input
                name="name"
                required
                maxLength={120}
                autoFocus
                placeholder="e.g. Payment service"
              />
            </label>
            <label>
              Description
              <textarea
                name="description"
                maxLength={2000}
                rows={3}
                placeholder="What does this project do?"
              />
            </label>
            <button className="button primary" disabled={create.isPending}>
              {create.isPending ? "Creating…" : "Create project"}
            </button>
          </form>
        </section>
      )}
      {query.isPending ? (
        <Loading>Loading your projects…</Loading>
      ) : query.isError ? (
        <ErrorBox message={errorMessage(query.error)} />
      ) : query.data.items.length === 0 ? (
        <section className="empty-state panel">
          <FolderGit2 size={40} strokeWidth={1.2} />
          <h2>Your next project starts here.</h2>
          <p>
            Create a project, then upload a ZIP repository to explore its code.
          </p>
          <button className="button primary" onClick={() => setCreating(true)}>
            Create your first project
          </button>
        </section>
      ) : (
        <>
          <div className="project-grid">
            {query.data.items.map((project) => (
              <Link
                key={project.id}
                to={`/app/projects/${project.id}`}
                className="panel project-card"
              >
                <div className="project-card-top">
                  <span className="project-icon">
                    <FolderGit2 size={23} />
                  </span>
                  <span className="badge">
                    {project.repository
                      ? "Repository ready"
                      : "Awaiting upload"}
                  </span>
                </div>
                <h2>{project.name}</h2>
                <p>{project.description || "No description added."}</p>
                <div className="language-chips">
                  {project.repository?.languages.map((language) => (
                    <span key={language} className="tag">
                      {language}
                    </span>
                  ))}
                </div>
                <div className="project-meta">
                  <span>
                    {project.repository
                      ? `${project.repository.file_count} files`
                      : "No repository"}
                  </span>
                  <span>
                    {new Date(project.created_at).toLocaleDateString()}
                  </span>
                </div>
              </Link>
            ))}
          </div>
          <div className="pagination">
            <span>{query.data.total} projects</span>
            <button
              className="button secondary small"
              disabled={page === 1}
              onClick={() => setPage(page - 1)}
            >
              Previous
            </button>
            <span>Page {page}</span>
            <button
              className="button secondary small"
              disabled={page * query.data.page_size >= query.data.total}
              onClick={() => setPage(page + 1)}
            >
              Next
            </button>
          </div>
        </>
      )}
    </>
  );
}

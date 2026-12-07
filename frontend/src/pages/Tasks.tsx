import { useState, type FormEvent } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Plus, Workflow } from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { tasksApi } from "../api/tasks.api";
import { projectsApi } from "../api/projects.api";
import { errorMessage } from "../api/client";
import { ErrorBox, Loading } from "../components/Feedback";

export function Tasks() {
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ["tasks", page],
    queryFn: () => tasksApi.list(page),
  });
  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">ENGINEERING PIPELINE</span>
          <h1>Engineering tasks</h1>
          <p>
            Follow each investigation, repair attempt, and verification
            decision.
          </p>
        </div>
        <Link className="button primary" to="/app/tasks/new">
          <Plus size={17} />
          New task
        </Link>
      </div>
      {query.isPending ? (
        <Loading />
      ) : query.isError ? (
        <ErrorBox message={errorMessage(query.error)} />
      ) : !query.data.items.length ? (
        <section className="panel empty-state">
          <Workflow size={40} />
          <h2>Start with a clear requirement.</h2>
          <p>
            Upload a Python repository and configure Gemini to begin an
            engineering task.
          </p>
          <Link className="button primary" to="/app/tasks/new">
            Create an engineering task
          </Link>
        </section>
      ) : (
        <>
          <div className="task-list">
            {query.data.items.map((task) => (
              <Link
                className="panel task-card"
                key={task.id}
                to={`/app/tasks/${task.id}`}
              >
                <div>
                  <span className="eyebrow">
                    {task.type.replaceAll("_", " ")}
                  </span>
                  <h2>{task.description}</h2>
                  <small>
                    {new Date(task.created_at).toLocaleString()} · Attempt{" "}
                    {task.current_attempt}/{task.max_attempts}
                  </small>
                </div>
                <span
                  className={`badge ${["completed", "awaiting_approval"].includes(task.status) ? "success" : ""}`}
                >
                  {task.status.replaceAll("_", " ")}
                </span>
              </Link>
            ))}
          </div>
          <div className="pagination">
            <span>{query.data.total} tasks</span>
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
export function NewTask() {
  const [params] = useSearchParams();
  const [projectId, setProjectId] = useState(params.get("project") || "");
  const projects = useQuery({
    queryKey: ["projects", "selector"],
    queryFn: () => projectsApi.list(1, 100),
  });
  const project = projects.data?.items.find((item) => item.id === projectId);
  const navigate = useNavigate();
  const create = useMutation({
    mutationFn: tasksApi.create,
    onSuccess: (task) => navigate(`/app/tasks/${task.id}`),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!project?.repository) return;
    const data = new FormData(event.currentTarget);
    create.mutate({
      project_id: projectId,
      repository_id: project.repository.id,
      type: String(data.get("type")),
      description: String(data.get("description")),
      max_attempts: Number(data.get("attempts")),
      autonomy: String(data.get("autonomy")),
    });
  }
  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">A NEW INVESTIGATION</span>
          <h1>Create engineering task</h1>
          <p>
            Describe the expected behavior and give the agents a focused goal.
          </p>
        </div>
      </div>
      <section className="panel project-form settings-form">
        {projects.isPending ? (
          <Loading />
        ) : projects.isError ? (
          <ErrorBox message={errorMessage(projects.error)} />
        ) : (
          <form onSubmit={submit}>
            {create.isError && (
              <ErrorBox message={errorMessage(create.error)} />
            )}
            <label>
              Project
              <select
                required
                value={projectId}
                onChange={(event) => setProjectId(event.target.value)}
              >
                <option value="">Select a project</option>
                {projects.data.items.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </label>
            {project && !project.repository && (
              <p>
                Upload a repository from the{" "}
                <Link className="accent" to={`/app/projects/${project.id}`}>
                  project explorer
                </Link>{" "}
                first.
              </p>
            )}
            <label>
              Task type
              <select name="type">
                <option value="bug_fix">Bug fixing</option>
                <option value="review">Code review (analysis only)</option>
                <option value="explanation">Code explanation</option>
                <option disabled>Feature implementation — planned</option>
                <option disabled>Test generation — planned</option>
                <option disabled>Refactoring — planned</option>
              </select>
            </label>
            <label>
              Requirement
              <textarea
                name="description"
                minLength={10}
                maxLength={8000}
                rows={6}
                required
                placeholder="Describe the issue, expected behavior, and how to reproduce it."
              />
            </label>
            <label>
              Autonomy
              <select name="autonomy">
                <option value="repair_with_approval">
                  Repair in isolation, then wait for approval
                </option>
                <option value="analysis_only">Analysis only</option>
                <option value="isolated_autonomous">
                  Autonomous repair in isolated workspace
                </option>
              </select>
            </label>
            <label>
              Maximum repair attempts
              <select name="attempts" defaultValue="3">
                <option>1</option>
                <option>2</option>
                <option>3</option>
              </select>
            </label>
            <p className="key-note">
              Python is supported first. Original uploads stay unchanged;
              approved repairs create a new managed snapshot.
            </p>
            <div className="action-row">
              <button
                className="button primary"
                disabled={create.isPending || !project?.repository}
              >
                {create.isPending ? "Queuing…" : "Start engineering task"}
              </button>
              <Link className="button secondary" to="/app/settings">
                Provider settings
              </Link>
            </div>
          </form>
        )}
      </section>
    </>
  );
}

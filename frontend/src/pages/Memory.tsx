import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Database, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { projectsApi } from "../api/projects.api";
import { memoryApi } from "../api/memory.api";
import { errorMessage } from "../api/client";
import { ErrorBox, Loading } from "../components/Feedback";
export function Memory() {
  const [selected, setSelected] = useState("");
  const [search, setSearch] = useState("");
  const projects = useQuery({
    queryKey: ["projects", "selector"],
    queryFn: () => projectsApi.list(1, 100),
  });
  const project = selected || projects.data?.items[0]?.id || "";
  const query = useQuery({
    queryKey: ["memory", project, search],
    queryFn: () => memoryApi.list(project, search),
    enabled: !!project,
  });
  const cache = useQueryClient();
  const remove = useMutation({
    mutationFn: (id: string) => memoryApi.delete(project, id),
    onSuccess: () => cache.invalidateQueries({ queryKey: ["memory", project] }),
  });
  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">PERSISTENT PROJECT CONTEXT</span>
          <h1>Memory centre</h1>
          <p>
            Inspect past outcomes and root causes. Retrieval provides context;
            it does not train the model.
          </p>
        </div>
        <Database size={26} />
      </div>
      <section className="panel settings-form">
        {projects.isPending ? (
          <Loading />
        ) : projects.isError ? (
          <ErrorBox message={errorMessage(projects.error)} />
        ) : !projects.data.items.length ? (
          <p>Create a project to begin collecting engineering history.</p>
        ) : (
          <>
            <label>
              Project
              <select
                value={project}
                onChange={(event) => setSelected(event.target.value)}
              >
                {projects.data.items.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </label>
            <form
              className="memory-search"
              onSubmit={(event) => {
                event.preventDefault();
                setSearch(String(new FormData(event.currentTarget).get("q")));
              }}
            >
              <input
                name="q"
                maxLength={200}
                placeholder="Search past descriptions and root causes…"
                aria-label="Search memories"
              />
              <button className="button secondary">Search</button>
            </form>
            {remove.isError && (
              <ErrorBox message={errorMessage(remove.error)} />
            )}
            {query.isPending ? (
              <Loading />
            ) : query.isError ? (
              <ErrorBox message={errorMessage(query.error)} />
            ) : !query.data.items.length ? (
              <div className="empty-state">
                <Database size={32} />
                <h2>No matching project memories.</h2>
                <p>Completed workflows store a traceable summary here.</p>
              </div>
            ) : (
              query.data.items.map((record) => (
                <article className="memory-record" key={record.id}>
                  <div className="panel-heading">
                    <Link to={`/app/tasks/${record.task_id}`}>
                      <h2>{record.content.description}</h2>
                    </Link>
                    <button
                      className="icon-button danger"
                      aria-label="Delete memory"
                      disabled={remove.isPending}
                      onClick={() => {
                        if (
                          window.confirm("Delete this stored project memory?")
                        )
                          remove.mutate(record.id);
                      }}
                    >
                      <Trash2 size={17} />
                    </button>
                  </div>
                  <span className="badge">
                    {record.content.outcome.replaceAll("_", " ")}
                  </span>
                  <p>
                    {record.content.root_cause?.explanation ||
                      "No root cause recorded."}
                  </p>
                  <small>
                    {new Date(record.created_at).toLocaleString()} ·{" "}
                    {record.content.attempts} repair attempts
                  </small>
                </article>
              ))
            )}
          </>
        )}
      </section>
    </>
  );
}

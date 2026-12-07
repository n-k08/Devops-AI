import { useQuery } from "@tanstack/react-query";
import { Bug, CheckCheck, FolderGit2, Plus, Workflow } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { Link } from "react-router-dom";
import { dashboardApi } from "../api/dashboard.api";
import { healthApi } from "../api/health.api";
import { authApi } from "../api/auth.api";
import { errorMessage } from "../api/client";
import { ErrorBox, Loading } from "../components/Feedback";

export function Overview() {
  const query = useQuery({
    queryKey: ["dashboard"],
    queryFn: dashboardApi.get,
    refetchInterval: 15000,
  });
  const health = useQuery({
    queryKey: ["health"],
    queryFn: healthApi.ready,
    refetchInterval: 30000,
  });
  const user = useQuery({ queryKey: ["me"], queryFn: authApi.me });
  const colors = ["#b4ed86", "#8ebdb5", "#af9dde", "#d8b476", "#d78882"];
  const data = query.data;
  const statuses = Object.entries(data?.status_distribution || {}).map(
    ([name, value]) => ({ name: name.replaceAll("_", " "), value }),
  );
  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">YOUR ENGINEERING WORKSPACE</span>
          <h1>Workspace overview</h1>
          <p>
            Your projects, engineering activity, and verification evidence in
            one place.
          </p>
        </div>
        <Link className="button primary" to="/app/tasks/new">
          <Plus size={17} />
          New task
        </Link>
      </div>
      {query.isPending ? (
        <Loading>Loading workspace metrics…</Loading>
      ) : query.isError ? (
        <ErrorBox message={errorMessage(query.error)} />
      ) : (
        data && (
          <>
            <div className="metric-grid">
              {[
                {
                  icon: FolderGit2,
                  label: "Projects",
                  value: data.total_projects,
                },
                {
                  icon: Workflow,
                  label: "Engineering tasks",
                  value: data.total_tasks,
                },
                {
                  icon: Bug,
                  label: "Issues identified",
                  value: data.bugs_detected,
                },
                {
                  icon: CheckCheck,
                  label: "Verified patches",
                  value: data.verified_patches,
                },
              ].map(({ icon: Icon, label, value }) => (
                <article className="panel metric-card" key={label}>
                  <div>
                    <span>{label}</span>
                    <Icon size={19} />
                  </div>
                  <strong>{value}</strong>
                </article>
              ))}
            </div>
            <div className="two-columns">
              <section className="panel">
                <div className="panel-heading">
                  <h2>Task status distribution</h2>
                  <span className="muted">{data.total_tasks} tasks</span>
                </div>
                {statuses.length ? (
                  <div className="chart-row">
                    <div className="status-chart">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={statuses}
                            dataKey="value"
                            nameKey="name"
                            innerRadius={60}
                            outerRadius={85}
                            stroke="none"
                          >
                            {statuses.map((item, index) => (
                              <Cell
                                key={item.name}
                                fill={colors[index % colors.length]}
                              />
                            ))}
                          </Pie>
                          <Tooltip
                            contentStyle={{
                              background: "#202820",
                              border: "1px solid #475347",
                              color: "#edf3ea",
                            }}
                          />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="chart-legend">
                      {statuses.map((item, index) => (
                        <div key={item.name}>
                          <i
                            style={{
                              background: colors[index % colors.length],
                            }}
                          />
                          <span>{item.name}</span>
                          <strong>{item.value}</strong>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="chart-empty">
                    <Workflow size={28} />
                    <p>No engineering tasks yet.</p>
                    <Link className="accent" to="/app/tasks/new">
                      Start your first task
                    </Link>
                  </div>
                )}
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <h2>Repository languages</h2>
                  <FolderGit2 size={18} />
                </div>
                {Object.keys(data.language_distribution).length ? (
                  <div className="language-bars">
                    {Object.entries(data.language_distribution).map(
                      ([name, value]) => (
                        <div key={name}>
                          <div>
                            <span>{name}</span>
                            <strong>
                              {value} {value === 1 ? "project" : "projects"}
                            </strong>
                          </div>
                          <span className="bar-track">
                            <i
                              style={{
                                width: `${(value / Math.max(...Object.values(data.language_distribution))) * 100}%`,
                              }}
                            />
                          </span>
                        </div>
                      ),
                    )}
                  </div>
                ) : (
                  <div className="chart-empty">
                    <FolderGit2 size={28} />
                    <p>Upload a repository to see its language here.</p>
                    <Link className="accent" to="/app/projects">
                      Open projects
                    </Link>
                  </div>
                )}
              </section>
            </div>
            <div className="two-columns">
              <section className="panel">
                <div className="panel-heading">
                  <h2>Recent projects</h2>
                  <Link className="accent" to="/app/projects">
                    View projects
                  </Link>
                </div>
                {data.recent_projects.length ? (
                  data.recent_projects.map((project) => (
                    <Link
                      className="recent-row"
                      key={project.id}
                      to={`/app/projects/${project.id}`}
                    >
                      <FolderGit2 size={19} />
                      <div>
                        <strong>{project.name}</strong>
                        <small>
                          {project.repository?.languages.join(", ") ||
                            "No repository uploaded"}
                        </small>
                      </div>
                      <span className="muted">
                        {project.repository?.file_count ?? "—"} files
                      </span>
                    </Link>
                  ))
                ) : (
                  <p>Your projects will appear here after you create one.</p>
                )}
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <h2>Recent engineering activity</h2>
                  <Link className="accent" to="/app/tasks">
                    View tasks
                  </Link>
                </div>
                {data.recent_tasks.length ? (
                  data.recent_tasks.map((task) => (
                    <Link
                      className="recent-row"
                      key={task.id}
                      to={`/app/tasks/${task.id}`}
                    >
                      <Workflow size={19} />
                      <div>
                        <strong>{task.description}</strong>
                        <small>
                          {new Date(task.created_at).toLocaleString()}
                        </small>
                      </div>
                      <span className="badge">
                        {task.status.replaceAll("_", " ")}
                      </span>
                    </Link>
                  ))
                ) : (
                  <p>No engineering activity recorded yet.</p>
                )}
              </section>
            </div>
          </>
        )
      )}
      <div className="two-columns">
        <section className="panel">
          <div className="panel-heading">
            <h2>System connectivity</h2>
            <button
              className="button secondary small"
              disabled={health.isFetching}
              onClick={() => health.refetch()}
            >
              Check connection
            </button>
          </div>
          {health.isPending ? (
            <Loading />
          ) : health.isError ? (
            <ErrorBox message={errorMessage(health.error)} />
          ) : (
            <div className="status-row">
              <div>
                <strong>Backend and PostgreSQL</strong>
                <p>Database: {health.data.database}</p>
              </div>
              <span className="badge success">Connected</span>
            </div>
          )}
        </section>
        <section className="panel">
          <h2>Account</h2>
          {user.isPending ? (
            <Loading />
          ) : user.isError ? (
            <ErrorBox message={errorMessage(user.error)} />
          ) : (
            <>
              <div className="detail-row">
                <span>Email</span>
                <strong>{user.data.email}</strong>
              </div>
              <div className="account-note">
                Authenticated session confirmed by the API
              </div>
            </>
          )}
        </section>
      </div>
    </>
  );
}

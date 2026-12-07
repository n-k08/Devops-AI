import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, ShieldCheck, Workflow } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { tasksApi } from "../api/tasks.api";
import { agentsApi } from "../api/agents.api";
import { debuggingApi } from "../api/debugging.api";
import { patchesApi } from "../api/patches.api";
import { testsApi } from "../api/tests.api";
import { reviewsApi } from "../api/reviews.api";
import { reportsApi } from "../api/reports.api";
import { projectsApi } from "../api/projects.api";
import { errorMessage } from "../api/client";
import { AgentFlow } from "../components/AgentFlow";
import { ErrorBox, Loading } from "../components/Feedback";
import type { Patch } from "../types/engineering";
const DiffView = lazy(() =>
  import("../components/SourceEditor").then((module) => ({
    default: module.DiffView,
  })),
);
const sections = [
  "Workflow",
  "Findings",
  "Changes",
  "Testing",
  "Verification",
  "Report",
];

export function TaskDetail() {
  const { taskId = "" } = useParams();
  const cache = useQueryClient();
  const [section, setSection] = useState("Workflow");
  const [selectedRole, setSelectedRole] = useState("supervisor");
  const [selectedFile, setSelectedFile] = useState(0);
  const [live, setLive] = useState(false);
  const cursor = useRef(0);
  const task = useQuery({
    queryKey: ["task", taskId],
    queryFn: () => tasksApi.get(taskId),
    refetchInterval: (query) =>
      ["queued", "running"].includes(query.state.data?.status || "")
        ? 3000
        : false,
  });
  const active = ["queued", "running"].includes(task.data?.status || "");
  const interval = active ? 3000 : false;
  const agents = useQuery({
    queryKey: ["agents", taskId],
    queryFn: () => agentsApi.list(taskId),
    refetchInterval: interval,
  });
  const bugs = useQuery({
    queryKey: ["bugs", taskId],
    queryFn: () => debuggingApi.bugs(taskId),
    refetchInterval: interval,
  });
  const patches = useQuery({
    queryKey: ["patches", taskId],
    queryFn: () => patchesApi.list(taskId),
    refetchInterval: interval,
  });
  const tests = useQuery({
    queryKey: ["tests", taskId],
    queryFn: () => testsApi.list(taskId),
    refetchInterval: interval,
  });
  const review = useQuery({
    queryKey: ["review", taskId],
    queryFn: () => reviewsApi.get(taskId),
    refetchInterval: interval,
  });
  const project = useQuery({
    queryKey: ["project", task.data?.project_id],
    queryFn: () => projectsApi.get(task.data!.project_id),
    enabled: !!task.data,
  });
  const invalidate = () => {
    for (const key of ["task", "agents", "bugs", "patches", "tests", "review"])
      cache.invalidateQueries({ queryKey: [key, taskId] });
    cache.invalidateQueries({ queryKey: ["project", task.data?.project_id] });
    cache.invalidateQueries({ queryKey: ["dashboard"] });
  };
  const approve = useMutation({
    mutationFn: patchesApi.approve,
    onSuccess: invalidate,
  });
  const reject = useMutation({
    mutationFn: patchesApi.reject,
    onSuccess: invalidate,
  });
  const rollback = useMutation({
    mutationFn: ({ id, revision }: { id: string; revision: string }) =>
      patchesApi.rollback(id, revision),
    onSuccess: invalidate,
  });
  const download = useMutation({ mutationFn: patchesApi.download });
  const report = useMutation({ mutationFn: reportsApi.download });
  const clarify = useMutation({
    mutationFn: (answer: string) => tasksApi.clarify(taskId, answer),
    onSuccess: invalidate,
  });
  useEffect(() => {
    cursor.current = 0;
  }, [taskId]);
  useEffect(() => {
    if (!active) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const connect = async () => {
      try {
        await agentsApi.subscribe(
          taskId,
          controller.signal,
          cursor.current,
          (id) => {
            cursor.current = id;
            setLive(true);
            for (const key of [
              "task",
              "agents",
              "bugs",
              "patches",
              "tests",
              "review",
            ])
              cache.invalidateQueries({ queryKey: [key, taskId] });
          },
        );
      } catch {
        if (!controller.signal.aborted) setLive(false);
      }
      if (!controller.signal.aborted) timer = setTimeout(connect, 2000);
    };
    connect();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [active, taskId, cache]);
  if (task.isPending) return <Loading>Loading engineering task…</Loading>;
  if (task.isError) return <ErrorBox message={errorMessage(task.error)} />;
  const data = task.data;
  const patch: Patch | undefined = patches.data?.items.at(-1);
  const change =
    patch?.files[Math.min(selectedFile, (patch?.files.length || 1) - 1)];
  const selectedRun = agents.data?.items
    .filter((run) => run.role === selectedRole)
    .at(-1);
  const pendingAction =
    approve.isPending || reject.isPending || rollback.isPending;
  return (
    <>
      <Link className="back-link" to="/app/tasks">
        Engineering tasks / {data.id.slice(0, 8)}
      </Link>
      <div className="page-title task-heading">
        <div>
          <span className="eyebrow">
            {data.type.replaceAll("_", " ")} · PYTHON
          </span>
          <h1>{data.description}</h1>
          <p>
            Attempt {data.current_attempt} of {data.max_attempts} · Created{" "}
            {new Date(data.created_at).toLocaleString()}
          </p>
        </div>
        <span
          className={`badge ${data.status === "awaiting_approval" ? "success" : ""}`}
        >
          {data.status.replaceAll("_", " ")}
        </span>
      </div>
      {data.state.execution_mode === "mock" && (
        <div className="error-box">
          Development fixture mode: agent responses are mocked; execution
          results are actual sandbox evidence.
        </div>
      )}
      {data.error && (
        <ErrorBox
          message={`Task stopped: ${data.error}. Review retained evidence before creating another task.`}
        />
      )}
      {data.status === "awaiting_clarification" && (
        <section className="panel project-form">
          <h2>Clarification required</h2>
          <p>{data.state.requirements?.clarification}</p>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              clarify.mutate(
                String(new FormData(event.currentTarget).get("answer")),
              );
            }}
          >
            <label>
              Your answer
              <textarea name="answer" required minLength={3} maxLength={4000} />
            </label>
            <button className="button primary" disabled={clarify.isPending}>
              Continue task
            </button>
          </form>
          {clarify.isError && (
            <ErrorBox message={errorMessage(clarify.error)} />
          )}
        </section>
      )}
      <nav className="task-tabs" aria-label="Task sections">
        {sections.map((name) => (
          <button
            key={name}
            className={section === name ? "active" : ""}
            aria-pressed={section === name}
            onClick={() => setSection(name)}
          >
            {name}
          </button>
        ))}
        <span className="muted">
          {active
            ? live
              ? "Live updates connected"
              : "Polling backend · connecting live stream"
            : "Execution history"}
        </span>
      </nav>
      {section === "Workflow" && (
        <>
          <section className="panel flow-panel">
            <div className="panel-heading">
              <h2>Agent workflow</h2>
              <Workflow size={18} />
            </div>
            {agents.isPending ? (
              <Loading />
            ) : agents.isError ? (
              <ErrorBox message={errorMessage(agents.error)} />
            ) : (
              <AgentFlow runs={agents.data.items} onSelect={setSelectedRole} />
            )}
          </section>
          <section className="panel">
            <div className="panel-heading">
              <h2>{selectedRole.replaceAll("_", " ")} output</h2>
              <span className="badge">{selectedRun?.status || "pending"}</span>
            </div>
            {selectedRun ? (
              <>
                <p className="run-timing">
                  Started{" "}
                  {new Date(selectedRun.started_at).toLocaleTimeString()}
                  {selectedRun.completed_at &&
                    ` · Duration ${((new Date(selectedRun.completed_at).getTime() - new Date(selectedRun.started_at).getTime()) / 1000).toFixed(2)}s`}
                </p>
                <pre className="log-output">
                  {JSON.stringify(selectedRun.output, null, 2)}
                </pre>
              </>
            ) : (
              <p>This agent has not executed yet.</p>
            )}
          </section>
        </>
      )}
      {section === "Findings" && (
        <>
          <section className="panel">
            <h2>Requirement</h2>
            <p>
              {data.state.requirements?.summary ||
                "Requirement analysis is pending."}
            </p>
            <ul className="evidence-list">
              {data.state.requirements?.acceptance_criteria.map((criterion) => (
                <li key={criterion}>{criterion}</li>
              ))}
            </ul>
          </section>
          <section className="panel">
            <h2>Detected issues</h2>
            {bugs.isPending ? (
              <Loading />
            ) : bugs.isError ? (
              <ErrorBox message={errorMessage(bugs.error)} />
            ) : !bugs.data.items.length ? (
              <p>No findings have been recorded.</p>
            ) : (
              bugs.data.items.map((finding, index) => (
                <article key={index} className="finding">
                  <div className="action-row">
                    <span className="badge">{finding.severity}</span>
                    <span className="badge">{finding.status}</span>
                    <small>
                      Confidence {Math.round(finding.confidence * 100)}%
                    </small>
                  </div>
                  <h3>{finding.description}</h3>
                  <code>
                    {finding.path}:{finding.line}
                  </code>
                  <pre className="log-output">{finding.evidence}</pre>
                </article>
              ))
            )}
          </section>
          <section className="panel">
            <h2>Root cause</h2>
            <p>
              {data.state.root_cause?.explanation ||
                "No root-cause analysis recorded."}
            </p>
            {data.state.root_cause && (
              <>
                <h3>Correction strategy</h3>
                <p>{data.state.root_cause.repair_strategy}</p>
                <ul className="evidence-list">
                  {data.state.root_cause.evidence.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              </>
            )}
          </section>
        </>
      )}
      {section === "Changes" && (
        <section className="panel">
          {patches.isPending ? (
            <Loading />
          ) : patches.isError ? (
            <ErrorBox message={errorMessage(patches.error)} />
          ) : !patch ? (
            <div className="empty-state">
              <h2>No patch proposed yet.</h2>
              <p>Patches appear here after code repair completes.</p>
            </div>
          ) : (
            <>
              <div className="panel-heading">
                <h2>Patch version {patch.version}</h2>
                <span className="badge">{patch.status}</span>
              </div>
              <p>{patch.explanation}</p>
              <div className="change-files">
                {patch.files.map((file, index) => (
                  <button
                    className={`button secondary small ${index === selectedFile ? "selected" : ""}`}
                    key={file.path}
                    onClick={() => setSelectedFile(index)}
                  >
                    {file.path}
                  </button>
                ))}
              </div>
              {change && (
                <>
                  <p>{change.explanation}</p>
                  <Suspense fallback={<Loading>Loading diff editor…</Loading>}>
                    <DiffView before={change.before} after={change.after} />
                  </Suspense>
                </>
              )}
              <details className="log-details">
                <summary>Unified diff</summary>
                <pre className="log-output">{patch.unified_diff}</pre>
              </details>
              <div className="action-row wrap">
                <button
                  className="button secondary"
                  disabled={download.isPending}
                  onClick={() => download.mutate(patch.id)}
                >
                  <Download size={16} />
                  Download patch
                </button>
                {patch.status === "verified" && (
                  <>
                    <button
                      className="button primary"
                      disabled={pendingAction}
                      onClick={() => {
                        if (
                          window.confirm(
                            "Apply this verified patch to a new managed repository snapshot? The original upload will remain unchanged.",
                          )
                        )
                          approve.mutate(patch);
                      }}
                    >
                      Approve patch
                    </button>
                    <button
                      className="button secondary"
                      disabled={pendingAction}
                      onClick={() => {
                        if (window.confirm("Reject this patch?"))
                          reject.mutate(patch.id);
                      }}
                    >
                      Reject patch
                    </button>
                  </>
                )}
                {patch.status === "applied" && (
                  <button
                    className="button secondary"
                    disabled={pendingAction || !project.data?.repository}
                    onClick={() => {
                      if (
                        window.confirm(
                          "Restore the original source as a new managed snapshot?",
                        )
                      )
                        rollback.mutate({
                          id: patch.id,
                          revision: project.data!.repository!.revision,
                        });
                    }}
                  >
                    Roll back applied patch
                  </button>
                )}
              </div>
              <p className="repository-limits">
                Approval creates a managed snapshot. Direct changes to local
                originals and Git branch creation are not available yet.
              </p>
              {[approve, reject, rollback, download]
                .filter((action) => action.isError)
                .map((action, index) => (
                  <ErrorBox key={index} message={errorMessage(action.error)} />
                ))}
            </>
          )}
        </section>
      )}
      {section === "Testing" && (
        <section className="panel">
          <h2>Testing centre</h2>
          <p>
            Actual compile, pytest and Ruff results from isolated Docker
            execution. Coverage is unavailable unless measured.
          </p>
          {tests.isPending ? (
            <Loading />
          ) : tests.isError ? (
            <ErrorBox message={errorMessage(tests.error)} />
          ) : !tests.data.items.length ? (
            <p>No test executions recorded.</p>
          ) : (
            tests.data.items.map((run) => (
              <details className="test-run" key={run.id}>
                <summary>
                  <strong>{run.category.replaceAll("_", " ")}</strong>
                  <span
                    className={`badge ${run.result.status === "passed" ? "success" : ""}`}
                  >
                    {run.result.status}
                  </span>
                  <span>Exit {run.result.exit_code}</span>
                  <span>{(run.result.duration_ms / 1000).toFixed(2)}s</span>
                </summary>
                <div className="test-counts">
                  <span>
                    Passed: {run.result.counts?.passed ?? "Unavailable"}
                  </span>
                  <span>
                    Failed: {run.result.counts?.failed ?? "Unavailable"}
                  </span>
                  <span>
                    Skipped: {run.result.counts?.skipped ?? "Unavailable"}
                  </span>
                  <span>
                    Coverage:{" "}
                    {run.result.coverage_percent === null
                      ? "Unavailable"
                      : `${run.result.coverage_percent}%`}
                  </span>
                </div>
                <code className="command-line">
                  {run.result.command.join(" ")}
                </code>
                <h3>Standard output</h3>
                <pre className="log-output">
                  {run.result.stdout || "(empty)"}
                </pre>
                <h3>Standard error</h3>
                <pre className="log-output">
                  {run.result.stderr || "(empty)"}
                </pre>
                {run.result.truncated && (
                  <p>Output was truncated to the execution limit.</p>
                )}
              </details>
            ))
          )}
        </section>
      )}
      {section === "Verification" && (
        <section className="panel">
          <div className="panel-heading">
            <h2>Independent verification</h2>
            <ShieldCheck size={20} />
          </div>
          {review.isPending ? (
            <Loading />
          ) : review.isError ? (
            <ErrorBox message={errorMessage(review.error)} />
          ) : (
            <>
              <span className="badge">
                {review.data.status.replaceAll("_", " ")}
              </span>
              {review.data.confidence_score != null && (
                <div className="verification-score">
                  <strong>{review.data.confidence_score}%</strong>
                  <span>
                    {review.data.earned_points} / {review.data.available_weight}{" "}
                    available points
                  </span>
                </div>
              )}
              <p>
                {review.data.scoring_note ||
                  "Review has not produced a numeric verification score."}
              </p>
              <ul className="evidence-list">
                {review.data.blockers?.map((blocker) => (
                  <li key={blocker}>{blocker}</li>
                ))}
              </ul>
              {review.data.signals && (
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Signal</th>
                        <th>Available</th>
                        <th>Result</th>
                        <th>Weight</th>
                      </tr>
                    </thead>
                    <tbody>
                      {review.data.signals.map((signal) => (
                        <tr key={signal.category}>
                          <td>{signal.category.replaceAll("_", " ")}</td>
                          <td>{signal.available ? "Yes" : "No"}</td>
                          <td>
                            {signal.available
                              ? signal.passed
                                ? "Passed"
                                : "Failed"
                              : "Unavailable"}
                          </td>
                          <td>{signal.weight}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <h3>Independent reviewer recommendation</h3>
              <p>
                {review.data.independent_review?.recommendation || "Pending"}
              </p>
              <ul className="evidence-list">
                {review.data.independent_review?.findings.map(
                  (finding, index) => (
                    <li key={index}>{finding}</li>
                  ),
                )}
              </ul>
              <h3>Requirement review</h3>
              <ul className="evidence-list">
                {review.data.independent_review?.requirement_results.map(
                  (result, index) => (
                    <li key={index}>{result}</li>
                  ),
                )}
              </ul>
              <h3>Review evidence</h3>
              <ul className="evidence-list">
                {review.data.independent_review?.evidence.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}
      {section === "Report" && (
        <section className="panel">
          <h2>Engineering report</h2>
          <p>
            Export the requirements, agents, patches, test logs, review
            findings, and repair history as JSON.
          </p>
          <div className="detail-row">
            <span>Task ID</span>
            <strong>{data.id}</strong>
          </div>
          <div className="detail-row">
            <span>Outcome</span>
            <strong>{data.status.replaceAll("_", " ")}</strong>
          </div>
          <div className="detail-row">
            <span>Repair attempts</span>
            <strong>
              {data.current_attempt} / {data.max_attempts}
            </strong>
          </div>
          <button
            className="button primary"
            disabled={report.isPending}
            onClick={() => report.mutate(taskId)}
          >
            <Download size={16} />
            {report.isPending ? "Preparing…" : "Download JSON report"}
          </button>
          <p className="repository-limits">
            PDF exports are planned. Token usage is available only when returned
            by the provider.
          </p>
          {report.isError && <ErrorBox message={errorMessage(report.error)} />}
        </section>
      )}
    </>
  );
}

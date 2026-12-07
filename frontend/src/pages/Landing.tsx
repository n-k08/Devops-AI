import {
  Code2,
  GitPullRequest,
  Layers3,
  ShieldCheck,
  Terminal,
  Workflow,
} from "lucide-react";
import { Link } from "react-router-dom";
import { Brand } from "../components/Brand";

const capabilities = [
  {
    icon: Code2,
    title: "Understand the codebase",
    text: "Explore repository structure, dependencies, and the code behind an engineering task.",
  },
  {
    icon: GitPullRequest,
    title: "Repair with context",
    text: "Review focused patches and the failure evidence behind each repair attempt.",
  },
  {
    icon: ShieldCheck,
    title: "Verify independently",
    text: "Keep test evidence, independent review, and human approval at the center of every change.",
  },
];
export function Landing() {
  return (
    <div className="landing">
      <header className="landing-nav">
        <Brand />
        <nav aria-label="Main">
          <a href="#workflow">How it works</a>
          <Link to="/login">Sign in</Link>
          <Link className="button primary small" to="/register">
            Open your workspace
          </Link>
        </nav>
      </header>
      <main>
        <section className="hero">
          <div>
            <span className="eyebrow">
              <Workflow size={15} /> AUTONOMOUS SOFTWARE ENGINEERING
            </span>
            <h1>
              Better repairs.
              <br />
              <span>Built on evidence.</span>
            </h1>
            <p className="hero-copy">
              Your codebase. A team of specialized agents. One clear path from a
              reported bug to an independently verified patch.
            </p>
            <div className="hero-actions">
              <Link className="button primary" to="/register">
                Create a workspace
              </Link>
              <a className="button secondary" href="#workflow">
                Explore the workflow
              </a>
            </div>
            <div className="language-row">
              <span>Designed for</span>
              <b>Python</b>
              <b>Java</b>
              <b>JavaScript / TypeScript</b>
            </div>
          </div>
          <div
            className="architecture-card"
            aria-label="Planned agent architecture"
          >
            <div className="card-top">
              <span>
                <Terminal size={16} /> engineering.pipeline
              </span>
              <span className="tag">ARCHITECTURE</span>
            </div>
            <div className="pipeline-row">
              <Layers3 size={19} />
              <div>
                <strong>Repository context</strong>
                <small>Source, requirements, and acceptance criteria</small>
              </div>
            </div>
            <div className="pipeline-line" />
            <div className="agent-grid">
              {[
                "Supervisor",
                "Requirements",
                "Codebase",
                "Bug detection",
                "Root cause",
                "Code repair",
                "Testing",
                "Verification",
              ].map((name) => (
                <span key={name}>{name}</span>
              ))}
            </div>
            <div className="pipeline-line" />
            <div className="pipeline-row final">
              <ShieldCheck size={22} />
              <div>
                <strong>Evidence before approval</strong>
                <small>Review every proposed source change</small>
              </div>
            </div>
            <p className="architecture-note">
              Implementation in progress · Python workflow first
            </p>
          </div>
        </section>
        <section id="workflow" className="capabilities">
          <div className="section-heading">
            <span className="eyebrow">THE ENGINEERING WORKFLOW</span>
            <h2>From investigation to confidence.</h2>
            <p>
              A shared workflow connects analysis, repair, testing, and review.
            </p>
          </div>
          <div className="feature-grid">
            {capabilities.map(({ icon: Icon, title, text }) => (
              <article key={title}>
                <Icon size={24} />
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>
      </main>
      <footer>
        <Brand />
        <span>Code changes stay under your control.</span>
      </footer>
    </div>
  );
}

import { useEffect, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function loadPipeline(repository) {
  const query = repository ? `?repository=${encodeURIComponent(repository)}` : "";
  const response = await fetch(`${API_URL}/api/pipeline${query}`);
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || "Could not load pipeline data.");
  return body;
}

function statusLabel(run) {
  if (!run) return "NO RUNS";
  if (run.status !== "completed") return run.status.toUpperCase();
  return run.conclusion?.toUpperCase() || "UNKNOWN";
}

function statusClass(value) {
  if (["success", "passed"].includes(value?.toLowerCase())) return "success";
  if (["failure", "failed", "cancelled"].includes(value?.toLowerCase())) return "failure";
  return "pending";
}

function App() {
  const [repository, setRepository] = useState("");
  const [pipeline, setPipeline] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      setPipeline(await loadPipeline(repository.trim()));
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  const run = pipeline?.run;
  const failedJobs = pipeline?.jobs.filter((job) => job.conclusion === "failure") || [];
  const stages = ["build", "test", "deployment"].map((stage) => {
    const job = pipeline?.jobs.find((item) => item.stage === stage);
    return { stage, job };
  });

  return (
    <main className="page-shell">
      <header className="topbar">
        <div className="brand-mark">⌁</div>
        <div>
          <p className="eyebrow">PIPELINE COPILOT</p>
          <h1>Understand every build.</h1>
        </div>
        <div className="read-only-badge">READ-ONLY MONITOR</div>
      </header>

      <section className="repo-form panel">
        <div>
          <p className="eyebrow">GITHUB REPOSITORY</p>
          <h2>What should we inspect?</h2>
          <p className="muted">Enter <code>owner/repository</code>, or leave it blank to use your server default.</p>
        </div>
        <form onSubmit={(event) => { event.preventDefault(); refresh(); }}>
          <input
            aria-label="GitHub repository"
            onChange={(event) => setRepository(event.target.value)}
            placeholder="octocat/hello-world"
            value={repository}
          />
          <button className="primary-button" disabled={loading} type="submit">
            {loading ? "Checking..." : "Inspect pipeline →"}
          </button>
        </form>
      </section>

      {error && <div className="error-message">{error}</div>}

      {pipeline && (
        <>
          <section className="overview-grid">
            <div className="panel repo-card">
              <p className="eyebrow">REPOSITORY</p>
              <h2>{pipeline.repository}</h2>
              <p className="muted">Latest GitHub Actions workflow</p>
              {run && <a href={run.url} rel="noreferrer" target="_blank">Open run on GitHub ↗</a>}
            </div>
            <div className={`panel status-card ${statusClass(run?.conclusion || run?.status)}`}>
              <p className="eyebrow">LATEST RESULT</p>
              <strong>{statusLabel(run)}</strong>
              <span>{run ? `${run.name} · ${run.branch}` : "No workflow runs found"}</span>
            </div>
          </section>

          <section className="panel pipeline-panel">
            <div className="section-heading">
              <div>
                <p className="eyebrow">DELIVERY FLOW</p>
                <h2>Build to deployment</h2>
              </div>
              {run && <span className="commit">commit {run.commit}</span>}
            </div>
            <div className="stage-grid">
              {stages.map(({ stage, job }) => (
                <article className="stage-card" key={stage}>
                  <span className={`stage-dot ${statusClass(job?.conclusion || job?.status)}`} />
                  <p>{stage}</p>
                  <strong>{job ? (job.conclusion || job.status).toUpperCase() : "NOT FOUND"}</strong>
                  {job?.url && <a href={job.url} rel="noreferrer" target="_blank">View job ↗</a>}
                </article>
              ))}
            </div>
          </section>

          <section className="suggestion panel">
            <div className="spark">✦</div>
            <div>
              <p className="eyebrow">SUGGESTED NEXT STEP</p>
              <h2>{failedJobs.length ? "Here is where to start" : "Your pipeline looks healthy"}</h2>
              <p>{pipeline.suggestion}</p>
            </div>
          </section>

          {pipeline.fingerprint && (
            <section className="fingerprint panel">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">FAILURE FINGERPRINT</p>
                  <h2>Start here</h2>
                </div>
                <span className="category-pill">{pipeline.fingerprint.category}</span>
              </div>
              <div className="fingerprint-grid">
                <div><span>Stage</span><strong>{pipeline.fingerprint.stage}</strong></div>
                <div><span>Failed job</span><strong>{pipeline.fingerprint.step}</strong></div>
              </div>
              <pre className="error-line">{pipeline.fingerprint.message}</pre>
              <div className="fingerprint-footer">
                <p>{pipeline.fingerprint.suggestion}</p>
                <a href={pipeline.fingerprint.logs_url} rel="noreferrer" target="_blank">Open full logs ↗</a>
              </div>
            </section>
          )}

          {failedJobs.length > 0 && (
            <section className="panel failures">
              <p className="eyebrow">FAILED JOBS</p>
              {failedJobs.map((job) => (
                <div className="failure-row" key={job.id}>
                  <span className="failure-icon">!</span>
                  <div><strong>{job.name}</strong><span>{job.stage} stage</span></div>
                  <a href={job.url} rel="noreferrer" target="_blank">Inspect logs ↗</a>
                </div>
              ))}
            </section>
          )}
        </>
      )}
      <footer>Read-only GitHub Actions monitor <span>•</span> No repository changes are made</footer>
    </main>
  );
}

export default App;

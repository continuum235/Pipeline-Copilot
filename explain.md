# Pipeline Copilot Explained

## 1. The problem

GitHub Actions can run many jobs, but its logs can be difficult to understand
when something fails. A developer may ask:

- Did the build fail?
- Did the tests fail?
- Did deployment fail?
- Which job should I open first?
- What should I try next?

Pipeline Copilot gives a short, read-only answer to those questions. It reads
workflow information from GitHub and turns it into a simple dashboard.

## 2. What the product does

The user enters a repository such as:

```text
continuum235/github-actions-demo
```

The dashboard displays:

- the latest workflow name and result;
- the branch and short commit SHA;
- build status;
- test status;
- deployment status;
- links to failed GitHub jobs;
- a suggested next debugging step;
- a failure fingerprint with the first useful error line; and
- a likely error category such as dependency, permissions, test, or build.

The application is read-only. It cannot push code, rerun workflows, approve
pull requests, or deploy anything.

## 3. Architecture

```mermaid
flowchart LR
    Developer[Developer] --> Browser[React dashboard]
    Browser --> Backend[FastAPI backend]
    Backend --> GitHub[GitHub Actions REST API]
```

### Frontend

The React frontend runs in an Nginx container on port `3000`. It sends the
selected repository name to the backend and displays the returned JSON.

### Backend

The FastAPI backend runs on port `8000`. It:

1. validates the repository name;
2. reads the GitHub token from the server environment;
3. requests recent workflow runs from GitHub;
4. requests jobs for the latest run;
5. classifies jobs into simple delivery stages;
6. downloads and sanitizes a failed job log; and
7. returns status, a fingerprint, and a suggestion to the frontend.

### GitHub token

The token is never sent to the browser. It stays inside the API container and
is used only for read-only GitHub API requests.

If the token is accidentally exposed, revoke it immediately and create a new
one. Do not put a token in React code, screenshots, Git commits, or issue text.

### Data storage

The current MVP does not require a database. It fetches live workflow data from
GitHub and returns it to the browser. A database can be added later for saved
repositories, users, historical runs, or cached results.

Docker Compose runs the API and frontend as separate services. Both container
images define health checks, and the frontend waits for the API to become
healthy before starting.

## 4. Request flow

```mermaid
sequenceDiagram
    participant User
    participant React
    participant FastAPI
    participant GitHub

    User->>React: Enter owner/repository
    React->>FastAPI: GET /api/pipeline?repository=owner/name
    FastAPI->>GitHub: List workflow runs
    GitHub-->>FastAPI: Latest runs
    FastAPI->>GitHub: List jobs for latest run
    GitHub-->>FastAPI: Job statuses
    FastAPI-->>React: Status, stages, suggestion
    React-->>User: Dashboard result
```

## 5. How stage detection works

The first version uses explainable rules based on job names:

| Job name contains | Detected stage |
| --- | --- |
| `test`, `lint`, `quality`, `check` | Test |
| `build`, `image`, `scan`, `package` | Build |
| `deploy`, `release`, `publish`, `production` | Deployment |
| Anything else | Other |

This is deliberately simple. It works well with common GitHub Actions job
names and is easy to explain during an interview.

## 6. Failure Fingerprint

When a job fails, the backend requests that job's log from GitHub. It then:

1. removes terminal formatting codes;
2. redacts common tokens, passwords, connection strings, and secrets;
3. finds the first useful line containing an error signal;
4. classifies the failure; and
5. returns a short next-step recommendation.

The dashboard displays the result like this:

```text
Stage: build
Failed job: Build and push image
Category: Build failure
First error: failed to resolve base image
Suggested action: Check the Dockerfile and the first Docker build error.
```

This is the project's main differentiator from the standard GitHub Actions
view: it points the user to the first useful error instead of making them scan
the entire log.

## 7. How suggestions work

When a failed job is found, the backend returns a focused suggestion:

| Failed stage | Suggestion |
| --- | --- |
| Test | Inspect the first failing test and reproduce it locally with pytest. |
| Build | Check dependencies, the Dockerfile, and the first build error. |
| Deployment | Check secrets, environment variables, image tags, and platform logs. |
| Other | Open the job logs and inspect the first real error. |

This is an AI-style assistant, but the current implementation is rule-based.
That keeps it free, predictable, and safe while the project is being built.

## 8. Optional future AI layer

An LLM can be added later to summarize selected failure logs. A safe design
would:

1. download only the failed job logs;
2. remove tokens, passwords, and connection strings;
3. send only the sanitized error section to the AI provider;
4. show the explanation as advice, not an automatic fix; and
5. keep all repository changes under explicit user control.

The first version intentionally does not send private logs to an external AI
service.

## 9. Environment variables

```env
GITHUB_TOKEN=github_pat_your_read_only_token
GITHUB_REPOSITORY=YOUR_USERNAME/YOUR_REPOSITORY
# Optional GitHub Enterprise or API proxy endpoint:
# GITHUB_API_URL=https://api.github.com
```

`GITHUB_REPOSITORY` is used when the frontend leaves the repository field
blank. A repository passed in the URL is validated as `owner/name` and takes
precedence over the configured default. `GITHUB_API_URL` can point to a
compatible GitHub API endpoint.

## 10. API contract

### `GET /health`

Returns:

```json
{"status":"ok"}
```

### `GET /api/pipeline?repository=owner/name`

Returns the selected repository, latest run, jobs, and suggestion:

```json
{
  "repository": "owner/project",
  "run": {
    "id": 123,
    "name": "CI/CD",
    "branch": "main",
    "status": "completed",
    "conclusion": "failure",
    "event": "push",
    "commit": "abc1234",
    "url": "https://github.com/owner/project/actions/runs/123",
    "created_at": "2026-12-09T14:00:00+00:00"
  },
  "jobs": [],
  "suggestion": "Check the failed test job.",
  "fingerprint": {
    "stage": "test",
    "step": "Run tests",
    "category": "Test failure",
    "message": "AssertionError: expected 200",
    "suggestion": "Reproduce the first failing test locally with pytest.",
    "logs_url": "https://github.com/owner/project/actions/runs/123/job/456"
  }
}
```

If no workflow runs exist, the response contains `run: null`, an empty jobs
list, and a no-runs suggestion. For the newest run, the backend requests up to
100 jobs and attempts to download the log for the first failed job. Log
download errors are represented in the fingerprint message rather than
failing the whole status response.

## 11. DevOps architecture

```mermaid
flowchart LR
    Commit[Push or pull request] --> Checks[Ruff and pytest]
    Checks --> Gate{Passed?}
    Gate -->|main only| Build[Build image]
    Build --> Scan[Trivy scan for CRITICAL vulnerabilities]
    Scan --> Registry[GHCR]
    Registry --> Deploy[Optional Render deployment]
```

The `lint-and-test` job runs for every push and pull request. The
`build-and-push` job runs only for a successful push to `main` because it uses
`needs: lint-and-test` and a branch condition. The image is tagged `latest`
and `sha-<commit>`; the Trivy step scans the exact SHA tag and ignores
unfixed vulnerabilities.

## 12. Interview explanation

> I built a read-only CI/CD dashboard using React and FastAPI. The backend
> reads GitHub Actions runs and jobs with a fine-grained read-only token,
> classifies failures into build, test, and deployment stages, and provides an
> explainable next-step suggestion. The frontend never receives the token and
> the system does not make repository changes. Docker Compose runs the frontend
> and backend, GitHub Actions tests,
> scans, and publishes the images.

## 13. Main lessons

- Keep secrets on the server side.
- Start with a small, explainable feature before adding an LLM.
- Read-only integrations are safer than automatic repository changes.
- A good dashboard should point users to the first useful error.
- CI/CD tooling should be tested with both successful and failing pipelines.

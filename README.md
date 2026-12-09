# Pipeline Copilot
# Pipeline Copilot

![CI/CD](https://github.com/continuum235/Task-tracker-api/actions/workflows/ci-cd.yml/badge.svg)

Pipeline Copilot is a small, read-only dashboard for understanding GitHub
Actions pipelines. Give it a GitHub repository and a read-only GitHub token.
It shows the latest workflow result, identifies build/test/deployment jobs, and
suggests where to start debugging when a job fails.

For failed jobs, it also creates a failure fingerprint: the first useful error
line, likely category, failed job, and one focused next action.

It does not change repositories, rerun workflows, merge pull requests, or
deploy applications.

## Problem it solves

GitHub Actions shows detailed logs, but a student or developer may not know
which log to open first when a pipeline fails. Pipeline Copilot provides a
simple summary:

```text
Repository: owner/project
Latest result: FAILURE

Build       PASSED
Tests       FAILED
Deployment  NOT STARTED

Suggested next step:
Open the failed test job and reproduce the first failing test locally.
```

## Architecture

```mermaid
flowchart LR
    User[Developer] --> UI[React dashboard]
    UI --> API[FastAPI backend]
    API --> GitHub[GitHub Actions API]
    GitHub --> API
```

The GitHub token stays in the backend container. The browser sends only a
repository name such as `owner/repository`.

### Delivery architecture

```mermaid
flowchart LR
    Developer[Developer] --> GitHub[GitHub repository]
    GitHub --> Actions[GitHub Actions]
    Actions --> Checks[Ruff and pytest]
    Checks --> Image[Build Docker image]
    Image --> Scan[Trivy scan]
    Scan --> GHCR[GHCR]
```

## Technology stack

| Area | Technology |
| --- | --- |
| Frontend | React + Vite |
| Backend | FastAPI + Uvicorn |
| GitHub integration | GitHub REST API |
| Tests | pytest |
| Quality | Ruff |
| Containers | Docker + Docker Compose |
| CI/CD | GitHub Actions |
| Image registry | GitHub Container Registry |
| Security scan | Trivy |

## GitHub token setup

Create a fine-grained GitHub token with the smallest read-only permissions
needed to inspect the repository:

- Repository metadata: read-only
- Actions: read-only
- Contents: read-only when required for private repository access

Never paste a token into the frontend or commit it to Git. If a token is
accidentally exposed, revoke it immediately and create a replacement.

## Run locally

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env`:

```env
GITHUB_TOKEN=github_pat_your_read_only_token
GITHUB_REPOSITORY=YOUR_USERNAME/YOUR_REPOSITORY
# Optional: override GitHub's API endpoint, for example for GitHub Enterprise.
# GITHUB_API_URL=https://api.github.com
```

`GITHUB_REPOSITORY` is used when the repository field is left blank in the
dashboard. A repository entered in the dashboard or passed to the API takes
precedence. The token remains in the API container and is never sent to the
browser.

Start the complete system (the frontend waits for the API health check before
starting):

```bash
docker compose up --build
```

Open the dashboard:

```text
http://localhost:3000
```

The API and Swagger documentation are available at:

- <http://localhost:8000/health>
- <http://localhost:8000/docs>

Enter a repository as `owner/repository`, then select **Inspect pipeline**.

Stop the application:

```bash
docker compose down
```

The application is read-only and does not require a database to inspect
GitHub Actions.

To verify the containers after starting them:

```bash
docker compose ps
curl --fail http://localhost:8000/health
```

## Development commands

Backend setup:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
make install
make lint
make test
```

Frontend-only setup:

```bash
make frontend-install
cd frontend
npm run dev
```

The Vite development server uses `http://localhost:8000` as its API by
default. Set `VITE_API_URL` before building or running the frontend when the
API runs elsewhere:

```bash
VITE_API_URL=http://localhost:9000 npm run dev
```

Useful Make targets:

```bash
make lint
make test
make build
make frontend-build
make up
make down
```

## API endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check backend health |
| `GET` | `/api/pipeline` | Inspect the configured repository |
| `GET` | `/api/pipeline?repository=owner/name` | Inspect a selected repository |
| `GET` | `/docs` | Open Swagger API documentation |

The pipeline endpoint returns the latest workflow run, its jobs, detected
stages, one suggested next step, and a sanitized failure fingerprint when a job
fails.

## CI/CD workflow

The workflow is defined in `.github/workflows/ci-cd.yml`.

- Every push and pull request runs Ruff and pytest.
- Only a successful push to `main` builds and pushes the Docker image.
- GHCR receives `latest` and commit-SHA tags.
- Trivy scans the pushed image and fails on critical vulnerabilities.
- The image name is normalized to lowercase before pushing and scanning, and
  the scan targets the exact `sha-<commit>` image tag.

## Current suggestion engine

The first version uses simple, explainable rules rather than sending private
logs to an external AI service. It downloads the failed job log, removes common
secrets, finds the first meaningful error line, and classifies it. Jobs are
classified using their names:

- `test`, `lint`, or `check` becomes the test stage;
- `build`, `image`, or `scan` becomes the build stage; and
- `deploy`, `release`, or `production` becomes the deployment stage.

The dashboard then gives a focused debugging suggestion. An LLM can be added
later to summarize selected logs, but that should be opt-in and carefully
protected against secret leakage.

## Troubleshooting

### `GITHUB_TOKEN is not configured on the server`

Make sure the token is in `.env`, not only `.env.example`, then recreate the
container:

```bash
docker compose down --remove-orphans
docker compose up --build --force-recreate
```

Check safely without printing the secret:

```bash
docker compose exec api sh -lc \
  'if [ -n "$GITHUB_TOKEN" ]; then echo "token loaded"; else echo "token missing"; fi'
```

### GitHub returns 401 or 403

Check that the token is active, has read-only Actions access, and can access
the selected repository.

### GitHub returns 404

Check the repository spelling and use the exact `owner/repository` format.

### Frontend cannot reach the API

Confirm that both containers are running and that the API is available at
`http://localhost:8000/health`.

For frontend-only development, check `VITE_API_URL` and ensure the API allows
the frontend origin (`http://localhost:5173`).

## Learning outcomes

- Built a React dashboard that consumes a FastAPI service.
- Used a server-side, read-only GitHub token safely.
- Converted GitHub Actions data into simple delivery stages.
- Added explainable suggestions for build, test, and deployment failures.
- Containerized the frontend and backend separately.
- Automated linting, tests, image publishing, and vulnerability scanning.

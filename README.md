# Pipeline Copilot

![CI/CD](https://github.com/continuum235/Task-tracker-api/actions/workflows/ci-cd.yml/badge.svg)

Pipeline Copilot is a read-only dashboard for understanding GitHub Actions
pipelines. Enter a repository and it summarizes the newest workflow run,
maps jobs to build, test, and deployment stages, and points to the first useful
failure when a job fails.

It never pushes code, reruns workflows, merges pull requests, changes
repository settings, or deploys applications.

## What it shows

- Latest workflow name, branch, commit, status, and GitHub link
- Build, test, and deployment stage status
- Links to failed jobs and their full GitHub logs
- A focused next-step suggestion
- A sanitized failure fingerprint containing the first useful error line and
  likely failure category

## Architecture

```mermaid
flowchart LR
    User[Developer] --> Browser[React dashboard]
    Browser --> API[FastAPI backend]
    API --> GitHub[GitHub Actions REST API]
```

The browser sends only a repository name. The GitHub token stays in the API
container and is used for read-only requests.

### Components

| Component | Technology | Local address |
| --- | --- | --- |
| Dashboard | React, Vite, Nginx | `http://localhost:3000` |
| API | FastAPI, Uvicorn | `http://localhost:8000` |
| API documentation | FastAPI Swagger | `http://localhost:8000/docs` |

The application has no database. Each refresh reads live data from GitHub.

## Quick start with Docker Compose

### 1. Configure GitHub access

Create a fine-grained GitHub token with the minimum read-only permissions
needed for the repositories you want to inspect:

- Repository metadata: read-only
- Actions: read-only
- Contents: read-only when required for private repository access

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env`:

```env
GITHUB_TOKEN=github_pat_your_read_only_token
GITHUB_REPOSITORY=owner/repository
# Optional GitHub Enterprise or API proxy endpoint:
# GITHUB_API_URL=https://api.github.com
```

`GITHUB_REPOSITORY` is used when the repository field is blank in the
dashboard. A repository entered in the UI or passed to the API overrides it.

Never commit `.env`, place the token in frontend code, or print the token in
logs. If it is exposed, revoke it immediately and create a replacement.

### 2. Start the application

```bash
docker compose up --build
```

The frontend waits for the API health check before starting. Open
<http://localhost:3000>, enter a repository in `owner/repository` format, and
select **Inspect pipeline**.

Run in the background:

```bash
docker compose up --build --detach
```

Verify the services:

```bash
docker compose ps
curl --fail http://localhost:8000/health
```

Stop the application:

```bash
docker compose down
```

## Configuration

| Variable | Required | Description |
| --- | --- | --- |
| `GITHUB_TOKEN` | Yes | Server-side fine-grained GitHub token |
| `GITHUB_REPOSITORY` | Recommended | Default repository in `owner/name` format |
| `GITHUB_API_URL` | No | GitHub-compatible API endpoint; defaults to `https://api.github.com` |
| `VITE_API_URL` | No | Frontend API URL; defaults to `http://localhost:8000` during frontend development |

For frontend-only development, set `VITE_API_URL` before starting Vite:

```bash
VITE_API_URL=http://localhost:8000 npm run dev
```

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Returns `{"status":"ok"}` |
| `GET` | `/api/pipeline` | Inspects the configured default repository |
| `GET` | `/api/pipeline?repository=owner/name` | Inspects the selected repository |
| `GET` | `/docs` | Opens Swagger API documentation |

The pipeline endpoint reads up to ten recent workflow runs, inspects the jobs
from the newest run, and attempts to download the first failed job log. If no
runs exist, it returns an empty result with a no-runs suggestion. If a log
cannot be downloaded, the status response still returns and links to the full
GitHub job log.

Example:

```bash
curl --fail \
  'http://localhost:8000/api/pipeline?repository=owner/repository'
```

Do not include the GitHub token in the command. The API reads it from the
server environment.

## How suggestions work

The first version uses explainable rules instead of sending private logs to an
external AI service.

Jobs are classified from their names:

| Job name contains | Stage |
| --- | --- |
| `test`, `lint`, `quality`, `check` | Test |
| `build`, `image`, `scan`, `package` | Build |
| `deploy`, `release`, `publish`, `production` | Deployment |
| Anything else | Other |

For a failed job, the backend removes terminal formatting, redacts common
secrets and connection strings, finds the first meaningful error line, and
returns a focused suggestion. The rules are deliberately simple, predictable,
and safe to inspect.

## Local development

Requirements:

- Python 3.12
- Node.js and npm for frontend development
- Docker Compose v2 for container development

Backend checks:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
make install
make lint
make test
```

Frontend checks:

```bash
make frontend-install
make frontend-build
cd frontend
npm run dev
```

Useful targets:

```bash
make lint
make test
make build
make up
make down
```

## CI/CD

The workflow is defined in `.github/workflows/ci-cd.yml`.

1. Every push and pull request runs Ruff and pytest.
2. A successful push to `main` builds the backend Docker image.
3. The image name is normalized to lowercase and pushed to GHCR.
4. GHCR receives `latest` and `sha-<commit>` tags.
5. Trivy scans the exact SHA tag for critical vulnerabilities and ignores
   unfixed findings.

## Troubleshooting

### `GITHUB_TOKEN is not configured on the server`

Confirm that `.env` exists beside `docker-compose.yml`, then recreate the
containers:

```bash
docker compose down --remove-orphans
docker compose up --build --force-recreate
```

Check only whether the variable exists; do not print its value:

```bash
docker compose exec api sh -lc \
  'if [ -n "$GITHUB_TOKEN" ]; then echo "token loaded"; else echo "token missing"; fi'
```

### GitHub returns 401 or 403

Check that the token is active, fine-grained, read-only, and authorized for
the selected repository and Actions data.

### GitHub returns 404

Check the spelling and use the exact `owner/repository` format. A private
repository may also appear unavailable when the token lacks access.

### The frontend cannot reach the API

Confirm both containers are running and check:

```bash
curl --fail http://localhost:8000/health
```

For frontend-only development, verify `VITE_API_URL` and the API's allowed
frontend origin.

## Security boundaries

- The dashboard is read-only.
- The GitHub token is server-side only.
- Failure logs are sanitized before a fingerprint is returned.
- No repository changes are made by the application.
- No private logs are sent to an external AI provider in this version.

## Project documentation

- [Runbook](runbook.md): startup, verification, operations, and incident checks
- [Technical explanation](explain.md): architecture, request flow, and design rationale

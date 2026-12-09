# Pipeline Copilot

![CI/CD](https://github.com/YOUR_USERNAME/YOUR_REPOSITORY/actions/workflows/ci-cd.yml/badge.svg)

A small, production-style Task Tracker API built to demonstrate a complete
DevOps workflow. The application is written in Python with FastAPI, stores data
in Neon hosted PostgreSQL, runs in Docker Compose locally, and publishes
container images to GitHub Container Registry through GitHub Actions.

## Architecture

```mermaid
flowchart LR
    Developer[Developer] --> GitHub[GitHub]
    GitHub --> Actions[GitHub Actions]
    Actions --> Lint[Lint]
    Actions --> Test[Test]
    Actions --> Build[Build image]
    Build --> Scan[Trivy scan]
    Scan --> GHCR[GHCR]
    GHCR --> Render[Render deployment]
```

Pull requests and all pushes run linting and tests. Only a successful push to
`main` builds, scans, and publishes an image. Render is the intended deployment
target after the image is available in GHCR.

## Tech stack

| Area | Technology |
| --- | --- |
| Language | Python 3.12 |
| API | FastAPI + Uvicorn |
| Frontend | React + Vite |
| ORM | SQLAlchemy |
| Database | Neon hosted PostgreSQL |
| Testing | pytest + FastAPI TestClient |
| Code quality | Ruff |
| Containers | Docker + Docker Compose |
| CI/CD | GitHub Actions |
| Registry | GitHub Container Registry |
| Security scanning | Trivy |

## Run locally

Create a Neon project and copy its pooled PostgreSQL connection string into
`.env`:

```bash
cp .env.example .env
docker compose up --build
```

Replace the example `DATABASE_URL` with the connection string from Neon. Keep
`sslmode=require` enabled. The API container connects to Neon over the
internet; no local database container is started.

The React dashboard is available at <http://localhost:3000>. The API is
available at <http://localhost:8000>, and interactive Swagger docs are
available at <http://localhost:8000/docs>.

Stop the services with:

```bash
docker compose down
```

`docker compose down` removes the local API container. Database data remains in
Neon and is managed from the Neon dashboard.

## Development commands

Create and activate a Python 3.12 virtual environment, then install the
dependencies:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
make install
```

For frontend-only development:

```bash
make frontend-install
cd frontend
npm run dev
```

The Vite development server uses `http://localhost:8000` as its API by
default. Set `VITE_API_URL` if the API runs elsewhere.

Available Make targets:

```bash
make lint     # Run Ruff
make test     # Run pytest
make build    # Build the Docker image
make frontend-build # Build the React production bundle
make up       # Build and start Compose services
make down     # Stop and remove Compose services
```

On Windows, use WSL or install GNU Make separately. PowerShell users can copy
the environment file with `Copy-Item .env.example .env`.

## API endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check API health |
| `POST` | `/tasks` | Create a task |
| `GET` | `/tasks` | List all tasks |
| `GET` | `/tasks/{id}` | Get one task |
| `PUT` | `/tasks/{id}` | Update a task |
| `DELETE` | `/tasks/{id}` | Delete a task |

Example request:

```bash
curl --request POST http://localhost:8000/tasks \
  --header 'Content-Type: application/json' \
  --data '{"title":"Prepare interview notes","description":"Review CI/CD design"}'
```

## CI/CD

The workflow is defined in `.github/workflows/ci-cd.yml`.

- Every push and pull request runs Ruff and pytest.
- A push to `main` waits for those checks, builds the image, scans it with
  Trivy, and pushes `latest` plus a commit-SHA tag to GHCR.
- The workflow uses the built-in `GITHUB_TOKEN`; no registry password is
  hardcoded in the repository.

## What I learned

- How to package a FastAPI service as a small, non-root Docker image.
- How an API container connects securely to a managed Neon PostgreSQL database.
- How dependency overrides make API tests independent of external services.
- How `needs:` creates a safe CI/CD promotion gate.
- How image tags, layer caching, and vulnerability scanning fit into a
  container delivery pipeline.
# Task-tracker-api

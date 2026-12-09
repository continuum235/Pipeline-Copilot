# Task Tracker API Runbook

This runbook explains how to take the project from a fresh checkout to a
running API, verify it, push it through CI/CD, and clean it up afterward.

## 1. Prerequisites

Install the following tools:

- Git
- Python 3.12
- Docker Desktop or Docker Engine
- Docker Compose v2
- GNU Make (optional but recommended)
- A Neon account and project

Check the installations:

```bash
git --version
python3.12 --version
docker --version
docker compose version
make --version
```

In Neon, create a project and copy its pooled connection string from the
dashboard. The connection string is the only database setting this application
needs.

On Windows, use Docker Desktop with WSL2, or use PowerShell with GNU Make
installed separately. The commands below use macOS/Linux/WSL syntax unless a
Windows alternative is shown.

## 2. Get the project

Clone the repository and enter its directory:

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
cd YOUR_REPOSITORY
```

If the project already exists locally:

```bash
cd task-tracker-devops
git pull origin main
```

## 3. Configure environment variables

Create the local environment file:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace the example URL with the pooled connection string from
your Neon dashboard. Keep `sslmode=require` enabled:

```env
DATABASE_URL=postgresql+psycopg2://neon_user:neon_password@ep-example-123456.us-east-2.aws.neon.tech/neondb?sslmode=require
```

Create the Neon project and database before starting the API. Never commit
`.env`; it is excluded by `.gitignore`.

## 4. Create a Python development environment

This step is useful for running linting and tests directly on the host:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
make install
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 5. Run quality checks locally

Run linting:

```bash
make lint
```

Run tests:

```bash
make test
```

Expected result:

```text
5 passed
```

If either command fails, fix the problem before building or pushing the image.

## 6. Build the Docker image

Build the API image directly:

```bash
make build
```

Equivalent command:

```bash
docker build -t task-tracker-api:local .
```

Confirm that the image exists:

```bash
docker images task-tracker-api
```

The Dockerfile uses a builder stage, Python 3.12 slim for the final image, and
the non-root `app` user.

## 7. Start the complete system

Start the React frontend and API container, connected to Neon:

```bash
docker compose up --build
```

To run in the background:

```bash
docker compose up --build --detach
```

Compose will build and start the frontend and API containers. The API connects
to the Neon database using `DATABASE_URL`; no local PostgreSQL container is
started.

Check service status:

```bash
docker compose ps
```

The frontend and API should be running. Neon database health is monitored from
the Neon dashboard.

## 8. Verify the running API

Check the health endpoint:

```bash
curl --fail http://localhost:8000/health
```

Expected response:

```json
{"status":"ok"}
```

Create a task:

```bash
curl --request POST http://localhost:8000/tasks \
  --header 'Content-Type: application/json' \
  --data '{"title":"Run the project","description":"Verify the full stack"}'
```

List tasks:

```bash
curl http://localhost:8000/tasks
```

Open the interactive API documentation at:

```text
http://localhost:8000/docs
```

Open the task dashboard at:

```text
http://localhost:3000
```

## 9. Inspect logs

Show logs for all services:

```bash
docker compose logs
```

Follow API logs:

```bash
docker compose logs --follow api
```

Follow frontend logs:

```bash
docker compose logs --follow frontend
```

## 10. Stop the system

Stop and remove the containers and network:

```bash
docker compose down
```

The API container is removed, but all database data remains safely in Neon.

## 11. Run the GitHub Actions pipeline

First, create a GitHub repository and update the README badge placeholders.
Then configure the Git identity and remote:

```bash
git config user.name "Your Name"
git config user.email "you@example.com"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
```

Commit and push the project:

```bash
git add .
git commit -m "Build Task Tracker DevOps project"
git branch -M main
git push --set-upstream origin main
```

The workflow in `.github/workflows/ci-cd.yml` then behaves as follows:

- every push runs Ruff and pytest;
- every pull request runs Ruff and pytest;
- a push to `main` waits for those checks;
- the Docker image is built only after the checks pass;
- Trivy scans the image for critical vulnerabilities; and
- the image is pushed to GHCR with `latest` and commit-SHA tags.

The workflow uses GitHub's built-in `GITHUB_TOKEN`. The build job needs these
minimal permissions:

```yaml
contents: read
packages: write
```

After a successful run, the image is available at:

```text
ghcr.io/YOUR_USERNAME/YOUR_REPOSITORY:latest
```

## 12. Optional deployment handoff

The project architecture shows Render as the deployment target. A deployment
service should use the GHCR image and provide this runtime value:

- `DATABASE_URL`

Do not place production credentials in the repository. Add them through the
deployment platform's secret or environment-variable settings.

## 13. Troubleshooting

### Port 8000 is already in use

Find the process or container using the port:

```bash
docker ps
```

Stop the conflicting container, or change the host-side port in
`docker-compose.yml`, for example:

```yaml
ports:
  - "8001:8000"
```

The API would then be available at `http://localhost:8001`.

### Cannot connect to Neon

Check that the Neon project is running and that `DATABASE_URL` is copied
correctly from the Neon dashboard. The URL must use SSL and must be reachable
from the machine running Docker.

Correct:

```text
postgresql+psycopg2://neon_user:neon_password@ep-example-123456.us-east-2.aws.neon.tech/neondb?sslmode=require
```

### GitHub image push fails

Check that:

1. the workflow ran from a push to `main`;
2. the `build-and-push` job received `packages: write` permission;
3. the GHCR image name is correct; and
4. the login step uses `secrets.GITHUB_TOKEN`.

### Trivy fails

Read the package and version named in the Trivy output. Update the dependency
or base image, rebuild, and push again.

## 14. End-to-end checklist

- [ ] Python 3.12 and Docker are installed.
- [ ] `.env` was created from `.env.example`.
- [ ] Dependencies were installed in a virtual environment.
- [ ] `make lint` passes.
- [ ] `make test` passes.
- [ ] Docker image builds successfully.
- [ ] Neon project is created and reachable.
- [ ] API `/health` returns `{"status":"ok"}`.
- [ ] React dashboard opens at `http://localhost:3000`.
- [ ] A task can be created and listed.
- [ ] Changes are pushed to GitHub.
- [ ] GitHub Actions lint and test job passes.
- [ ] The `main` build, Trivy scan, and GHCR push pass.
- [ ] Production secrets are configured outside Git.

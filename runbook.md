# Pipeline Copilot Runbook

This runbook starts the read-only GitHub Actions dashboard from a fresh
checkout and explains how to diagnose the common setup errors.

## 1. Prerequisites

Install:

- Git
- Docker and Docker Compose v2
- Python 3.12 for local backend checks
- Node.js and npm for frontend-only development

Check Docker:

```bash
docker --version
docker compose version
```

## 2. Configure GitHub access

Create a fine-grained GitHub token with read-only access to repository metadata
and Actions. Add it to `.env`; never commit it or paste it into the frontend.
Add read-only Contents access when private-repository access requires it.

```bash
cp .env.example .env
```

Edit `.env`:

```env
GITHUB_TOKEN=github_pat_your_read_only_token
GITHUB_REPOSITORY=YOUR_USERNAME/YOUR_REPOSITORY
# Optional GitHub Enterprise or API proxy endpoint:
# GITHUB_API_URL=https://api.github.com
```

The repository value is the server default. A repository entered in the UI or
passed as the `repository` query parameter overrides it.

If a token is exposed, revoke it immediately and create a replacement.

## 3. Start the application

Build and start the backend and frontend:

```bash
docker compose up --build
```

Run in the background:

```bash
docker compose up --build --detach
```

The services are:

| Service | URL | Purpose |
| --- | --- | --- |
| Frontend | `http://localhost:3000` | Pipeline dashboard |
| API | `http://localhost:8000` | Backend service |
| Swagger | `http://localhost:8000/docs` | API documentation |

Both images include Docker health checks. The frontend service waits for the
API service to report healthy before it starts.

## 4. Verify the application

Check the backend:

```bash
curl --fail http://localhost:8000/health
```

Expected:

```json
{"status":"ok"}
```

Check both containers:

```bash
docker compose ps
```

The `api` and `frontend` services should show `Up` and, after their startup
checks complete, `healthy`.

Open `http://localhost:3000`, enter a repository in `owner/name` format, and
select **Inspect pipeline**.

The dashboard shows:

- latest workflow result;
- build, test, and deployment stages;
- failed job links;
- a suggested next debugging step; and
- a sanitized failure fingerprint when a job log is available.

## 5. Test the pipeline endpoint directly

```bash
curl "http://localhost:8000/api/pipeline?repository=owner/name"
```

Do not include the GitHub token in this command. The backend reads it from the
container environment.

To use the configured default repository instead, omit the query parameter:

```bash
curl --fail http://localhost:8000/api/pipeline
```

The endpoint reads the ten most recent workflow runs, inspects jobs for the
newest run, and downloads a failed job log when available. A log download
failure does not prevent the status response; the dashboard links to the full
GitHub job log instead.

## 6. Verify the token safely

Never print the token. Check only whether it exists:

```bash
docker compose exec api sh -lc \
  'if [ -n "$GITHUB_TOKEN" ]; then echo "token loaded"; else echo "token missing"; fi'
```

If it is missing, recreate the containers after editing `.env`:

```bash
docker compose down --remove-orphans
docker compose up --build --force-recreate
```

Make sure `.env` is in the project root beside `docker-compose.yml`, not only
in `.env.example`.

## 7. Run local quality checks

```bash
python3.12 -m venv .venv
source .venv/bin/activate
make install
make lint
make test
```

Build the frontend bundle:

```bash
make frontend-build
```

## 8. Inspect logs

```bash
docker compose logs --follow api
docker compose logs --follow frontend
```

Useful errors:

| Error | Meaning |
| --- | --- |
| `GITHUB_TOKEN is not configured on the server` | The API container did not receive `.env` |
| HTTP 401 or 403 | Token is invalid or lacks access |
| HTTP 404 | Repository name is wrong or inaccessible |
| `Could not reach GitHub` | Network or GitHub API connectivity issue |
| Frontend cannot reach API | API is stopped or CORS/URL is misconfigured |

## 9. Stop the application

```bash
docker compose down
```

No database volume is created by this MVP. The dashboard reads live data from
GitHub each time it is refreshed.

To stop and remove orphaned Compose services as well:

```bash
docker compose down --remove-orphans
```

## 10. CI/CD pipeline

Push changes to GitHub:

```bash
git add .
git commit -m "Update Pipeline Copilot"
git push origin main
```

GitHub Actions then:

1. runs Ruff and pytest on every push and pull request;
2. builds the image only after checks pass on `main`;
3. normalizes the GHCR image name to lowercase;
4. pushes `latest` and `sha-<commit>` tags to GHCR; and
5. scans the exact `sha-<commit>` tag with Trivy, failing on unfixed critical
   vulnerabilities.

## 11. Security checklist

- [ ] `.env` is ignored by Git.
- [ ] The GitHub token is fine-grained and read-only.
- [ ] The token is not in React code, screenshots, logs, or commits.
- [ ] Exposed tokens are revoked immediately.
- [ ] The dashboard remains read-only.
- [ ] Production secrets are configured outside the repository.

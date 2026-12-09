# Task Tracker DevOps Project Explained

## Problem statement

People often need a simple way to record tasks, mark them as complete, and
update or delete them. The goal of this project is to build a small Task
Tracker API and deliver it using a reliable DevOps process.

The project should:

- provide an API for creating and managing tasks;
- store tasks safely in Neon hosted PostgreSQL;
- run consistently on different computers using Docker;
- automatically test every code change; and
- build, scan, and publish a container image when code reaches `main`.

In simple terms, this project demonstrates how application code moves from a
developer's laptop to a container registry in a safe and repeatable way.

## What the application does

The API manages tasks with these fields:

- `id`: unique task number;
- `title`: short task name;
- `description`: optional details;
- `done`: whether the task is complete; and
- `created_at`: when the task was created.

Available endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check whether the API is running |
| `POST` | `/tasks` | Create a task |
| `GET` | `/tasks` | List tasks |
| `GET` | `/tasks/{id}` | Get one task |
| `PUT` | `/tasks/{id}` | Update a task |
| `DELETE` | `/tasks/{id}` | Delete a task |

## Architecture

### CI/CD architecture

```mermaid
flowchart LR
    Developer[Developer laptop] --> GitHub[GitHub repository]
    GitHub --> Actions[GitHub Actions]
    Actions --> Lint[ Ruff lint ]
    Actions --> Test[ pytest tests ]
    Lint --> Gate{Checks pass?}
    Test --> Gate
    Gate --> Build[Build Docker image]
    Build --> Scan[Trivy security scan]
    Scan --> GHCR[GitHub Container Registry]
    GHCR --> Render[Render deployment]
```

Every push and pull request runs linting and tests. Building and publishing
only happen after a successful push to `main`.

### Local Docker architecture

```mermaid
flowchart LR
    User[Developer or client] --> API[FastAPI container]
    User --> Frontend[React frontend]
    Frontend --> API
    API --> Neon[(Neon hosted PostgreSQL)]
```

Docker Compose starts the API container and gives it the Neon connection string.
Neon runs and manages the PostgreSQL database separately from the application
container.

## Technology in simple terms

| Technology | Role |
| --- | --- |
| Python 3.12 | Programming language |
| FastAPI | Web API framework |
| React + Vite | Interactive web frontend |
| SQLAlchemy | Python database toolkit and ORM |
| Neon PostgreSQL | Managed production database |
| pytest | Automated testing |
| Ruff | Fast Python linting |
| Docker | Packages the application into a container |
| Docker Compose | Runs the API container locally |
| GitHub Actions | Automates testing and delivery |
| GHCR | Stores Docker images |
| Trivy | Scans images for vulnerabilities |

## Interview questions and model answers

### 1. Why use FastAPI?

FastAPI provides type validation, automatic API documentation, and good
performance while keeping the Python code simple.

### 2. Why use PostgreSQL instead of SQLite in production?

PostgreSQL handles concurrent users, reliable transactions, and production
workloads better. SQLite is used in tests because it is fast and needs no
external database server.

### 3. Why override the database in tests?

The tests replace PostgreSQL with an in-memory SQLite database. This makes them
fast, isolated, and easy to run in CI.

### 4. What does Docker Compose do?

Docker Compose builds and runs the React frontend and API containers locally.
It loads the Neon connection string from `.env` and passes it into the API
container.

### 5. Why use a managed database?

Neon manages PostgreSQL backups, availability, networking, and database
operations, so the project does not need to run a database container locally.

### 6. Why keep the database URL in an environment variable?

It keeps credentials and environment-specific connection details out of source
code. The Neon URL should never be committed to Git.

### 7. Why use a multi-stage Docker build?

The builder stage installs dependencies, while the final stage contains only
what is needed to run the application. This reduces unnecessary image content.

### 8. Why run the container as a non-root user?

If the application is compromised, a non-root user has fewer permissions and
limits the possible damage.

### 9. What does `.dockerignore` do?

It keeps unnecessary or sensitive files, such as tests, caches, Git files,
local databases, and `.env`, out of the Docker build context.

### 10. What does `needs: lint-and-test` do?

It makes the image publishing job wait for the lint and test job to finish
successfully.

### 11. When does the image get pushed to GHCR?

Only after a successful push to the `main` branch and only when linting and
tests have passed.

### 12. Why use both `latest` and commit-SHA tags?

`latest` is convenient for referring to the newest image. The commit-SHA tag
identifies one exact version and makes releases traceable.

### 13. How are secrets handled?

Local secrets are stored in `.env`, which is ignored by Git. GitHub uses its
built-in `GITHUB_TOKEN`, so registry credentials are not hardcoded.

### 14. What does Trivy do?

Trivy checks the operating system packages and Python libraries in the image
for known security vulnerabilities. Critical findings fail the pipeline.

### 15. How would you debug a failed deployment?

I would inspect the failed workflow step, verify environment variables and
image tags, check container logs, confirm database health, and reproduce the
problem locally with Docker Compose.

## Resume bullet points

- Built and containerized a FastAPI task-tracking API with Neon PostgreSQL,
  SQLAlchemy, Docker Compose, and non-root execution.

- Implemented GitHub Actions CI/CD automation that runs Ruff and pytest on
  every change, then builds, scans, and publishes SHA-tagged images to GHCR on
  merges to `main`.

- Created isolated SQLite API tests and documented a reproducible local
  workflow using pinned Python dependencies, Makefile commands, and
  environment-based configuration.

## Five things that can break and how to debug them

### 1. Ruff fails

Run `ruff check .` locally. Read the file and line reported by Ruff, fix the
style or import problem, and push again.

### 2. pytest fails

Run `pytest -vv` to see the failing test and traceback. Check the API response,
database override, and test data setup.

### 3. Docker build fails

Inspect the Docker build step. Check the Dockerfile paths, Python version,
dependency pins, and whether the base image is available.

### 4. GHCR push fails

Confirm that the workflow is running on `main`, that the job has
`packages: write` permission, and that it uses `GITHUB_TOKEN` for login.

### 5. Trivy finds a critical vulnerability

Identify the affected package, update the base image or dependency, rebuild the
image locally, and run the scan again before pushing.

## Main lesson

The important lesson is not only how to write the API. It is how to create a
repeatable path from code to delivery:

1. write and test the application;
2. package it in a secure container;
3. run it locally with Compose and connect it to Neon;
4. automate quality checks with GitHub Actions; and
5. publish only tested and scanned images.

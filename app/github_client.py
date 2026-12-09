"""Small read-only client for the GitHub Actions API."""

import os
import re
from typing import Any

import httpx
from fastapi import HTTPException, status

GITHUB_API_URL = os.getenv("GITHUB_API_URL", "https://api.github.com")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
DEFAULT_REPOSITORY = os.getenv("GITHUB_REPOSITORY")
REPOSITORY_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def configured_repository(repository: str | None) -> str:
    """Return a validated owner/name repository value."""
    selected = repository or DEFAULT_REPOSITORY
    if not selected or not REPOSITORY_PATTERN.fullmatch(selected):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a repository as owner/name or set GITHUB_REPOSITORY.",
        )
    return selected


def github_headers() -> dict[str, str]:
    """Build GitHub API headers without exposing the token to the frontend."""
    if not GITHUB_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GITHUB_TOKEN is not configured on the server.",
        )
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def github_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Fetch one GitHub API resource and translate common errors."""
    try:
        response = httpx.get(
            f"{GITHUB_API_URL}{path}",
            headers=github_headers(),
            params=params,
            timeout=15,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            detail = "Repository or workflow run was not found. Check access and spelling."
        elif error.response.status_code in (401, 403):
            detail = "GitHub rejected the token. Check its repository and Actions permissions."
        else:
            detail = f"GitHub API returned HTTP {error.response.status_code}."
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail) from error
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach GitHub.",
        ) from error
    return response.json()


def github_get_text(path: str) -> str:
    """Fetch a job log, following GitHub's temporary download redirect."""
    try:
        response = httpx.get(
            f"{GITHUB_API_URL}{path}",
            headers=github_headers(),
            follow_redirects=True,
            timeout=20,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        if error.response.status_code in (401, 403):
            detail = "GitHub rejected log access. Check the token's Actions permission."
        else:
            detail = f"GitHub log request returned HTTP {error.response.status_code}."
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail) from error
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not download the GitHub job log.",
        ) from error
    return response.text


def get_pipeline_data(
    repository: str | None,
) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    """Return repository name, recent runs, and jobs for the newest run."""
    selected_repository = configured_repository(repository)
    runs_response = github_get(
        f"/repos/{selected_repository}/actions/runs",
        params={"per_page": 10},
    )
    runs = runs_response.get("workflow_runs", [])
    if not runs:
        return selected_repository, {}, []

    latest_run = runs[0]
    jobs_response = github_get(
        f"/repos/{selected_repository}/actions/runs/{latest_run['id']}/jobs",
        params={"per_page": 100},
    )
    return selected_repository, latest_run, jobs_response.get("jobs", [])

"""Pipeline status endpoint and explainable failure suggestions."""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.fingerprint import category_for, first_error_line
from app.github_client import get_pipeline_data, github_get_text
from app.schemas import FailureFingerprint, PipelineJob, PipelineResponse, PipelineRun

router = APIRouter(prefix="/api", tags=["pipeline"])


def stage_for_job(name: str) -> str:
    """Map common GitHub Actions job names to a simple delivery stage."""
    job_name = name.lower()
    if any(word in job_name for word in ("test", "lint", "quality", "check")):
        return "test"
    if any(word in job_name for word in ("build", "image", "scan", "package")):
        return "build"
    if any(word in job_name for word in ("deploy", "release", "publish", "production")):
        return "deployment"
    return "other"


def suggestion_for(stage: str, conclusion: str | None) -> str:
    """Give a short, actionable suggestion without changing the repository."""
    if conclusion in (None, "success", "skipped"):
        return "No action needed. This stage did not report a failure."
    suggestions = {
        "test": (
            "Open the failed test job and inspect the first failing test. "
            "Reproduce it locally with pytest."
        ),
        "build": "Check dependency installation, the Dockerfile, and the first Docker build error.",
        "deployment": (
            "Check deployment secrets, environment variables, image tags, and platform logs."
        ),
        "other": (
            "Open the failed job logs and inspect the first error before the final "
            "cancellation message."
        ),
    }
    return suggestions[stage]


def parse_run(run: dict[str, Any]) -> PipelineRun:
    return PipelineRun(
        id=run["id"],
        name=run.get("name", "Unnamed workflow"),
        branch=run.get("head_branch") or "unknown",
        status=run.get("status", "unknown"),
        conclusion=run.get("conclusion"),
        event=run.get("event", "unknown"),
        commit=run.get("head_sha", "")[:7],
        url=run.get("html_url", ""),
        created_at=datetime.fromisoformat(run["created_at"].replace("Z", "+00:00")),
    )


@router.get("/pipeline", response_model=PipelineResponse)
def pipeline_status(
    repository: str | None = Query(
        default=None, description="GitHub repository in owner/name format"
    ),
) -> PipelineResponse:
    selected_repository, latest_run, jobs = get_pipeline_data(repository)
    if not latest_run:
        return PipelineResponse(
            repository=selected_repository,
            run=None,
            jobs=[],
            suggestion="No GitHub Actions runs found yet.",
            fingerprint=None,
        )

    parsed_jobs = [
        PipelineJob(
            id=job["id"],
            name=job.get("name", "Unnamed job"),
            stage=stage_for_job(job.get("name", "")),
            status=job.get("status", "unknown"),
            conclusion=job.get("conclusion"),
            url=job.get("html_url", ""),
        )
        for job in jobs
    ]
    failed_job = next((job for job in parsed_jobs if job.conclusion == "failure"), None)
    failed_stage = failed_job.stage if failed_job else "other"
    suggestion = (
        suggestion_for(failed_stage, failed_job.conclusion if failed_job else "success")
        if failed_job
        else suggestion_for("other", latest_run.get("conclusion"))
    )
    fingerprint = None
    if failed_job:
        try:
            log = github_get_text(f"/repos/{selected_repository}/actions/jobs/{failed_job.id}/logs")
        except HTTPException:
            log = "The job log could not be downloaded. Open the full log on GitHub."
        message = first_error_line(log)
        category = category_for(failed_job.stage, failed_job.name, message)
        fingerprint = FailureFingerprint(
            stage=failed_job.stage,
            step=failed_job.name,
            category=category,
            message=message,
            suggestion=suggestion,
            logs_url=failed_job.url,
        )
    return PipelineResponse(
        repository=selected_repository,
        run=parse_run(latest_run),
        jobs=parsed_jobs,
        suggestion=suggestion,
        fingerprint=fingerprint,
    )

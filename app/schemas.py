"""Pydantic request and response schemas."""

from datetime import datetime

from pydantic import BaseModel


class PipelineJob(BaseModel):
    """A GitHub Actions job shown in the dashboard."""

    id: int
    name: str
    stage: str
    status: str
    conclusion: str | None
    url: str


class PipelineRun(BaseModel):
    """The latest workflow run for a repository."""

    id: int
    name: str
    branch: str
    status: str
    conclusion: str | None
    event: str
    commit: str
    url: str
    created_at: datetime


class FailureFingerprint(BaseModel):
    """The first useful error found in a failed job log."""

    stage: str
    step: str
    category: str
    message: str
    suggestion: str
    logs_url: str


class PipelineResponse(BaseModel):
    """Data consumed by the React CI/CD dashboard."""

    repository: str
    run: PipelineRun | None
    jobs: list[PipelineJob]
    suggestion: str
    fingerprint: FailureFingerprint | None

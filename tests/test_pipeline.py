"""Tests for the read-only pipeline dashboard API."""

import pytest
from fastapi import HTTPException

from app.github_client import configured_repository
from app.main import health_check
from app.pipeline import stage_for_job, suggestion_for


def test_stage_detection() -> None:
    assert stage_for_job("Lint and test") == "test"
    assert stage_for_job("Build and push image") == "build"
    assert stage_for_job("Deploy to production") == "deployment"
    assert stage_for_job("Docs") == "other"


def test_failure_suggestions() -> None:
    assert "pytest" in suggestion_for("test", "failure")
    assert "Dockerfile" in suggestion_for("build", "failure")
    assert "secrets" in suggestion_for("deployment", "failure")


def test_health_check() -> None:
    assert health_check() == {"status": "ok"}


def test_pipeline_requires_repository_or_default(monkeypatch) -> None:
    monkeypatch.setattr("app.github_client.DEFAULT_REPOSITORY", None)
    with pytest.raises(HTTPException) as error:
        configured_repository(None)
    assert error.value.status_code == 400

"""Tests for safe failure fingerprint extraction."""

from app.fingerprint import category_for, first_error_line, sanitize_log


def test_sanitize_log_redacts_secrets() -> None:
    log = "password=top-secret github_pat_abc123 DATABASE_URL=postgresql://user:pass@db"
    clean_log = sanitize_log(log)
    assert "top-secret" not in clean_log
    assert "github_pat_abc123" not in clean_log
    assert "postgresql://" not in clean_log


def test_first_error_line_ignores_action_metadata() -> None:
    log = "##[error] wrapper\nsetup complete\nAssertionError: expected 200"
    assert first_error_line(log) == "AssertionError: expected 200"


def test_category_for_common_build_failure() -> None:
    assert (
        category_for("build", "Build Docker image", "failed to resolve base image")
        == "Build failure"
    )

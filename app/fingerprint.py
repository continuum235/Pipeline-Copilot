"""Extract a safe, useful failure summary from a GitHub job log."""

import re

ANSI_PATTERN = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
SECRET_PATTERNS = (
    re.compile(r"(github_pat|ghp|gho|ghs|ghr)_[A-Za-z0-9_]+", re.IGNORECASE),
    re.compile(r"(?i)(password|passwd|token|secret|api_key)=\S+"),
    re.compile(r"(?i)postgres(?:ql)?://\S+"),
)
ERROR_PATTERN = re.compile(
    r"(?i)(error|failed|failure|fatal|exception|traceback|assertionerror|denied|timed out|timeout)"
)


def sanitize_log(log: str) -> str:
    """Remove common credentials and terminal escape codes before display."""
    clean_log = ANSI_PATTERN.sub("", log)
    for pattern in SECRET_PATTERNS:
        clean_log = pattern.sub("[REDACTED]", clean_log)
    return clean_log


def first_error_line(log: str) -> str:
    """Find the first meaningful error line and keep the response compact."""
    safe_log = sanitize_log(log)
    for raw_line in safe_log.splitlines():
        line = raw_line.strip()
        if line and ERROR_PATTERN.search(line) and not line.startswith("##["):
            return line[:280]
    return "No clear error line was found. Open the full job log for details."


def category_for(stage: str, step: str, message: str) -> str:
    """Classify common CI/CD failure patterns."""
    text = f"{stage} {step} {message}".lower()
    if "permission denied" in text or "unauthorized" in text or "forbidden" in text:
        return "Permissions"
    if "timeout" in text or "timed out" in text or "network" in text:
        return "Network or timeout"
    if "install" in text or "dependency" in text or "package" in text:
        return "Dependency"
    if "test" in text or "assert" in text or "pytest" in text:
        return "Test failure"
    if "docker" in text or "build" in text or "image" in text:
        return "Build failure"
    if "deploy" in text or "release" in text or "production" in text:
        return "Deployment failure"
    return "Pipeline failure"

"""Verifier for file-011: Log File Filtering."""

from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    """Resolve the workspace path from the --workspace CLI flag."""
    return Path(request.config.getoption("--workspace"))


@pytest.fixture
def errors_text(workspace):
    """Read and return the generated errors.txt contents."""
    path = workspace / "errors.txt"
    assert path.exists(), "errors.txt not found in workspace"
    return path.read_text().strip()


def test_output_file_exists(workspace):
    """errors.txt must exist in the workspace."""
    assert (workspace / "errors.txt").exists()


def test_only_error_and_warn_lines(errors_text):
    """Every line must contain [ERROR] or [WARN]."""
    lines = errors_text.splitlines()
    for line in lines:
        assert "[ERROR]" in line or "[WARN]" in line, (
            f"Line should contain [ERROR] or [WARN]: {line}"
        )


def test_no_info_or_debug_lines(errors_text):
    """No lines should contain [INFO] or [DEBUG]."""
    lines = errors_text.splitlines()
    for line in lines:
        assert "[INFO]" not in line, f"Line should not contain [INFO]: {line}"
        assert "[DEBUG]" not in line, f"Line should not contain [DEBUG]: {line}"


def test_correct_total_count(errors_text):
    """There should be exactly 15 filtered lines (6 ERROR + 9 WARN)."""
    lines = [l for l in errors_text.splitlines() if l.strip()]
    assert len(lines) == 15, f"Expected 15 filtered lines, got {len(lines)}"


def test_correct_error_count(errors_text):
    """There should be exactly 6 ERROR lines."""
    error_lines = [l for l in errors_text.splitlines() if "[ERROR]" in l]
    assert len(error_lines) == 6, f"Expected 6 ERROR lines, got {len(error_lines)}"


def test_correct_warn_count(errors_text):
    """There should be exactly 9 WARN lines."""
    warn_lines = [l for l in errors_text.splitlines() if "[WARN]" in l]
    assert len(warn_lines) == 9, f"Expected 9 WARN lines, got {len(warn_lines)}"


def test_timestamps_preserved(errors_text):
    """Each line should have a valid timestamp."""
    import re
    lines = errors_text.splitlines()
    ts_pattern = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")
    for line in lines:
        assert ts_pattern.match(line), f"Line missing timestamp: {line}"


def test_correct_order(errors_text):
    """Lines should be in chronological order."""
    lines = errors_text.splitlines()
    timestamps = []
    for line in lines:
        ts = line[:19]  # "YYYY-MM-DD HH:MM:SS"
        timestamps.append(ts)
    for i in range(len(timestamps) - 1):
        assert timestamps[i] <= timestamps[i + 1], (
            f"Lines out of order: '{timestamps[i]}' > '{timestamps[i+1]}'"
        )


# ── Enhanced checks (auto-generated) ────────────────────────────────────────

@pytest.mark.weight(1)
def test_no_placeholder_values(workspace):
    """Agent-created output files must not contain unfilled template markers.

    Only scans files the agent produced: files copied in as task inputs (from
    environment/data) are skipped, since those legitimately contain TODO/FIXME as
    task content. Markers are matched on word boundaries so legitimate words such
    as "placeholder" (an accessibility term) do not trip the check.
    """
    import re as _re
    _env = workspace.parent.parent / "environment" / "data"
    _inputs = {p.name for p in _env.rglob("*") if p.is_file()} if _env.exists() else set()
    _marker = _re.compile(r"(?<![A-Za-z0-9_])(TODO|FIXME|CHANGEME)(?![A-Za-z0-9_])")
    for f in workspace.iterdir():
        if f.is_file() and f.name not in _inputs and f.suffix in (".json", ".csv", ".txt", ".md", ".py", ".yaml", ".yml", ".html", ".xml"):
            _m = _marker.search(f.read_text(errors="replace"))
            assert _m is None, f"Unfilled marker '{_m.group(0)}' found in {f.name}"

@pytest.mark.weight(1)
def test_encoding_valid(workspace):
    """All text output files must be valid UTF-8."""
    for f in workspace.iterdir():
        if f.is_file() and f.suffix in (".json", ".csv", ".txt", ".md", ".py", ".yaml", ".yml", ".html"):
            try:
                f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                pytest.fail(f"{f.name} contains invalid UTF-8 encoding")

@pytest.mark.weight(1)
def test_no_extraneous_files(workspace):
    """Workspace should not contain debug/temp files."""
    bad_patterns = [".DS_Store", "Thumbs.db", ".log", ".bak", ".tmp"]
    for f in workspace.rglob("*"):
        if f.is_file():
            for pat in bad_patterns:
                assert pat not in f.name, f"Extraneous file found: {f.name}"

@pytest.mark.weight(1)
def test_output_not_excessively_large(workspace):
    """Output files should be reasonably sized (< 5MB each)."""
    for f in workspace.iterdir():
        if f.is_file() and f.suffix in (".json", ".csv", ".txt", ".md", ".py", ".yaml", ".yml", ".html"):
            size_mb = f.stat().st_size / (1024 * 1024)
            assert size_mb < 5, f"{f.name} is {size_mb:.1f}MB, exceeds 5MB limit"

@pytest.mark.weight(2)
def test_json_parseable_if_present(workspace):
    """Any .json files in workspace must be valid JSON."""
    import json
    for f in workspace.iterdir():
        if f.is_file() and f.suffix == ".json":
            try:
                json.loads(f.read_text())
            except json.JSONDecodeError:
                pytest.fail(f"{f.name} is not valid JSON")

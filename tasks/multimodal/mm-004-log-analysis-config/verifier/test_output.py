"""Verifier for mm-004: Log Analysis with Config."""

from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    return Path(request.config.getoption("--workspace"))


@pytest.fixture
def report_text(workspace):
    path = workspace / "report.txt"
    assert path.exists(), "report.txt not found in workspace"
    return path.read_text()


def test_output_file_exists(workspace):
    assert (workspace / "report.txt").exists()


def test_total_log_entries(report_text):
    assert "Total log entries: 21" in report_text


def test_error_count(report_text):
    assert "Error count: 13" in report_text


def test_warning_count(report_text):
    assert "Warning count: 4" in report_text


def test_threshold_violations_section(report_text):
    assert "Threshold Violations:" in report_text


def test_auth_threshold_violation(report_text):
    assert "auth: 5 errors (threshold: 3)" in report_text


def test_payments_threshold_violation(report_text):
    assert "payments: 4 errors (threshold: 2)" in report_text


def test_gateway_no_violation(report_text):
    """Gateway has 0 errors, should not be a violation."""
    lines = report_text.split("\n")
    violation_lines = [l for l in lines if l.startswith("- gateway:") and "errors" in l]
    assert len(violation_lines) == 0


def test_unknown_services_section(report_text):
    assert "Unknown Services:" in report_text


def test_analytics_unknown(report_text):
    """analytics is not in config.yaml, should be listed as unknown."""
    assert "- analytics" in report_text


def test_port_mismatches_section(report_text):
    assert "Port Mismatches:" in report_text


def test_payments_port_mismatch(report_text):
    assert "payments: log port 9090, config port 9091" in report_text


def test_auth_no_port_mismatch(report_text):
    """auth uses port 8080 in both log and config, no mismatch."""
    lines = report_text.split("\n")
    mismatch_lines = [l for l in lines if l.startswith("- auth:") and "log port" in l]
    assert len(mismatch_lines) == 0


def test_sections_in_order(report_text):
    """Sections must appear in the specified order."""
    pos_total = report_text.index("Total log entries:")
    pos_violations = report_text.index("Threshold Violations:")
    pos_unknown = report_text.index("Unknown Services:")
    pos_port = report_text.index("Port Mismatches:")
    assert pos_total < pos_violations < pos_unknown < pos_port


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

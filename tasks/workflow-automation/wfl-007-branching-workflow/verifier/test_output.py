"""Verifier for wfl-007: Branching Workflow with Decision Tree."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    """Resolve the workspace path from the --workspace CLI flag."""
    return Path(request.config.getoption("--workspace"))


@pytest.fixture
def processed(workspace):
    """Load the processed applications."""
    path = workspace / "processed_applications.json"
    assert path.exists(), "processed_applications.json not found"
    return json.loads(path.read_text())


@pytest.fixture
def app_by_id(processed):
    """Create a lookup dict by application ID."""
    return {a["id"]: a for a in processed}


def test_output_file_exists(workspace):
    """processed_applications.json must exist."""
    assert (workspace / "processed_applications.json").exists()


def test_all_applications_processed(processed):
    """All 8 applications must be in the output."""
    assert len(processed) == 8, f"Expected 8 applications, got {len(processed)}"


def test_all_have_required_fields(processed):
    """Each result must have all required fields."""
    required = {"id", "applicant", "status", "rate", "conditions", "rejection_reason", "path"}
    for app in processed:
        assert required.issubset(set(app.keys())), (
            f"App {app.get('id')} missing fields: {required - set(app.keys())}"
        )


def test_app001_approved_low_rate(app_by_id):
    """app_001: credit 780, ratio 30000/95000=0.316 <= 0.4 -> approved at 4.5%."""
    app = app_by_id["app_001"]
    assert app["status"] == "approved"
    assert app["rate"] == 4.5
    assert app["conditions"] == []
    assert app["rejection_reason"] is None


def test_app002_conditional_high_credit(app_by_id):
    """app_002: credit 720, ratio 35000/60000=0.583 > 0.4 -> conditional at 6.0%."""
    app = app_by_id["app_002"]
    assert app["status"] == "conditionally_approved"
    assert app["rate"] == 6.0
    assert "requires collateral" in app["conditions"]


def test_app003_conditional_manual(app_by_id):
    """app_003: credit 650, emp_years 4 >= 3 -> conditional at 7.5%."""
    app = app_by_id["app_003"]
    assert app["status"] == "conditionally_approved"
    assert app["rate"] == 7.5
    assert "requires co-signer" in app["conditions"]


def test_app004_rejected_credit(app_by_id):
    """app_004: credit 450 < 500 -> rejected (credit too low)."""
    app = app_by_id["app_004"]
    assert app["status"] == "rejected"
    assert app["rate"] is None
    assert "credit" in app["rejection_reason"].lower()


def test_app005_rejected_employment(app_by_id):
    """app_005: credit 580, emp_years 1 < 3 -> rejected (insufficient employment)."""
    app = app_by_id["app_005"]
    assert app["status"] == "rejected"
    assert "employment" in app["rejection_reason"].lower()


def test_app006_approved(app_by_id):
    """app_006: credit 810, ratio 50000/120000=0.417 > 0.4 -> conditional at 6.0%."""
    app = app_by_id["app_006"]
    assert app["status"] == "conditionally_approved"
    assert app["rate"] == 6.0


def test_app007_conditional_manual(app_by_id):
    """app_007: credit 690 (500-699), emp_years 6 >= 3 -> conditional at 7.5%."""
    app = app_by_id["app_007"]
    assert app["status"] == "conditionally_approved"
    assert app["rate"] == 7.5


def test_app008_conditional_high_credit(app_by_id):
    """app_008: credit 740, ratio 45000/55000=0.818 > 0.4 -> conditional at 6.0%."""
    app = app_by_id["app_008"]
    assert app["status"] == "conditionally_approved"
    assert app["rate"] == 6.0


def test_paths_start_with_initial_review(processed):
    """All paths must start with initial_review."""
    for app in processed:
        assert app["path"][0] == "initial_review", (
            f"App {app['id']} path doesn't start with initial_review: {app['path']}"
        )


def test_paths_have_minimum_length(processed):
    """All paths must have at least 2 steps."""
    for app in processed:
        assert len(app["path"]) >= 2, (
            f"App {app['id']} path too short: {app['path']}"
        )


def test_status_distribution(processed):
    """Should have 1 approved, 5 conditional, 2 rejected."""
    statuses = [a["status"] for a in processed]
    assert statuses.count("approved") == 1
    assert statuses.count("conditionally_approved") == 5
    assert statuses.count("rejected") == 2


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

@pytest.mark.weight(2)
def test_no_empty_critical_fields(workspace):
    """JSON output must not have empty-string or null values in top-level fields."""
    import json
    path = workspace / "applications.json"
    if not path.exists():
        pytest.skip("output file not found")
    data = json.loads(path.read_text())
    items = data if isinstance(data, list) else [data]
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        for k, v in item.items():
            assert v is not None, f"Item {i}: field '{k}' is null"
            if isinstance(v, str):
                assert v.strip() != "", f"Item {i}: field '{k}' is empty string"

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
def test_consistent_key_naming(workspace):
    """JSON keys should use a consistent naming convention."""
    import json, re
    path = workspace / "applications.json"
    if not path.exists():
        pytest.skip("output file not found")
    data = json.loads(path.read_text())
    items = data if isinstance(data, list) else [data]
    all_keys = set()
    for item in items:
        if isinstance(item, dict):
            all_keys.update(item.keys())
    if len(all_keys) < 2:
        return
    snake = sum(1 for k in all_keys if re.match(r'^[a-z][a-z0-9_]*$', k))
    camel = sum(1 for k in all_keys if re.match(r'^[a-z][a-zA-Z0-9]*$', k) and not re.match(r'^[a-z][a-z0-9_]*$', k))
    pascal = sum(1 for k in all_keys if re.match(r'^[A-Z][a-zA-Z0-9]*$', k))
    dominant = max(snake, camel, pascal)
    consistency = dominant / len(all_keys) if all_keys else 1
    assert consistency >= 0.7, f"Key naming inconsistent: {snake} snake, {camel} camel, {pascal} pascal out of {len(all_keys)} keys"

@pytest.mark.weight(1)
def test_no_duplicate_entries(workspace):
    """Output should not contain exact duplicate rows/objects."""
    import json
    path = workspace / "applications.json"
    if not path.exists():
        pytest.skip("output file not found")
    text = path.read_text().strip()
    if path.suffix == ".json":
        data = json.loads(text)
        if isinstance(data, list):
            serialized = [json.dumps(item, sort_keys=True) for item in data]
            dupes = len(serialized) - len(set(serialized))
            assert dupes == 0, f"Found {dupes} duplicate entries in {path.name}"
    elif path.suffix == ".csv":
        lines_list = text.splitlines()
        if len(lines_list) > 1:
            data_lines = lines_list[1:]
            dupes = len(data_lines) - len(set(data_lines))
            assert dupes == 0, f"Found {dupes} duplicate rows in {path.name}"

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

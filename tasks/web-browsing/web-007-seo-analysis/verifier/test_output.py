"""Verifier for web-007: SEO Analysis."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    return Path(request.config.getoption("--workspace"))


@pytest.fixture
def report(workspace):
    path = workspace / "seo_report.json"
    assert path.exists(), "seo_report.json not found"
    return json.loads(path.read_text())


def test_output_file_exists(workspace):
    assert (workspace / "seo_report.json").exists()


def test_all_pages_analyzed(report):
    assert len(report["pages"]) == 3


def test_has_total_issues(report):
    assert "total_issues" in report
    assert report["total_issues"] >= 8


def test_has_issue_summary(report):
    assert "issue_summary" in report
    assert isinstance(report["issue_summary"], dict)


def test_about_page_missing_meta(report):
    about = [p for p in report["pages"] if p["file"] == "about.html"][0]
    assert about["has_meta_description"] is False
    assert "missing_meta_description" in about["issues"]


def test_about_page_title_too_short(report):
    about = [p for p in report["pages"] if p["file"] == "about.html"][0]
    assert "title_too_short" in about["issues"]


def test_about_page_missing_h1(report):
    about = [p for p in report["pages"] if p["file"] == "about.html"][0]
    assert about["h1_count"] == 0
    assert "missing_h1" in about["issues"]


def test_services_multiple_h1(report):
    services = [p for p in report["pages"] if p["file"] == "services.html"][0]
    assert services["h1_count"] == 2
    assert "multiple_h1" in services["issues"]


def test_index_has_canonical(report):
    index = [p for p in report["pages"] if p["file"] == "index.html"][0]
    assert index["has_canonical"] is True


def test_about_missing_canonical(report):
    about = [p for p in report["pages"] if p["file"] == "about.html"][0]
    assert about["has_canonical"] is False


def test_missing_alt_detected(report):
    summary = report["issue_summary"]
    assert summary.get("missing_alt", 0) >= 3


def test_pages_have_required_fields(report):
    for page in report["pages"]:
        assert "file" in page
        assert "title" in page
        assert "has_meta_description" in page
        assert "h1_count" in page
        assert "issues" in page


def test_heading_skip_detected(report):
    about = [p for p in report["pages"] if p["file"] == "about.html"][0]
    assert "heading_skip" in about["issues"]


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
    path = workspace / "seo_report.json"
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
    path = workspace / "seo_report.json"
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
    path = workspace / "seo_report.json"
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

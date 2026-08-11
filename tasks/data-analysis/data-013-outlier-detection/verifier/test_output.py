"""Verifier for data-013: Outlier Detection Report."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    """Resolve the workspace path from the --workspace CLI flag."""
    return Path(request.config.getoption("--workspace"))


@pytest.fixture
def report(workspace):
    """Read and parse outlier_report.json."""
    path = workspace / "outlier_report.json"
    assert path.exists(), "outlier_report.json not found in workspace"
    return json.loads(path.read_text())


def test_output_file_exists(workspace):
    """outlier_report.json must exist in the workspace."""
    assert (workspace / "outlier_report.json").exists()


def test_top_level_keys(report):
    """Report must contain all required top-level keys."""
    required = {"total_records", "outlier_count", "outliers", "summary_by_sensor"}
    assert required.issubset(report.keys()), f"Missing keys: {required - report.keys()}"


def test_total_records(report):
    """Total records must equal the number of rows in the CSV (36)."""
    assert report["total_records"] == 36


def test_outlier_count_matches_list(report):
    """outlier_count must match the length of the outliers list."""
    assert report["outlier_count"] == len(report["outliers"])


def test_outlier_count_is_correct(report):
    """There should be exactly 5 outliers in this dataset."""
    assert report["outlier_count"] == 5, f"Expected 5 outliers, got {report['outlier_count']}"


def test_outlier_structure(report):
    """Each outlier must have sensor_id, timestamp, value, z_score."""
    for o in report["outliers"]:
        assert "sensor_id" in o
        assert "timestamp" in o
        assert "value" in o
        assert "z_score" in o
        assert isinstance(o["z_score"], (int, float))


def test_known_outlier_values(report):
    """Known outlier values must be present in the outliers list."""
    outlier_values = {(o["sensor_id"], o["value"]) for o in report["outliers"]}
    # TEMP-01: 55.0 and -5.0 are outliers
    assert ("TEMP-01", 55.0) in outlier_values, "TEMP-01 value 55.0 should be an outlier"
    assert ("TEMP-01", -5.0) in outlier_values, "TEMP-01 value -5.0 should be an outlier"
    # HUM-01: 95.0 and 10.0 are outliers
    assert ("HUM-01", 95.0) in outlier_values, "HUM-01 value 95.0 should be an outlier"
    assert ("HUM-01", 10.0) in outlier_values, "HUM-01 value 10.0 should be an outlier"
    # PRES-01: 1050.0 is an outlier
    assert ("PRES-01", 1050.0) in outlier_values, "PRES-01 value 1050.0 should be an outlier"


def test_outliers_sorted_by_abs_z_score(report):
    """Outliers must be sorted by absolute z-score in descending order."""
    z_scores = [abs(o["z_score"]) for o in report["outliers"]]
    assert z_scores == sorted(z_scores, reverse=True), "Outliers not sorted by absolute z-score descending"


def test_summary_by_sensor_keys(report):
    """summary_by_sensor must contain all three sensors."""
    assert "TEMP-01" in report["summary_by_sensor"]
    assert "HUM-01" in report["summary_by_sensor"]
    assert "PRES-01" in report["summary_by_sensor"]


def test_summary_sensor_structure(report):
    """Each sensor summary must have required fields."""
    required = {"total_readings", "outlier_count", "mean", "std", "q1", "q3"}
    for sid, summary in report["summary_by_sensor"].items():
        assert required.issubset(summary.keys()), f"{sid} missing keys: {required - summary.keys()}"


def test_summary_sensor_readings_count(report):
    """Each sensor has 12 readings."""
    for sid, summary in report["summary_by_sensor"].items():
        assert summary["total_readings"] == 12, f"{sid} should have 12 readings"


def test_summary_sensor_outlier_counts(report):
    """TEMP-01 has 2 outliers, HUM-01 has 2, PRES-01 has 1."""
    s = report["summary_by_sensor"]
    assert s["TEMP-01"]["outlier_count"] == 2
    assert s["HUM-01"]["outlier_count"] == 2
    assert s["PRES-01"]["outlier_count"] == 1


def test_z_scores_are_rounded(report):
    """z_score values should be rounded to 2 decimal places."""
    for o in report["outliers"]:
        z_str = str(o["z_score"])
        if "." in z_str:
            decimals = len(z_str.split(".")[1])
            assert decimals <= 2, f"z_score {o['z_score']} has more than 2 decimal places"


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
    path = workspace / "outlier_report.json"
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
    path = workspace / "outlier_report.json"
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
    path = workspace / "measurements.csv"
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

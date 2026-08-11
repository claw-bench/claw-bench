"""Verifier for wfl-013: Task Scheduler."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    return request.config.getoption("--workspace")


@pytest.fixture
def schedule(workspace):
    path = Path(workspace) / "schedule.json"
    assert path.exists(), "schedule.json not found in workspace"
    return json.loads(path.read_text())


@pytest.fixture
def tasks(workspace):
    path = Path(workspace) / "tasks.json"
    return json.loads(path.read_text())


def test_output_file_exists(workspace):
    assert (Path(workspace) / "schedule.json").exists()


def test_all_tasks_scheduled(schedule, tasks):
    scheduled_ids = {s["id"] for s in schedule}
    task_ids = {t["id"] for t in tasks}
    assert scheduled_ids == task_ids, f"Missing: {task_ids - scheduled_ids}"


def test_entry_structure(schedule):
    for entry in schedule:
        assert "id" in entry
        assert "start_time" in entry
        assert "end_time" in entry
        assert entry["end_time"] > entry["start_time"]


def test_no_overlaps(schedule):
    for i in range(len(schedule) - 1):
        assert schedule[i]["end_time"] <= schedule[i + 1]["start_time"], \
            f"{schedule[i]['id']} overlaps with {schedule[i+1]['id']}"


def test_dependencies_respected(schedule, tasks):
    task_map = {t["id"]: t for t in tasks}
    end_times = {s["id"]: s["end_time"] for s in schedule}
    start_times = {s["id"]: s["start_time"] for s in schedule}
    for entry in schedule:
        deps = task_map[entry["id"]]["dependencies"]
        for dep in deps:
            assert end_times[dep] <= start_times[entry["id"]], \
                f"{entry['id']} starts before dependency {dep} finishes"


def test_durations_correct(schedule, tasks):
    task_map = {t["id"]: t for t in tasks}
    for entry in schedule:
        expected_dur = task_map[entry["id"]]["duration_minutes"]
        actual_dur = entry["end_time"] - entry["start_time"]
        assert actual_dur == expected_dur, \
            f"{entry['id']}: expected duration {expected_dur}, got {actual_dur}"


def test_starts_at_zero(schedule):
    assert schedule[0]["start_time"] == 0, "First task should start at time 0"


def test_priority_ordering(schedule, tasks):
    """Among root tasks (no deps), higher priority ones should be scheduled first."""
    task_map = {t["id"]: t for t in tasks}
    root_tasks = [t["id"] for t in tasks if not t["dependencies"]]
    schedule_order = [s["id"] for s in schedule if s["id"] in root_tasks]
    # T7 (pri 1, deadline 50), T1 (pri 1, deadline 60), T3 (pri 1, deadline 100)
    # should come before T6 (pri 4)
    t6_idx = schedule_order.index("T6")
    for tid in ["T7", "T1", "T3"]:
        assert schedule_order.index(tid) < t6_idx, \
            f"{tid} should be scheduled before T6"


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
    path = workspace / "tasks.json"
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
    path = workspace / "tasks.json"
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
    path = workspace / "tasks.json"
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

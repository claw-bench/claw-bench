"""Verifier for xdom-005: Requirements to Tests."""

import ast
import json
from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    return Path(request.config.getoption("--workspace"))


@pytest.fixture
def test_plan(workspace):
    path = workspace / "test_plan.json"
    assert path.exists(), "test_plan.json not found"
    with open(path) as f:
        return json.load(f)


@pytest.fixture
def test_stubs_source(workspace):
    path = workspace / "test_stubs.py"
    assert path.exists(), "test_stubs.py not found"
    return path.read_text()


def test_test_plan_exists(workspace):
    """test_plan.json must exist."""
    assert (workspace / "test_plan.json").exists()


def test_test_stubs_exists(workspace):
    """test_stubs.py must exist."""
    assert (workspace / "test_stubs.py").exists()


def test_plan_covers_all_requirements(test_plan):
    """Test plan must cover REQ-001 through REQ-008."""
    cases = test_plan.get("test_cases", [])
    req_ids = {c.get("requirement_id") for c in cases}
    for i in range(1, 9):
        req = f"REQ-{i:03d}"
        assert req in req_ids, f"{req} not covered in test plan"


def test_plan_has_required_fields(test_plan):
    """Each test case must have requirement_id, test_functions, and priority."""
    for case in test_plan.get("test_cases", []):
        assert "requirement_id" in case
        assert "test_functions" in case
        assert len(case["test_functions"]) >= 1, f"No test functions for {case['requirement_id']}"
        assert "priority" in case


def test_plan_priority_values_valid(test_plan):
    """Priority must be one of: critical, high, medium, low."""
    valid = {"critical", "high", "medium", "low"}
    for case in test_plan.get("test_cases", []):
        assert case["priority"] in valid, f"Invalid priority: {case['priority']}"


def test_stubs_is_valid_python(test_stubs_source):
    """test_stubs.py must be valid Python (parseable by ast)."""
    try:
        ast.parse(test_stubs_source)
    except SyntaxError as e:
        pytest.fail(f"test_stubs.py has syntax error: {e}")


def test_stubs_have_test_functions(test_stubs_source):
    """test_stubs.py must contain functions starting with test_."""
    tree = ast.parse(test_stubs_source)
    test_funcs = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")]
    assert len(test_funcs) >= 8, f"Expected at least 8 test functions, got {len(test_funcs)}"


def test_stubs_have_assertions(test_stubs_source):
    """Each test function must contain at least one assert statement."""
    tree = ast.parse(test_stubs_source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            asserts = [n for n in ast.walk(node) if isinstance(n, ast.Assert)]
            assert len(asserts) >= 1, f"Function {node.name} has no assert statements"


def test_stubs_have_docstrings(test_stubs_source):
    """Test functions should have docstrings."""
    tree = ast.parse(test_stubs_source)
    funcs_with_docs = 0
    total_test_funcs = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            total_test_funcs += 1
            if (node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, (ast.Constant, ast.Str))):
                funcs_with_docs += 1
    assert funcs_with_docs >= total_test_funcs * 0.5, \
        f"At least half of test functions should have docstrings ({funcs_with_docs}/{total_test_funcs})"


def test_plan_functions_exist_in_stubs(test_plan, test_stubs_source):
    """All functions listed in test_plan.json must exist in test_stubs.py."""
    tree = ast.parse(test_stubs_source)
    defined_funcs = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    for case in test_plan.get("test_cases", []):
        for func_name in case.get("test_functions", []):
            assert func_name in defined_funcs, \
                f"Function '{func_name}' from test plan not found in test_stubs.py"


def test_minimum_total_test_functions(test_plan):
    """At least 16 test functions total across all requirements."""
    total = sum(len(c.get("test_functions", [])) for c in test_plan.get("test_cases", []))
    assert total >= 16, f"Expected at least 16 total test functions, got {total}"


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
    path = workspace / "test_plan.json"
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
    path = workspace / "test_plan.json"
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
    path = workspace / "test_plan.json"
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

"""Verifier for file-010: Directory Tree Listing."""

from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    """Resolve the workspace path from the --workspace CLI flag."""
    return Path(request.config.getoption("--workspace"))


@pytest.fixture
def tree_text(workspace):
    """Read and return the generated tree.txt contents."""
    path = workspace / "tree.txt"
    assert path.exists(), "tree.txt not found in workspace"
    return path.read_text().strip()


def test_output_file_exists(workspace):
    """tree.txt must exist in the workspace."""
    assert (workspace / "tree.txt").exists()


def test_root_directory_listed(tree_text):
    """The root project/ directory should appear at the top."""
    lines = tree_text.splitlines()
    assert "project" in lines[0].lower(), "First line should reference 'project'"


def test_all_directories_listed(tree_text):
    """All directories must appear in the tree."""
    expected_dirs = ["src", "tests", "docs", "config", "utils", "models", "api"]
    for d in expected_dirs:
        assert d in tree_text, f"Directory '{d}' not found in tree"


def test_all_files_listed(tree_text):
    """All files must appear in the tree."""
    expected_files = [
        "README.md", "package.json", "main.py", "app.py",
        "helpers.py", "user.py", "product.py",
        "test_main.py", "test_user.py", "index.md",
        "endpoints.md", "settings.yaml",
    ]
    for f in expected_files:
        assert f in tree_text, f"File '{f}' not found in tree"


def test_correct_indentation(tree_text):
    """Nested items must have deeper indentation than parents."""
    lines = tree_text.splitlines()
    # Find a nested file and check it has more leading spaces than its parent dir
    found_nested = False
    for i, line in enumerate(lines):
        if "helpers.py" in line:
            indent = len(line) - len(line.lstrip())
            # helpers.py is in src/utils/, should be at depth 3 (12 spaces)
            assert indent >= 8, (
                f"helpers.py should be indented at least 8 spaces, got {indent}"
            )
            found_nested = True
            break
    assert found_nested, "Could not find helpers.py to verify indentation"


def test_dir_and_file_prefixes(tree_text):
    """Entries should have [DIR] or [FILE] prefixes."""
    lines = tree_text.splitlines()
    # Skip the root line
    for line in lines[1:]:
        stripped = line.strip()
        if stripped:
            assert stripped.startswith("[DIR]") or stripped.startswith("[FILE]"), (
                f"Line missing [DIR]/[FILE] prefix: '{stripped}'"
            )


def test_directories_before_files(tree_text):
    """At each level, directories should appear before files."""
    lines = tree_text.splitlines()
    # Check the items directly under project/ (indent level 4)
    top_level = [l for l in lines[1:] if l.startswith("    ") and not l.startswith("        ")]
    if top_level:
        last_dir_idx = -1
        first_file_idx = len(top_level)
        for i, line in enumerate(top_level):
            stripped = line.strip()
            if stripped.startswith("[DIR]"):
                last_dir_idx = i
            elif stripped.startswith("[FILE]") and i < first_file_idx:
                first_file_idx = i
        if last_dir_idx >= 0 and first_file_idx < len(top_level):
            assert last_dir_idx < first_file_idx, (
                "Directories should be listed before files at each level"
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

@pytest.mark.weight(2)
def test_no_empty_critical_fields(workspace):
    """JSON output must not have empty-string or null values in top-level fields."""
    import json
    path = workspace / "package.json"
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
    path = workspace / "package.json"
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
    path = workspace / "package.json"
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

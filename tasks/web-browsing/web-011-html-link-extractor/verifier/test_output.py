"""Verifier for web-011: Extract Links from HTML Page."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    return request.config.getoption("--workspace")


@pytest.fixture
def links(workspace):
    path = Path(workspace) / "links.json"
    assert path.exists(), "links.json not found in workspace"
    return json.loads(path.read_text())


def test_output_file_exists(workspace):
    assert (Path(workspace) / "links.json").exists()


def test_is_list(links):
    assert isinstance(links, list)


def test_link_count(links):
    assert len(links) == 15, f"Expected 15 links, got {len(links)}"


def test_link_structure(links):
    for link in links:
        assert "url" in link, "Each link must have 'url'"
        assert "text" in link, "Each link must have 'text'"
        assert "type" in link, "Each link must have 'type'"


def test_link_types_valid(links):
    valid_types = {"internal", "external", "anchor"}
    for link in links:
        assert link["type"] in valid_types, f"Invalid type: {link['type']}"


def test_internal_links(links):
    internal = [l for l in links if l["type"] == "internal"]
    assert len(internal) == 7, f"Expected 7 internal links, got {len(internal)}"
    internal_urls = {l["url"] for l in internal}
    assert "/" in internal_urls
    assert "/about" in internal_urls
    assert "/products" in internal_urls
    assert "/contact" in internal_urls
    assert "/blog" in internal_urls
    assert "/faq" in internal_urls
    assert "mailto:info@example.com" in internal_urls


def test_external_links(links):
    external = [l for l in links if l["type"] == "external"]
    assert len(external) == 5, f"Expected 5 external links, got {len(external)}"
    external_urls = {l["url"] for l in external}
    assert "https://www.example.com" in external_urls
    assert "https://docs.python.org/3/" in external_urls
    assert "https://news.ycombinator.com" in external_urls
    assert "https://github.com/example/repo" in external_urls
    assert "https://twitter.com/example" in external_urls


def test_anchor_links(links):
    anchors = [l for l in links if l["type"] == "anchor"]
    assert len(anchors) == 3, f"Expected 3 anchor links, got {len(anchors)}"
    anchor_urls = {l["url"] for l in anchors}
    assert "#top" in anchor_urls
    assert "#footer" in anchor_urls
    assert "#contact-section" in anchor_urls


def test_mailto_is_internal(links):
    """mailto: links don't contain :// so they should be classified as internal."""
    mailto = [l for l in links if "mailto:" in l["url"]]
    assert len(mailto) == 1
    assert mailto[0]["type"] == "internal"


def test_link_text_not_empty(links):
    for link in links:
        assert link["text"].strip() != "", f"Link text should not be empty for {link['url']}"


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
    path = workspace / "links.json"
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
    path = workspace / "links.json"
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
    path = workspace / "links.json"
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

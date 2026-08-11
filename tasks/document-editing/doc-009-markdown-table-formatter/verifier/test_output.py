"""Verifier for doc-009: Markdown Table Formatter."""

import re
from pathlib import Path

import pytest


@pytest.fixture
def workspace(request):
    """Resolve the workspace path from the --workspace CLI flag."""
    return Path(request.config.getoption("--workspace"))


@pytest.fixture
def formatted_md(workspace):
    """Read and return the generated formatted.md contents."""
    path = workspace / "formatted.md"
    assert path.exists(), "formatted.md not found in workspace"
    return path.read_text().strip()


def test_output_file_exists(workspace):
    """formatted.md must exist in the workspace."""
    assert (workspace / "formatted.md").exists()


def _extract_tables(text):
    """Extract tables as list of list of rows, where each row is a list of cells."""
    lines = text.splitlines()
    tables = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("|") and "|" in line[1:]:
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            if len(table_lines) >= 3:
                tables.append(table_lines)
            continue
        i += 1
    return tables


def _parse_row(line):
    """Parse a table row into cells."""
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c for c in line.split("|")]


def test_three_tables_present(formatted_md):
    """There should be exactly 3 tables in the output."""
    tables = _extract_tables(formatted_md)
    assert len(tables) == 3, f"Expected 3 tables, got {len(tables)}"


def test_non_table_text_preserved(formatted_md):
    """Non-table headings and paragraphs must be preserved."""
    assert "# Quarterly Sales Report" in formatted_md
    assert "## Regional Revenue" in formatted_md
    assert "## Employee Performance Metrics" in formatted_md
    assert "## Product Inventory" in formatted_md
    assert "Regional revenue shows strong growth" in formatted_md
    assert "All inventory values are current" in formatted_md


def test_consistent_column_widths(formatted_md):
    """Each column in a table must have the same width across all rows."""
    tables = _extract_tables(formatted_md)
    for table in tables:
        rows_cells = [_parse_row(line) for line in table]
        num_cols = len(rows_cells[0])
        for col_idx in range(num_cols):
            widths = set()
            for row in rows_cells:
                if col_idx < len(row):
                    widths.add(len(row[col_idx]))
            assert len(widths) == 1, (
                f"Column {col_idx} has inconsistent widths: {widths}"
            )


def test_cells_have_padding(formatted_md):
    """Each cell must have at least one space on each side of content."""
    tables = _extract_tables(formatted_md)
    for table in tables:
        for line_idx, line in enumerate(table):
            if line_idx == 1:
                continue  # skip separator
            cells = _parse_row(line)
            for cell in cells:
                if cell.strip():
                    assert cell.startswith(" "), f"Cell missing leading space: '{cell}'"
                    assert cell.endswith(" "), f"Cell missing trailing space: '{cell}'"


def test_numeric_columns_right_aligned(formatted_md):
    """Numeric columns should use right-alignment markers in separator row."""
    tables = _extract_tables(formatted_md)

    # Table 1: Regional Revenue - columns Q1/Q2/Q3 Revenue and Growth Rate are numeric
    table1 = tables[0]
    sep1 = _parse_row(table1[1])
    # Region is text (index 0), rest are numeric (indices 1-4)
    for idx in [1, 2, 3, 4]:
        cell = sep1[idx].strip()
        assert cell.endswith(":"), (
            f"Table 1 col {idx} separator should end with ':' for right-align, got '{cell}'"
        )
    # Region should NOT be right-aligned
    assert not sep1[0].strip().endswith(":"), "Region column should not be right-aligned"

    # Table 2: Employee Performance - Tasks Completed, Avg Score, Hours Logged are numeric
    table2 = tables[1]
    sep2 = _parse_row(table2[1])
    for idx in [2, 3, 4]:
        cell = sep2[idx].strip()
        assert cell.endswith(":"), (
            f"Table 2 col {idx} separator should end with ':' for right-align, got '{cell}'"
        )
    # Name and Department are text
    for idx in [0, 1]:
        assert not sep2[idx].strip().endswith(":"), (
            f"Table 2 col {idx} should not be right-aligned"
        )

    # Table 3: Product Inventory - Stock, Unit Price, Total Value are numeric
    table3 = tables[2]
    sep3 = _parse_row(table3[1])
    for idx in [3, 4, 5]:
        cell = sep3[idx].strip()
        assert cell.endswith(":"), (
            f"Table 3 col {idx} separator should end with ':' for right-align, got '{cell}'"
        )
    # SKU, Product Name, Category are text
    for idx in [0, 1, 2]:
        assert not sep3[idx].strip().endswith(":"), (
            f"Table 3 col {idx} should not be right-aligned"
        )


def test_all_data_present(formatted_md):
    """All original data values must be present."""
    # Regional data
    assert "North America" in formatted_md
    assert "1520000" in formatted_md
    assert "12.5" in formatted_md
    assert "Latin America" in formatted_md
    assert "Asia Pacific" in formatted_md
    assert "Middle East" in formatted_md

    # Employee data
    assert "Sarah Chen" in formatted_md
    assert "Marcus Johnson" in formatted_md
    assert "Aisha Patel" in formatted_md
    assert "Fatima Al-Hassan" in formatted_md
    assert "92.5" in formatted_md
    assert "95.1" in formatted_md

    # Product data
    assert "Premium Widget" in formatted_md
    assert "WDG-001" in formatted_md
    assert "37485.00" in formatted_md
    assert "Universal Adapter" in formatted_md
    assert "Travel Adapter" in formatted_md


def test_separator_row_format(formatted_md):
    """Separator rows must use dashes filling the column width."""
    tables = _extract_tables(formatted_md)
    for table in tables:
        sep_cells = _parse_row(table[1])
        for cell in sep_cells:
            stripped = cell.strip()
            assert re.match(r'^-+:?$', stripped), (
                f"Invalid separator cell: '{stripped}'"
            )


def test_correct_row_counts(formatted_md):
    """Each table must have the correct number of rows."""
    tables = _extract_tables(formatted_md)

    # Table 1: header + sep + 5 data = 7
    assert len(tables[0]) == 7, f"Table 1: expected 7 rows, got {len(tables[0])}"

    # Table 2: header + sep + 8 data = 10
    assert len(tables[1]) == 10, f"Table 2: expected 10 rows, got {len(tables[1])}"

    # Table 3: header + sep + 8 data = 10
    assert len(tables[2]) == 10, f"Table 3: expected 10 rows, got {len(tables[2])}"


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

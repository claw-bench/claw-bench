"""Auto-generated verifier — needs manual review.

NOTE: This task's instruction and verifier are auto-generated stubs pending
real authoring. The fixture below previously bound to pytest's ``tmp_path``
(an always-empty directory), which made the task unpassable regardless of the
agent's output. It now resolves the real workspace via ``--workspace`` (the
harness contract) so the existing check grades actual output.
"""
import os
import pytest
from pathlib import Path


@pytest.fixture
def workspace(request):
    ws = request.config.getoption("--workspace")
    if ws:
        return Path(ws)
    return Path(os.environ.get("CLAW_WORKSPACE", os.environ.get("WORKSPACE", "workspace")))


@pytest.mark.weight(3)
def test_output_exists(workspace):
    files = list(workspace.iterdir())
    assert len(files) > 0, "No output files found"

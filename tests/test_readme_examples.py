#!/usr/bin/env python3
"""test_readme_examples.py — execute the documented examples verbatim.

The README shows a Python API example and a CLI invocation. Documentation
that is never executed silently drifts from the code, so this test runs the
README's own code block against the test fixtures and checks that the
documented CLI works.

Run: pytest tests/test_readme_examples.py
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
README = ROOT / "README.md"


def _readme_python_block() -> str:
    """Return the first ```python fenced block in the README."""
    text = README.read_text(encoding="utf-8")
    start = text.find("```python")
    assert start != -1, "README has no ```python block"
    end = text.find("```", start + 3)
    assert end != -1, "README python block is not closed"
    return text[start + len("```python"):end]


def test_readme_api_example_runs(tmp_path, monkeypatch):
    """The README Python API example must execute exactly as written."""
    code = _readme_python_block()
    assert "from ligo_perception import" in code

    # The example expects "image.png" and "out/vir.json" in the CWD.
    shutil.copyfile(FIXTURES / "clean.png", tmp_path / "image.png")
    (tmp_path / "out").mkdir()
    monkeypatch.chdir(tmp_path)

    sys.path.insert(0, str(ROOT))
    try:
        from tools.vir_builder import build_vir

        vir = build_vir(
            layout_data={"file": "image.png", "file_id": "img_001",
                         "width": 200, "height": 200},
            pixel_data={"file": "image.png", "metrics": {}, "issues": []},
            asset_id="asset-001",
            project_profile="generic",
        )
        (tmp_path / "out" / "vir.json").write_text(
            json.dumps(vir, indent=2), encoding="utf-8")

        namespace: dict = {"__name__": "__readme_example__"}
        exec(compile(code, "README.md", "exec"), namespace)
    finally:
        sys.path.remove(str(ROOT))

    assert namespace["info"]["width"] == 200
    assert namespace["record"]["valid"] is True
    assert namespace["vir"]["asset_id"] == "asset-001"
    assert namespace["result"]["feature"] == "APAI"


def test_readme_cli_example_runs(tmp_path):
    """The documented CLI invocation must work and write an evidence file."""
    out = tmp_path / "evidence.json"
    proc = subprocess.run(
        [sys.executable, "-m", "ligo_perception.cli",
         str(FIXTURES / "clean.png"), "--json", str(out)],
        capture_output=True, text=True, timeout=180, cwd=str(ROOT),
    )
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["summary"]["targets"] == 1
    assert payload["results"][0]["status"] == "ok"


def test_readme_declares_current_version():
    """The README release banner must match the packaged version."""
    import ligo_perception

    text = README.read_text(encoding="utf-8")
    assert f"Current release: {ligo_perception.__version__}" in text, (
        "README release banner does not match ligo_perception.__version__"
    )


def test_readme_validation_counts_are_not_stale():
    """The README must not quote a previously published test count.

    The exact counts are verified by the release gate (a real pytest run),
    because hard-coding them here would make the test fail every time a
    test is added. What this guards against is the README reverting to an
    older, already-superseded number.
    """
    text = README.read_text(encoding="utf-8")
    stale = ["130 passed", "117 passed", "117 passed, 14 skipped",
             "116 passed", "115 passed"]
    for value in stale:
        assert value not in text, f"README still quotes the stale count {value!r}"
    assert "passed" in text, "README has no validation counts at all"

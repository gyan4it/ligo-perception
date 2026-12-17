#!/usr/bin/env python3
"""test_feature_fixes.py — regression tests for the v1.0.5 feature audit.

Each test pins one defect found by the v1.0.5 feature sweep:

1. tools/layout_check.py crashed when --profile was omitted (the exact
   command documented in tools/README.md).
2. tools/apai_bitmap.py run() terminated the host process via sys.exit().
3. tools/result_diff.py crashed with a raw AttributeError on a result file
   whose JSON shape was not a summary object, and exited the process.
4. The top-level tools/ copies of heading_sensor/link_sensor silently
   stopped reporting their count metrics, because the test suite only ever
   imported the tools/cv_sensors/ copies.
5. tools/capability_detector.py hardcoded browser capabilities as available
   and stamped a stale version into its report.
6. ligo_perception --profile was accepted but never loaded or validated.

Run: pytest tests/test_feature_fixes.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
TOOLS = ROOT / "tools"

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))

BROWSER_MARK = pytest.mark.skipif(
    os.environ.get("LIGEO_SKIP_BROWSER_TESTS") == "1",
    reason="browser self-check disabled by LIGEO_SKIP_BROWSER_TESTS",
)


# --- 1. layout_check CLI must work without --profile ---------------------
def test_layout_check_cli_does_not_crash_on_missing_profile(tmp_path):
    """The CLI must not fail on a missing --profile before any browser work.

    Browser-independent on purpose: the old code called ``load_profile(None)``
    before touching the browser, so this failed even on machines with no
    browser. The assertion therefore checks the error type, not the exit code.
    """
    out = tmp_path / "layout.json"
    proc = subprocess.run(
        [sys.executable, str(TOOLS / "layout_check.py"),
         str(FIXTURES / "a4.html"), "--json", str(out)],
        capture_output=True, text=True, timeout=300, cwd=str(ROOT),
    )
    combined = (proc.stdout or "") + (proc.stderr or "")
    assert "TypeError" not in combined, combined
    assert "profile file not found" not in combined, combined


@BROWSER_MARK
def test_layout_check_cli_runs_without_profile(tmp_path):
    out = tmp_path / "layout.json"
    proc = subprocess.run(
        [sys.executable, str(TOOLS / "layout_check.py"),
         str(FIXTURES / "a4.html"), "--json", str(out)],
        capture_output=True, text=True, timeout=300, cwd=str(ROOT),
    )
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    assert "TypeError" not in (proc.stderr or "")
    assert out.exists()


@BROWSER_MARK
def test_layout_check_cli_accepts_profile(tmp_path):
    out = tmp_path / "layout_profile.json"
    proc = subprocess.run(
        [sys.executable, str(TOOLS / "layout_check.py"),
         str(FIXTURES / "a4.html"),
         "--profile", str(ROOT / "profiles" / "B01.json"),
         "--json", str(out)],
        capture_output=True, text=True, timeout=300, cwd=str(ROOT),
    )
    assert proc.returncode == 0, (proc.stdout, proc.stderr)


# --- 2. apai_bitmap.run() must raise, not exit --------------------------
def test_apai_bitmap_run_raises_instead_of_exiting():
    import apai_bitmap

    with pytest.raises(ValueError):
        apai_bitmap.run()


def test_apai_bitmap_cli_reports_missing_vir():
    proc = subprocess.run(
        [sys.executable, str(TOOLS / "apai_bitmap.py")],
        capture_output=True, text=True, timeout=120, cwd=str(ROOT),
    )
    assert proc.returncode == 2
    assert "VIR evidence file required" in (proc.stdout + proc.stderr)


# --- 3. result_diff must validate the JSON shape ------------------------
def test_result_diff_rejects_non_object_json(tmp_path):
    import result_diff

    bad = tmp_path / "list.json"
    bad.write_text(json.dumps([{"file": "a.png", "issues": []}]), encoding="utf-8")
    with pytest.raises(ValueError):
        result_diff.load_result(bad)


def test_result_diff_missing_file_raises(tmp_path):
    import result_diff

    with pytest.raises(FileNotFoundError):
        result_diff.load_result(tmp_path / "nope.json")


def test_result_diff_accepts_summary_object(tmp_path):
    import batch_processor
    import result_diff

    rep = batch_processor.run([str(FIXTURES / "clean.png")])
    first = tmp_path / "one.json"
    second = tmp_path / "two.json"
    first.write_text(json.dumps(rep), encoding="utf-8")
    second.write_text(json.dumps(rep), encoding="utf-8")
    diff = result_diff.run(str(first), str(second))
    assert diff["files_changed"] == []
    assert diff["summary"]["total_files_1"] == 1


# --- 4. top-level sensor copies must report their counts ----------------
@BROWSER_MARK
def test_top_level_heading_sensor_reports_heading_count():
    from tools import heading_sensor as top_heading

    report, _ = top_heading.run([str(FIXTURES / "test_heading.html")])
    metrics = report[0]["metrics"]
    assert "heading_count" in metrics, "top-level heading_sensor lost heading_count"
    assert metrics["heading_count"] == metrics["total_headings"]
    assert metrics["heading_count"] > 0


@BROWSER_MARK
def test_top_level_link_sensor_reports_link_count():
    from tools import link_sensor as top_link

    report, _ = top_link.run([str(FIXTURES / "test_link.html")])
    metrics = report[0]["metrics"]
    assert "link_count" in metrics, "top-level link_sensor lost link_count"
    assert metrics["link_count"] == metrics["total_links"]
    assert metrics["link_count"] > 0


# --- 5. capability_detector must reflect the real environment ------------
def test_capability_detector_version_matches_package():
    import capability_detector
    import ligo_perception

    report = capability_detector.run()
    assert report["version"] == ligo_perception.__version__
    assert "environment" in report
    assert "browser" in report["environment"]


def test_capability_detector_does_not_hardcode_browser(monkeypatch):
    import cdp_runner
    import capability_detector

    monkeypatch.delenv("LIGEO_BROWSER", raising=False)
    monkeypatch.setattr(cdp_runner, "EDGE_CANDIDATES", ())

    report = capability_detector.run()
    renderer = [c for c in report["capabilities"] if c["id"].startswith("renderer_")]
    assert renderer, "no renderer capabilities found"
    assert not any(c["available"] for c in renderer), (
        "renderer capabilities must not be claimed available without a browser"
    )
    assert report["environment"]["browser"] is None


# --- 6. CLI --profile must be loaded and included ------------------------
def test_cli_profile_is_validated_and_included(tmp_path):
    from ligo_perception.cli import main

    out = tmp_path / "evidence.json"
    rc = main([str(FIXTURES / "clean.png"),
               "--profile", str(ROOT / "profiles" / "B01.json"),
               "--json", str(out)])
    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["profile"]["profile_id"] == "B01"
    assert payload["profile"]["page_size"]["name"] == "A4"


def test_cli_without_profile_is_null(tmp_path):
    from ligo_perception.cli import main

    out = tmp_path / "evidence.json"
    assert main([str(FIXTURES / "clean.png"), "--json", str(out)]) == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["profile"] is None


def test_cli_rejects_invalid_profile(tmp_path):
    from ligo_perception.cli import main

    rc = main([str(FIXTURES / "clean.png"),
               "--profile", str(ROOT / "profiles" / "does_not_exist.json")])
    assert rc == 2

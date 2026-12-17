#!/usr/bin/env python3
"""test_cdp_cleanup.py — the browser session must not leave orphans.

Regression: `CDPRunner.stop()` used `Popen.terminate()`, which on Windows
kills only the root browser process. The gpu/renderer/utility children it
spawned survived as orphans, keeping RAM and locking their profile files —
47 such processes were found on this machine after a test run, holding
~1.6 GB.

This test starts a real browser session and asserts that no msedge/edge
process referencing the runner's profile directory is left alive.

Run: pytest tests/test_cdp_cleanup.py -q
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

pytestmark = pytest.mark.skipif(
    os.environ.get("LIGEO_SKIP_BROWSER_TESTS") == "1",
    reason="browser self-check disabled by LIGEO_SKIP_BROWSER_TESTS",
)

from cdp_runner import CDPRunner  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _child_processes_for(port: int):
    """Return the pids of browser processes bound to this runner's profile."""
    profile = str(ROOT / "tools" / f"edge-profile-{port}").lower()
    script = (
        "Get-CimInstance Win32_Process -Filter "
        "\"Name='msedge.exe' OR Name='chrome.exe'\" | "
        "ForEach-Object { \"$($_.ProcessId)|$($_.CommandLine)\" }"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True, text=True, timeout=120,
        ).stdout
    except Exception:
        return []
    pids = []
    for line in out.splitlines():
        line = line.strip()
        if "|" not in line:
            continue
        pid_text, _, command = line.partition("|")
        if profile in command.lower():
            try:
                pids.append(int(pid_text.strip()))
            except ValueError:
                continue
    return pids


def test_browser_session_leaves_no_orphans():
    """After a session ends, no browser process for that port may survive."""
    port = 9442
    profile = ROOT / "tools" / f"edge-profile-{port}"
    runner = CDPRunner(port=port, headless=True)
    try:
        with runner:
            runner.goto((FIXTURES / "clean.html").resolve().as_uri())
            during = _child_processes_for(port)
            assert during, "expected the browser to be running during the session"
        time.sleep(3)
        after = _child_processes_for(port)
        assert not after, (
            "browser processes leaked after the session ended: "
            f"{after} (profile {port})"
        )
    finally:
        # the test owns this profile directory: do not leave junk behind
        import shutil

        shutil.rmtree(profile, ignore_errors=True)

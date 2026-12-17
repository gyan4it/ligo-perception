#!/usr/bin/env python3
"""test_module_parity.py — guard against drift between tools/ and tools/cv_sensors/.

The package ships two copies of every sensor module: ``tools/<name>.py`` and
``tools/cv_sensors/<name>.py``. Historically the two copies drifted apart
(the top-level heading/link sensors silently stopped reporting their count
metrics) because the test suite only imported one of the two directories.

This test fails if the copies are not byte-identical, so any future edit must
be applied to both copies or the build fails.

Run: pytest tests/test_module_parity.py
"""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
CV_TOOLS = TOOLS / "cv_sensors"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _module_names(directory: Path) -> set[str]:
    if not directory.is_dir():
        return set()
    return {p.name for p in directory.glob("*.py") if p.name != "__init__.py"}


def test_cv_sensors_directory_exists():
    assert CV_TOOLS.is_dir(), "tools/cv_sensors/ is missing"


def test_no_unmatched_cv_sensors_modules():
    """Every cv_sensors module must have a top-level counterpart.

    tools/cv_sensors/ is a copy of part of tools/, so a cv_sensors module
    without a tools/ counterpart means a module was added to only one place.
    Top-level modules that have no cv_sensors counterpart are fine — those
    are the unique tools (cv_core, identify, layout_check, ...).
    """
    top = _module_names(TOOLS)
    cv = _module_names(CV_TOOLS)
    unmatched = sorted(cv - top)
    assert not unmatched, (
        "tools/cv_sensors/ modules with no tools/ counterpart: "
        f"{unmatched}. Add the matching tools/<name>.py copy."
    )


def test_duplicated_modules_are_byte_identical():
    """The two copies of each duplicated module must be identical."""
    top = _module_names(TOOLS)
    cv = _module_names(CV_TOOLS)
    drifted = []
    for name in sorted(top & cv):
        a = TOOLS / name
        b = CV_TOOLS / name
        if _digest(a) != _digest(b):
            drifted.append(name)
    assert not drifted, (
        "duplicated modules that drifted apart (apply the same change to both "
        f"copies): {drifted}"
    )

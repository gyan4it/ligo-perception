"""version.py — single source of truth for the tool version string.

Tools that stamp a version into their evidence read it from here so the
string can never drift from the packaged version.

  python -m version
"""
from __future__ import annotations

import re
from pathlib import Path


def package_version() -> str:
    """Return the package version.

    Prefers the installed distribution; falls back to reading
    ``ligo_perception/__init__.py`` from the source tree, so the value is
    correct both from a checkout and from an installed wheel.
    """
    try:
        from ligo_perception import __version__
        return str(__version__)
    except Exception:
        pass
    init = Path(__file__).resolve().parent.parent / "ligo_perception" / "__init__.py"
    try:
        text = init.read_text(encoding="utf-8")
    except OSError:
        return "unknown"
    m = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', text, re.M)
    return m.group(1) if m else "unknown"


if __name__ == "__main__":
    print(package_version())

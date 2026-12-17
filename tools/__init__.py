"""LiGeo Perception tools: deterministic sensors and renderer probes.

The historical scripts in this folder use flat imports such as
``from cv_core import load_image``. Keep those working both when the folder is
run directly and when the project is installed as a package.
"""

import sys
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

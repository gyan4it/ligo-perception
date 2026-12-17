"""LiGeo Perception: text-only geometric evidence for rendered visual output."""

from tools.cv_core import load_and_validate, load_image
from tools.color_sensor import analyze_color
from tools.pixel_check import analyze_pixels

__version__ = "1.0.6"
__all__ = [
    "__version__",
    "analyze_color",
    "analyze_pixels",
    "load_and_validate",
    "load_image",
]

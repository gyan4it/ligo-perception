"""LiGeo Perception: text-only geometric evidence for rendered visual output."""

from tools.cv_core import load_and_validate, load_image
from tools.color_sensor import analyze_color
from tools.pixel_check import analyze_pixels

__version__ = "1.0.3"
__all__ = [
    "load_image",
    "load_and_validate",
    "analyze_color",
    "analyze_pixels",
    "__version__",
]

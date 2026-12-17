#!/usr/bin/env python3
"""capability_detector — report LiGeo global skill capabilities.

Shows which capabilities are available across renderer, bitmap, OCR, and
vision paths. Used to verify deployment and prevent overclaiming.

  python tools/capability_detector.py
  python tools/capability_detector.py --json out.json

Exit code 0 = report generated (not a pass/fail gate).
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile_loader
from profile_loader import load_profile

try:
    import importlib.util
    PILLOTEST = importlib.util.find_spec("PIL") is not None
    NUMPYTEST = importlib.util.find_spec("numpy") is not None
    PYTESSERACTTEST = importlib.util.find_spec("pytesseract") is not None
    REQUESTSTEST = importlib.util.find_spec("requests") is not None
except Exception:
    PILLOTEST = NUMPYTEST = PYTESSERACTTEST = REQUESTSTEST = False


# --- Check Tesseract binary ---
def _tesseract_path() -> str | None:
    import shutil
    return shutil.which("tesseract")


def _check_tesseract_binary() -> bool:
    return _tesseract_path() is not None


# --- Detect Edge/Chrome ---
def _detect_browser() -> str | None:
    """Return the browser executable path, or None when no browser is found."""
    try:
        from cdp_runner import find_browser
        return find_browser()
    except Exception:
        return None


# --- Detect axe-core ---
def _detect_axe() -> str | None:
    """Return the axe-core JS path, or None when it is not installed."""
    try:
        from a11y_check import find_axe
        return find_axe()
    except Exception:
        return None


# --- Package version ---
def _package_version() -> str:
    """Read the installed package version, falling back to the source tree."""
    try:
        from version import package_version
        return package_version()
    except Exception:
        return "unknown"


# --- Capability definitions ---
# "requires" names the detected dependency that gates the capability.
# Availability is resolved per run from the real environment, never assumed.
CAPABILITIES = [
    {
        "id": "renderer_html",
        "name": "HTML rendering inspection (CDP)",
        "category": "renderer",
        "requires": "browser",
        "component": "tools/cdp_runner.py, probes/layout_probe.js",
        "description": "Headless browser CDP inspection of HTML pages — geometry, overflow, overlap, images",
        "limitations": "Requires Edge/Chrome browser; text-only AI cannot see pixels",
    },
    {
        "id": "renderer_svg",
        "name": "SVG rendering inspection",
        "category": "renderer",
        "requires": "browser",
        "component": "probes/svg_probe.js",
        "description": "SVG artwork inspection — out-of-canvas, text collisions",
        "limitations": "Standalone SVG files; inline SVG partially supported",
    },
    {
        "id": "renderer_print",
        "name": "Print/PDF verification",
        "category": "renderer",
        "requires": "browser",
        "component": "tools/print_check.py",
        "description": "printToPDF page count and page-box verification",
        "limitations": "Requires Edge/Chrome; margin verification stub only",
    },
    {
        "id": "renderer_accessibility",
        "name": "Accessibility checking (axe-core)",
        "category": "renderer",
        "requires": "axe",
        "component": "tools/a11y_check.py",
        "description": "WCAG compliance via axe-core",
        "limitations": "Requires axe-core npm package; reports NOT_RUN if missing",
    },
    {
        "id": "bitmap_ingestion",
        "name": "PNG/JPEG bitmap ingestion",
        "category": "bitmap",
        "requires": "pillow",
        "component": "tools/bitmap_check.py",
        "description": "Image loader with validation, metadata extraction, decompression bomb guard",
        "limitations": "Requires Pillow; no pixel semantics without further analysis",
    },
    {
        "id": "pixel_analysis",
        "name": "Deterministic pixel analysis",
        "category": "bitmap",
        "requires": "pillow_numpy",
        "component": "tools/pixel_check.py",
        "description": "Dimensions, palette, histogram, luminance, contrast, edges, sharpness, regions, alpha",
        "limitations": "All metrics are DETECTED measurements; no semantic interpretation",
    },
    {
        "id": "ocr",
        "name": "Optical Character Recognition",
        "category": "ocr",
        "requires": "ocr",
        "component": "tools/ocr_adapter.py",
        "description": "Text extraction with bounding boxes and confidence via Tesseract",
        "limitations": "OCR is not ground truth; accuracy degrades with low resolution, stylized fonts",
    },
    {
        "id": "vision_semantic",
        "name": "Semantic vision (VLM)",
        "category": "vision",
        "requires": "vlm",
        "component": "tools/vision_adapter.py",
        "description": "Image captioning, VQA, object detection via pluggable VLM adapter",
        "limitations": "Requires separate VLM/runtime — text-only model cannot perform semantic vision",
    },
    {
        "id": "vir_schema",
        "name": "Visual Intermediate Representation schema",
        "category": "infrastructure",
        "requires": None,
        "component": "tools/vir_builder.py",
        "description": "Shared evidence schema across renderer and bitmap paths",
        "limitations": "Schema version 1.0.0; DERIVED tier not yet auto-generated",
    },
    {
        "id": "apai_bitmap",
        "name": "APAI bitmap integration",
        "category": "infrastructure",
        "requires": None,
        "component": "tools/apai_bitmap.py",
        "description": "Rubric-based art/illustration evaluation consuming bitmap evidence",
        "limitations": "Scores are heuristics; semantic vision criteria require separate VLM",
    },
]


def detect_environment() -> dict:
    """Inspect the current environment for the optional dependencies."""
    return {
        "browser": _detect_browser(),
        "axe_core": _detect_axe(),
        "tesseract": _tesseract_path(),
    }


def resolve_capabilities(environment: dict) -> list:
    """Return the capability list with availability resolved from the environment."""
    resolved = []
    for cap in CAPABILITIES:
        entry = dict(cap)
        requires = entry.pop("requires", None)
        if requires == "browser":
            entry["available"] = environment.get("browser") is not None
        elif requires == "axe":
            entry["available"] = environment.get("axe_core") is not None
        elif requires == "pillow":
            entry["available"] = PILLOTEST
        elif requires == "pillow_numpy":
            entry["available"] = PILLOTEST and NUMPYTEST
        elif requires == "ocr":
            entry["available"] = PYTESSERACTTEST and environment.get("tesseract") is not None
        elif requires == "vlm":
            entry["available"] = False
        else:
            entry["available"] = True
        resolved.append(entry)
    return resolved


def run(json_path: str | None = None,
        profile: dict | None = None):
    """Build capability report."""
    environment = detect_environment()
    capabilities = resolve_capabilities(environment)

    report = {
        "skill": "ligo-perception",
        "version": _package_version(),
        "ai_model": "text-only",
        "vision_limitation": "Text-only model cannot perform semantic vision — separate VLM required for captioning, VQA and object detection",
        "capabilities": capabilities,
        "summary": {
            "total": len(capabilities),
            "available": sum(1 for c in capabilities if c["available"]),
            "unavailable": sum(1 for c in capabilities if not c["available"]),
        },
        "environment": environment,
        "evidence_tier_note": "Capability availability is DETECTED from environment inspection",
        "profile": {
            "profile_id": profile_loader.profile_id(profile) if profile else None,
            "profile_name": profile_loader.profile_name(profile) if profile else None,
            "project": profile_loader.profile_project(profile) if profile else None,
        } if profile else None,
    }

    if json_path:
        Path(json_path).parent.mkdir(parents=True, exist_ok=True)
        Path(json_path).write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="write capability report to this file")
    ap.add_argument("--profile", help="project profile JSON file")
    a = ap.parse_args()

    profile = load_profile(a.profile) if a.profile else None

    report = run(json_path=a.json, profile=profile)

    print(f"LiGeo Global Skill Capability Report v{report['version']}")
    print(f"AI Model: {report['ai_model']}")
    print("Vision Limitation: Text-only model cannot perform semantic vision - separate VLM required for captioning, VQA and object detection")
    print()
    print(f"Capabilities: {report['summary']['available']}/{report['summary']['total']} available")
    env = report["environment"]
    print(f"Detected browser: {env['browser'] or 'none'}")
    print(f"Detected axe-core: {env['axe_core'] or 'none'}")
    print(f"Detected tesseract: {env['tesseract'] or 'none'}")
    print()
    for cap in report["capabilities"]:
        status = "[OK]" if cap["available"] else "[--]"
        print(f"  {status} {cap['id']} — {cap['name']} ({cap['category']})")
        if not cap["available"]:
            print(f"         Limitation: {cap['limitations']}")

    if a.json:
        print(f"\nreport written: {a.json}")
    sys.exit(0)


if __name__ == "__main__":
    main()

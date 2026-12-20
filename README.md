# LiGeo Perception System — Global Vision Skill

**Current release: 1.0.7** · [Changelog](CHANGELOG.md) · [Releases](https://github.com/gyan4it/ligo-perception/releases)

## Overview

**LiGeo-Perception** is a **text-only AI vision engine**. It gives language models that have no image input a trustworthy way to reason about rendered visual output (HTML, SVG, print/PDF, PNG/JPEG) without ever seeing or receiving pixels.

The browser renderer acts as a deterministic query engine — it knows ground-truth geometry, colours, fonts and load state. LiGeo makes the renderer narrate its own geometry over the DevTools Protocol, converts that narration into a typed evidence contract, and lets the reasoning model work with structured facts.

What this means in practice:

- **Ground truth comes from measurement**, not from a model guessing at a picture.
- **Every finding carries a tier and a confidence band**, so a hypothesis is never presented as a fact.
- **No pixels are sent to a language model.** Bitmap analysis is deterministic metric extraction only.

## Install

Python **3.9+** is required.

```bash
git clone https://github.com/gyan4it/ligo-perception.git
cd ligo-perception
pip install -e .

# Optional capabilities
pip install -e ".[browser]"   # Chrome/Edge CDP probes (websocket-client)
pip install -e ".[cv]"        # OpenCV sensors
pip install -e ".[pdf]"       # PDF text adapter (PyMuPDF)
pip install -e ".[all]"       # everything above
```

Core dependencies: `Pillow>=9.0.0`, `numpy>=1.24.0`.
OCR needs the `pytesseract` Python package (installed by `.[pdf]` / `.[all]`) and a Tesseract binary on `PATH`; the adapter degrades honestly when either is absent.

## Command line

Both `ligo` and `ligo-perception` entry points are installed.

```bash
# Analyse one image
ligo image.png

# Write full JSON evidence
ligo image.png --json out/evidence.json

# Analyse every supported image under a directory
ligo images/ --json out/batch.json

# Attach a project profile to the evidence record
ligo image.png --profile profiles/generic.json --json out/evidence.json
```

| Argument | Meaning |
|---|---|
| `targets` | One or more image files or directories. Directories are scanned recursively. |
| `--json PATH` | Write the evidence envelope to `PATH` (parent directories are created). |
| `--profile PATH` | Load and validate the named project profile; its resolved metadata is included in the evidence output. An invalid profile exits `2`. |

Supported image suffixes: `.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`, `.tif`, `.tiff`.
The CLI exits `0` when every target succeeds and `1` if any target failed; per-file errors are recorded in the evidence rather than aborting the batch.

### CLI evidence envelope

```json
{
  "profile": {
    "source": "profiles/generic.json",
    "profile_id": "generic",
    "profile_name": "Generic Document Profile",
    "project": "generic",
    "page_size": { "width_cm": 21.0, "height_cm": 29.7, "name": "A4" }
  },
  "results": [
    {
      "file": "image.png",
      "status": "ok",
      "artifact": {
        "width": 1920,
        "height": 1080,
        "format": "PNG",
        "valid": true,
        "issues": []
      }
    }
  ],
  "summary": { "targets": 1, "ok": 1, "errors": 0 }
}
```

Without `--profile`, the `profile` key is `null`.

## Python API

The package exports a small, stable surface:

```python
from pathlib import Path

from ligo_perception import (
    __version__,
    analyze_color,
    analyze_pixels,
    load_and_validate,
    load_image,
)
from tools.ocr_adapter import analyze_ocr
from tools.vir_builder import build_vir
from tools.apai_bitmap import run as apai_run

img_path = Path("image.png")

# Load and validate an image (context-managed; the PIL object is only valid inside)
with load_image(img_path) as loaded:
    info = loaded.to_info_dict()

# Metadata only, no image held in memory
record, issues = load_and_validate(img_path)

# Deterministic sensors
metrics = analyze_pixels(img_path)
color = analyze_color(img_path)
ocr = analyze_ocr(img_path)          # returns availability status if Tesseract is absent

# Build a Verification/Interpretation Record from evidence dictionaries
vir = build_vir(
    layout_data={"file": str(img_path), "file_id": "img_001",
                 "width": 1920, "height": 1080},
    pixel_data={"file": str(img_path), "metrics": metrics, "issues": []},
    ocr_data={"file": str(img_path), "ocr": ocr, "issues": []},
    asset_id="asset-001",
    project_profile="generic",
)

# Rubric-based assessment of a VIR written to disk
result = apai_run(vir_path=Path("out/vir.json"), rubric_arg="default")
```

`tools.vir_builder` also exposes `run(...)`, which accepts **file paths** to pre-built
evidence JSON files and can write the VIR to disk with `out=...`.

## Evidence tiers

| Tier | Meaning | Usage |
|---|---|---|
| **DETECTED** | Direct measurement from renderer, pixel or OCR | Ground truth |
| **DERIVED** | Arithmetic on evidence | Re-measure after edits |
| **INTERPRETED** | Model hypothesis — human verification required | Never a factual claim |

## Confidence bands

| Range | Band | How to use |
|---|---|---|
| 0.90–1.00 | HIGH | Act on it directly |
| 0.70–0.89 | MEDIUM | Act with quick confirmation |
| 0.50–0.69 | LOW | Mention; corroborate before acting |
| 0.00–0.49 | UNCERTAIN | Do not state as fact |

## Project profiles

Profiles declare per-project page expectations and rubric selection. Bundled profiles: `profiles/generic.json`, `profiles/B01.json`.

```json
{
  "profile_schema_version": "1.0.0",
  "profile_id": "generic",
  "profile_name": "Generic Document Profile",
  "page": {
    "size": { "width_cm": 21.0, "height_cm": 29.7, "name": "A4" },
    "orientation": "portrait",
    "margins": { "top": "1.15cm", "right": "1.15cm",
                 "bottom": "1.15cm", "left": "1.15cm" },
    "margin_tolerance_mm": 0.5
  },
  "checks": { "layout": true, "print": true, "margin": true,
              "accessibility": true },
  "rubric": { "rubric_id": "APAI-ILLUSTRATION-001", "rubric_version": "1.0.0" },
  "gates": { "l3_requires_human_review": true }
}
```

## Critical limitation

This is a **text-only** vision system. It cannot read images directly and it cannot perform semantic vision (object recognition, scene understanding, aesthetic judgment) without a separate VLM. It works with renderer-accessible content via CDP and with bitmap images via deterministic pixel analysis. A remote VLM endpoint or local VLM library can be wired through `tools/vision_adapter.py`; that is a separate, explicitly configured capability.

## Repository layout

```text
ligo-perception/
├── ligo_perception/       # installed package: __init__.py, cli.py
├── tools/                 # production tools and CV sensors
│   ├── cdp_runner.py      # optional CDP transport (websocket-client)
│   ├── cv_core.py         # image loading and validation
│   ├── layout_check.py    # geometry probes over files/directories
│   ├── a11y_check.py      # WCAG + keyboard focus probe
│   ├── print_check.py     # printToPDF page-size assertions
│   ├── pdf_check.py       # PDF pages/paper size
│   ├── bitmap_check.py    # PNG/JPEG loader + validation
│   ├── pixel_check.py     # deterministic pixel metrics
│   ├── ocr_adapter.py     # Tesseract OCR adapter
│   ├── vision_adapter.py  # pluggable VLM interface
│   ├── vir_builder.py     # evidence → VIR
│   ├── apai_bitmap.py     # rubric-based assessment
│   ├── profile_loader.py  # shared profile loading
│   └── cv_sensors/        # colour, edge, geometry, font, region, ... sensors
├── probes/                # JavaScript probes used over CDP
├── profiles/              # bundled project profiles
├── tests/                 # pytest suite and fixtures
├── docs/                  # architecture, evidence schema, flowcharts, playbook
├── setup.py               # package metadata and extras
├── pyproject.toml         # build + pytest configuration
└── CHANGELOG.md           # release history
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/EVIDENCE-SCHEMA.md](docs/EVIDENCE-SCHEMA.md), [docs/INTEGRATION.md](docs/INTEGRATION.md) and [tools/README.md](tools/README.md) for deeper detail.

## Validation

```bash
pip install -e ".[all]"
pytest -q
```

With a debuggable browser available, this reports **153 passed** (plus one harmless PyMuPDF deprecation warning). CI sets `LIGEO_SKIP_BROWSER_TESTS=1` because hosted runners have no attachable browser, so CI reports **135 passed, 19 skipped** (18 browser-dependent tests plus the module-level skip of the browser self-check script).

## License

MIT — see [LICENSE](LICENSE).

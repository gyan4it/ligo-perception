"""Command-line entry point for LiGeo Perception.

The CLI reports deterministic image metadata only. It never sends pixels to
a model and never invents a perception result.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools.cv_core import load_image
from tools.profile_loader import (
    load_profile,
    profile_id,
    profile_name,
    profile_page_size,
    profile_project,
)

IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")


def collect_targets(targets: list[str]) -> list[Path]:
    """Expand files/directories into a de-duplicated list of image paths."""
    found: list[Path] = []
    for raw in targets:
        path = Path(raw)
        if path.is_dir():
            found.extend(sorted(p for p in path.rglob("*") if p.suffix.lower() in IMAGE_SUFFIXES))
        elif path.exists():
            found.append(path)
        else:
            print(f"WARNING: not found: {path}")
    unique: list[Path] = []
    seen: set[Path] = set()
    for path in found:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(path)
    return unique


def run_single_benchmark(target_path: str | Path) -> dict:
    """Load one image and return its validated metadata as JSON-safe data."""
    with load_image(target_path) as loaded:
        return {"file": str(target_path), "status": "ok", "artifact": loaded.to_info_dict()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LiGeo-Perception: text-only AI vision engine")
    parser.add_argument("targets", nargs="+", help="Image files or directories to analyze")
    parser.add_argument("--json", dest="json_path", help="Write full evidence to a JSON file")
    parser.add_argument("--profile", help="Project profile JSON file (validated and included in evidence output)")
    args = parser.parse_args(argv)

    profile = None
    if args.profile:
        try:
            profile = load_profile(args.profile)
        except SystemExit as exc:
            print(f"ERROR: invalid profile {args.profile}: {exc}")
            return 2

    files = collect_targets(args.targets)
    results: list[dict] = []
    failures = 0
    for path in files:
        try:
            result = run_single_benchmark(path)
        except Exception as exc:  # keep batch processing alive; report honestly
            failures += 1
            print(f"!! {path} ERROR: {exc}")
            results.append({"file": str(path), "status": "error", "error": str(exc)})
            continue
        info = result["artifact"]
        print(f"OK: {path} - {info.get('format')} {info.get('width')}x{info.get('height')}")
        results.append(result)

    payload = {
        "profile": {
            "source": args.profile,
            "profile_id": profile_id(profile) if profile else None,
            "profile_name": profile_name(profile) if profile else None,
            "project": profile_project(profile) if profile else None,
            "page_size": profile_page_size(profile) if profile else None,
        } if profile else None,
        "results": results,
        "summary": {"targets": len(files), "ok": len(files) - failures, "errors": failures},
    }
    if args.json_path:
        output = Path(args.json_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"\nEvidence written to: {output}")
    print(f"\nTARGETS: {len(files)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

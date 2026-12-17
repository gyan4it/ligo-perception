# Changelog

## 1.0.4

- Change the MIT LICENSE copyright holder to Gyanendra Verma.

## 1.0.3

- Add a root `LICENSE` file with the MIT text already declared in package
  metadata, and link it from the README.
- Set the explicit `license="MIT"` package metadata field for consistency.

## 1.0.2

- Rewrite `README.md` to match the shipped package: Python 3.9+, working CLI flags,
  importable API example, correct repository layout and real documentation links.
- Replace the broken Conda CI workflow with a pip-based install/lint/test workflow.
- Fix strict lint errors: remove a null-byte helper file, correct `top5_idx`
  post-processing in both ONNX adapters, and load `layout` evidence correctly in
  `tools/vir_builder.py`.
- Untrack browser profile dumps, Python bytecode, generated `out/` artifacts and
  stale one-off debug scripts; extend `.gitignore` to keep them out.
- Make all browser-dependent tests explicitly skippable in CI with
  `LIGEO_SKIP_BROWSER_TESTS=1`; they remain active in a local browser-enabled run.
- Add `pytesseract` to the PDF/all extras so OCR works on a clean install.
- Handle both HoughLinesP return shapes across the CV sensors, fixing CI failures
  with newer OpenCV builds.
- Refresh the GitHub repository description and topics.

## 1.0.1

- Fix source encoding: package and helper scripts are now UTF-8, not UTF-16.
- Fix the `ligo` CLI: proper imports, JSON export, error reporting, and exit codes.
- Make the public Python API importable from `ligo_perception`.
- Make CDP/browser dependency optional at import time with a clear error message.
- Declare optional dependency groups: `browser`, `cv`, `pdf`, and `all`.
- Add package discovery for `tools` and `tools.cv_sensors`.
- Skip browser self-check cleanly when `websocket-client` is unavailable.
- Remove stale one-off repair scripts with hardcoded paths.
- Add modern build metadata (`pyproject.toml`) and this changelog.

## 1.0.0

- Initial public release of the text-only geometric perception toolkit.

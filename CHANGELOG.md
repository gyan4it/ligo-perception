# Changelog

## 1.0.7

- Removed 85 lines of dead duplicate helper code from `tools/layout_check.py`
  (`_determine_margin_status` and `_prop_to_side` were each defined twice;
  the first copies were unreachable). Found by a repo-wide duplicate-definition
  audit that now reports zero duplicates. No behaviour change.
- Confirmed the margin-check path still works after the removal.

## 1.0.6

Fixes a resource leak that was starving the machine.

- `tools/cdp_runner.py` terminated only the root browser process on Windows.
  Edge spawns gpu/renderer/utility children, and those survived as orphans:
  **47 leftover processes holding ~1.6 GB of RAM** were found on one machine
  after a test run, and they also kept their profile directories locked. The
  runner now kills the whole tree (resolving the real browser root through
  the debug port), sweeps any survivor that still references an agent
  `edge-profile-*` directory, and reaps the process.
- The browser profile directories that leaked used to be reused silently by
  later runs, which hid the leak and made the test suite look fast; sessions
  now start their own browser, so a local browser-enabled run takes longer
  but leaves nothing behind.

Tests:

- New `tests/test_cdp_cleanup.py` asserts that a browser session leaves no
  browser process alive, and cleans up its own profile directory.

## 1.0.5

Feature-sweep release: every tool was exercised end to end and the defects
that surfaced were fixed one by one.

Fixes:

- `tools/layout_check.py` crashed with `TypeError` whenever `--profile` was
  omitted — the exact command documented in `tools/README.md`.
- `tools/apai_bitmap.py` `run()` terminated the host process via `sys.exit()`;
  it now raises `ValueError` and the CLI exits with code 2.
- `tools/result_diff.py` raised a raw `AttributeError` on result files that
  were not summary objects; it now validates the JSON shape and reports a
  clear error instead of exiting the process.
- `tools/heading_sensor.py` and `tools/link_sensor.py` (the top-level copies)
  silently stopped reporting `heading_count` / `link_count`, so the CLI
  summary printed `headings=0`. The cause: the test suite only imported the
  `tools/cv_sensors/` copies, so the top-level copies were never exercised.
- `tools/pixel_check.py` computed `alpha_mean`, `alpha_min`, `alpha_max`,
  `pct_fully_transparent` and `pct_fully_opaque` over the whole RGBA array
  instead of the alpha channel, so transparent/opaque percentages were wrong.
- `tools/diagram_sensor.py` measured text-to-edge distance from a stale
  loop variable (`x` instead of `tx`), so the proximity metrics were computed
  at the wrong position.
- `tools/capability_detector.py` hardcoded the browser-backed capabilities as
  available, which is the overclaiming the tool exists to prevent. Availability
  is now detected per run, the report carries the detected environment, and
  the version is read from the package instead of a stale `1.0.0-stage-G`.
- `tools/layout_check.py` and `tools/capability_detector.py` stamped stale
  stage versions into their evidence; both now use `tools/version.py`.
- `ligo --profile` accepted a profile path but never loaded or validated it;
  it is now loaded, validated and reported with its resolved metadata.

Hardening:

- New `tests/test_module_parity.py` fails the build if the duplicated
  `tools/` and `tools/cv_sensors/` modules drift apart.
- New `tests/test_feature_fixes.py` pins each defect above.
- New `tools/version.py` — one source of truth for the version string.
- Removed dead code: a duplicated 83-line `check_page_margins_via_cssom`
  definition, 31 unused imports, and several unused locals.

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

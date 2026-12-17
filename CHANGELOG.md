# Changelog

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

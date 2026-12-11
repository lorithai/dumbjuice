# Change Log

## 2026-12-07 — Stage 1: Configuration and Build Foundation

### Added

- Added `dumbjuice/config.py` with a dedicated `DumbJuiceConfigError` and validated `DumbJuiceConfig` data object.
- Added `load_config()` and `validate_config()` APIs for loading `dumbjuice.conf`.
- Added support for the preferred nested Python configuration:

```json
{
  "python": {
    "version": "3.11",
    "architecture": "x64"
  }
}
```

- Preserved compatibility with the existing `python_version` field.
- Added project-relative handling for `mainfile`, `requirements`, and `icon` configuration values.
- Added validation for project names, Python versions, architectures, GUI settings, Git ignore settings, add-ins, ignore lists, and include lists.
- Added validation that the entry file exists and that project-relative paths do not escape the project directory.
- Added support for rejecting unsupported add-ins; `ffmpeg` is the currently supported add-in.
- Exported `build()`, `load_config()`, and `validate_config()` through the package API.
- Added lazy loading for `dumbjuice.build` so configuration APIs do not immediately load all build dependencies.

### Changed

- Updated `build()` to load configuration through the validated configuration loader instead of merging an unrestricted dictionary.
- Updated build and distribution directories to resolve beneath the target project directory instead of the process working directory.
- Updated library configuration failures to raise `DumbJuiceConfigError` rather than calling `sys.exit()`.
- Updated `python -m dumbjuice` and `dumbjuice-build` to print clear configuration errors and return appropriate CLI exit codes.
- Updated the `dumbjuice-build` console entry point to use the shared CLI implementation.
- Updated build cleanup failures to raise a `RuntimeError` instead of terminating the Python process.
- Safely initialized active add-in data before processing the add-in list.
- Removed unused build-module imports, including the unresolved `packaging.version` import.

### Fixed

- Configured icons now override `djicon.ico` in staged builds and NSIS shortcuts; missing configured icons fall back to the bundled icon.
- NSIS desktop and debug shortcuts now reference the configured icon filename while retaining `djicon.ico` as a staged compatibility copy.
- Missing or invalid `dumbjuice.conf` files now produce consistent validation errors.
- Missing optional requirements and icon files are handled as optional, while missing entry files are rejected.
- Unsupported add-ins are reported before build generation instead of being silently ignored by the configuration layer.
- Prevented the `include` configuration list from overriding reserved build exclusions, ensuring `dumbjuice_build`, `dumbjuice_dist`, `.gitignore`, and `.git` cannot be copied recursively into the staged application.

### Validation

- Verified loading of a valid legacy example configuration.
- Verified rejection of an unsupported add-in in the GUI example configuration.
- Verified rejection of unsafe program names.
- Verified clean CLI behavior for a missing `dumbjuice.conf` file.
- Verified there are no editor diagnostics in the Stage 1 configuration, package, CLI, build, or setup files.

## 2026-12-11 — Recursive Copy Protection

### Fixed

- Prevented the `include` configuration list from overriding reserved build exclusions, ensuring `dumbjuice_build`, `dumbjuice_dist`, `.gitignore`, and `.git` cannot be copied recursively into the staged application.

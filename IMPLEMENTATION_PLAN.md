# DumbJuice Implementation Plan

## Product decisions

- Installation scope: **per-user only**. DumbJuice will not require administrator privileges.
- Default installation root: `%LOCALAPPDATA%\DumbJuice`.
- Program location: `%LOCALAPPDATA%\DumbJuice\Programs\<program-name>`.
- Python runtime location: `%LOCALAPPDATA%\DumbJuice\Python\<full-version>`.
- Virtual environment location: `%LOCALAPPDATA%\DumbJuice\Programs\<program-name>\venv`.
- Distribution goal: a working one-file NSIS `.exe` installer. ZIP output is secondary and may be retained for diagnostics.
- Add-ins: do **not** mutate application source files. Prefer launcher/shortcut environment configuration, with source mutation only as a last-resort compatibility fallback.
- Security hardening, checksum verification, signature verification, and extensive test coverage are later stages, after the core system works.

## Proposed final layout

```text
%LOCALAPPDATA%\DumbJuice\
  Python\
    <major.minor.patch>\
  Programs\
    <program-name>\
      app\
      venv\
      <program-name>.lnk
      <program-name>-debug.lnk
```

The installer will use a consistent resolved install root in NSIS and in generated launchers. The same layout should be used for upgrades and reinstalls.

# Implementation stages

## Stage 1: Create a stable configuration and build foundation

1. Replace implicit dictionary configuration merging with a validated configuration loader.
2. Continue accepting `dumbjuice.conf` JSON as the developer-facing format.
3. Support the existing fields for compatibility:
   - `program_name`
   - `python_version`
   - `mainfile`
   - `gui`
   - `ignore`
   - `use_gitignore`
   - `include`
   - `addins`
4. Define a preferred configuration shape while keeping legacy fields valid:

```json
{
  "program_name": "MyProgram",
  "python": {
    "version": "3.11",
    "architecture": "x64"
  },
  "mainfile": "main.py",
  "gui": false,
  "requirements": "requirements.txt",
  "icon": "djicon.ico",
  "addins": ["ffmpeg"],
  "ignore": [],
  "include": [],
  "use_gitignore": true
}
```

5. Validate required values and return Python exceptions from library APIs instead of calling `sys.exit()`.
6. Validate:
   - Program name is usable as a directory and shortcut name.
   - Python version syntax is valid.
   - Entry file exists and is a regular file.
   - Requirements file exists if configured.
   - Icon exists or fall back to the bundled icon.
   - Add-in names exist.
7. Print clear CLI errors for invalid configuration.

**Stage exit criteria:** A developer can run a build command and receive a clear success or configuration error.

## Stage 2: Make staging and packaging deterministic

1. Resolve the target project as an absolute path.
2. Place generated build output under the target project by default:
   - `dumbjuice_build`
   - `dumbjuice_dist`
3. Do not base build paths on the process working directory.
4. Rebuild staging atomically:
   - Prepare a temporary staging directory.
   - Copy the application into `app`.
   - Replace the existing build directory only after staging succeeds.
5. Exclude build and distribution directories recursively.
6. Preserve existing ignore behavior, but improve `.gitignore` handling incrementally:
   - Blank/comment lines.
   - Exact files and directories.
   - Simple wildcards.
   - Negation and nested rules if practical.
7. Always include the entry file and requirements file unless explicitly excluded by validation.
8. Copy or generate `djicon.ico` in staging.
9. Produce the installer and, for compatibility, optionally package staged files into a ZIP.
10. Keep build cleanup resilient when files are read-only or locked.

**Stage exit criteria:** Repeated builds produce a clean, predictable staging directory without recursively including prior build output.

## Stage 3: Rework the Python discovery workflow

1. Implement a Python runtime discovery module for Windows.
2. Search candidates in this order:
   1. Existing DumbJuice runtime for the requested compatible version.
   2. Official Python Launcher (`py.exe`) for a requested version.
   3. `python.exe` and `pythonw.exe` found on `PATH`.
   4. Standard per-user and machine installations discovered from Windows registry locations.
3. Normalize discovered candidates into:
   - executable path
   - full version
   - major/minor version
   - architecture
   - source
4. Execute candidate Python interpreters with a small probe to verify:
   - It starts successfully.
   - `platform.architecture()` reports `64bit` or `32bit`.
   - The reported version matches the executable.
   - It can import `venv`.
5. Reject Microsoft Store aliases and other broken launchers.
6. Rank candidates before use:
   - Exact configured patch, if specified.
   - Same major/minor version.
   - Existing DumbJuice runtime.
   - 64-bit when configured for x64.
7. Prefer reuse of a compatible existing system Python over downloading Python.
8. Do not require `pyenv`; it may be removed from the runtime path entirely.

**Stage exit criteria:** The installer can locate and verify an existing compatible system Python and create a venv from it.

## Stage 4: Implement fallback Python installation and venv creation

1. If no compatible interpreter is found, download the latest matching official Windows Python installer.
2. Use a per-user installation strategy and do not request elevation.
3. Install into:

```text
%LOCALAPPDATA%\DumbJuice\Python\<full-version>
```

4. Use installer options that prevent PATH and shell modifications:
   - `InstallAllUsers=0`
   - `PrependPath=0`
   - `Include_test=0`
   - `Include_launcher=0`
   - a fixed `TargetDir`
5. Verify `python.exe` after installation.
6. Create the application venv at the standard per-user program path.
7. Reuse an existing venv for upgrades, but verify its interpreter is usable.
8. Recreate the venv if it is missing, incomplete, or points to a removed Python runtime.
9. Run dependency installation with the venv interpreter:

```text
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r app\requirements.txt
```

10. Abort with a visible installer error if runtime discovery, venv creation, or dependency installation fails.

**Stage exit criteria:** A system with no matching Python can install a runtime, create a venv, and install requirements successfully.

## Stage 5: First implementation of working add-ins

1. Replace source-file mutation in `addins_to_main()` for the main working path.
2. Represent an add-in as a structured definition:
   - name
   - download URL
   - archive filename
   - expected archive layout
   - executables or library directories to expose
3. For the initial FFmpeg implementation, download and extract it into:

```text
%LOCALAPPDATA%\DumbJuice\Programs\<program-name>\addins\ffmpeg
```

4. First attempt to configure the add-in through a `.lnk` shortcut:
   - Set the shortcut working directory to the application folder.
   - Set launch target to `venv\Scripts\python.exe` for normal programs or `pythonw.exe` for GUI programs.
   - Set launch arguments to `"app\main.py"`.
   - Use the Windows `Scripting.FileSystemObject`/COM shortcut API.
   - Set `Environment` for the process through a launcher rather than relying on the `.lnk` object's undocumented behavior.
5. Create two launchers:
   - A normal launcher that starts the application with the appropriate interpreter.
   - A debug launcher that opens `cmd.exe` and keeps console output available.
6. Generate a small `run.cmd` or `run-debug.cmd` launcher containing:

```bat
@echo off
set "DJ_APP_DIR=%~dp0app"
set "DJ_VENV_DIR=%~dp0venv"
set "DJ_ADDIN_DIR=%~dp0addins"
set "PATH=%DJ_ADDIN_DIR%\ffmpeg\bin;%PATH%"
"%DJ_VENV_DIR%\Scripts\python.exe" "%DJ_APP_DIR%\main.py" %*
```

7. Point the desktop and Start Menu shortcuts at the launcher, not directly at the Python interpreter.
8. If launcher-based environment setup proves unreliable for GUI applications:
   - Generate a small Python wrapper instead.
   - Use `os.environ["PATH"]` and `os.chdir()` in the wrapper before `runpy.run_path(...)`.
9. Keep `addins_to_main()` only as an opt-in legacy fallback if it cannot be avoided.
10. Document that add-ins are shared per installed application and are not injected into source files.

**Stage exit criteria:** FFmpeg and future add-ins can be resolved by an application shortcut without modifying `main.py`.

## Stage 6: Simplify NSIS generation

1. Move the NSIS script template to a dedicated template file or rendering module.
2. Generate `OutFile` in the build directory and compile it with the bundled `makensis.exe`.
3. Use NSIS variables for all application and install paths.
4. Set `RequestExecutionLevel user`.
5. Create a per-user install root using `$LOCALAPPDATA`.
6. Use an install-progress page and visible status messages.
7. Copy application files and generate the venv without copying the source staging folder itself.
8. Run the Python discovery and installation steps in NSIS or delegate them to a bundled Python bootstrap script.
9. Create desktop and Start Menu shortcuts.
10. Create normal and debug launch shortcuts.
11. Add uninstall support that removes the application folder while preserving unrelated DumbJuice runtimes and programs.
12. Reinstall should update application files and dependencies without corrupting the venv or deleting unrelated add-ins.

**Stage exit criteria:** The generated installer works for a console and GUI application with no administrator prompt.

## Stage 7: Stabilize the public API and CLI

1. Refactor `dumbjuice/build.py` into focused modules, with `build.py` retained as a compatibility facade.
2. Add these public operations:
   - `build(project_dir)`
   - `load_config(project_dir)`
   - `validate_config(config)`
   - `discover_python(version, architecture)`
   - `create_venv(interpreter, app_dir, venv_dir)`
   - `create_shortcuts(...)`
3. Add subcommands:

```text
python -m dumbjuice build [project]
dumbjuice-build [project]
dumbjuice-create_ico input.png --output icon.ico
```

4. Preserve existing positional CLI behavior temporarily.
5. Add `--version` and `--dry-run` options.
6. Keep `get_default_icon()` and `create_ico()` available as compatibility APIs.

**Stage exit criteria:** Existing examples continue to build while the code has clear module boundaries.

## Stage 8: Add tests and validation

Only after the core stages work:

1. Unit-test configuration loading and validation.
2. Unit-test Python version matching and candidate ranking.
3. Unit-test ignore patterns and staging behavior.
4. Unit-test NSIS template rendering and path escaping.
5. Unit-test add-in archive layout and launcher generation.
6. Integration-test NSIS compilation with the bundled compiler.
7. Integration-test installations in disposable Windows environments.
8. Test:
   - Existing compatible Python
   - Missing compatible Python
   - Exact patch Python
   - Major/minor-only Python
   - GUI application
   - Console application
   - Upgrade/reinstall
   - Missing requirements file
   - Missing entry file
   - FFmpeg add-in
   - Invalid add-in name

**Stage exit criteria:** Automated tests cover the main developer build workflow and per-user installer paths.

## Stage 9: Add checksums and download verification

After the core system is dependable:

1. Fetch checksums from a maintained source or checked-in metadata.
2. Verify Python installer archives before execution.
3. Verify add-in archives before extraction.
4. Reject mismatched checksums and leave no partial runtime in the final layout.
5. Add timeout, retry, and HTTP error handling to downloads.
6. Show a clear error with cleanup instructions.
7. Optionally support signed installers or signature verification.

## Stage 10: Documentation and release hardening

1. Update README examples for per-user installation.
2. Document the revised configuration format and legacy compatibility.
3. Document where Python, venvs, applications, and add-ins are installed.
4. Add troubleshooting for Python discovery and download failures.
5. Add release automation for packaged wheels and bundled NSIS assets.
6. Remove or deprecate old `.old` and prototype files.
7. Prepare migration guidance for old build output and source-mutating add-ins.

# Implementation priorities

## Immediate priority

1. Configuration validation.
2. Python discovery and verification.
3. Per-user install paths.
4. Venv creation and dependency installation.
5. NSIS build and desktop shortcuts.
6. `run.cmd` add-in launcher support.

## Next priority

1. Add-ins separate from application source.
2. Start Menu and debug shortcuts.
3. Upgrade/reinstall behavior.
4. Unit and integration tests.

## Deferred priority

1. Checksums and signatures.
2. Advanced add-in registry support.
3. Auto-update.
4. Multi-language installer UI.

# Known current implementation risks to resolve first

- `build.py` combines configuration, staging, NSIS, downloads, and packaging in one module.
- Existing runtime discovery is absent; the current implementation moves toward pyenv instead of reusing a system Python.
- The output ZIP is not the strongest one-file installer workflow.
- Add-in handling modifies `main.py`.
- `.gitignore` handling is too simplistic for reliable source copying.
- NSIS paths mix per-user, profile, and installation locations inconsistently.
- `find_makensis()` is separate from the main build path and a global NSIS fallback is not currently used by the builder.
- Python availability is checked by scraping and exact URL matching.
- Build and library functions produce `SystemExit` or continue after failed NSIS compilation.
- Downloaded content is not verified.

This plan intentionally prioritizes a demonstrably working per-user installer first, followed by tests and integrity hardening.
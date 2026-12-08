import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


class DumbJuiceConfigError(ValueError):
    """Raised when dumbjuice.conf or its project paths are invalid."""


PYTHON_VERSION_RE = re.compile(r"^\d+\.\d+(?:\.\d+)?$")
SAFE_PROGRAM_NAME_RE = re.compile(r"^[^<>:\"/\\|?*\x00-\x1f]+$")


@dataclass(frozen=True)
class DumbJuiceConfig:
    project_dir: Path
    program_name: str
    python_version: str
    python_architecture: str
    mainfile: str
    gui: bool
    requirements: str
    icon: Optional[str]
    ignore: List[str]
    include: List[str]
    use_gitignore: bool
    addins: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "program_name": self.program_name,
            "python_version": self.python_version,
            "python_architecture": self.python_architecture,
            "mainfile": self.mainfile,
            "gui": self.gui,
            "requirements": self.requirements,
            "icon": self.icon,
            "ignore": self.ignore,
            "include": self.include,
            "use_gitignore": self.use_gitignore,
            "addins": self.addins,
        }


def _require_string(data: Dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise DumbJuiceConfigError(f"Missing or empty required config value: {key}")
    return value.strip()


def _optional_string_list(data: Dict[str, Any], key: str) -> List[str]:
    value = data.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        raise DumbJuiceConfigError(f"Config value '{key}' must be a list of non-empty strings")
    return [item.strip() for item in value]


def _project_relative_file(project_dir: Path, value: str, field_name: str, required: bool = True) -> Optional[str]:
    relative = Path(value)
    if relative.is_absolute():
        raise DumbJuiceConfigError(f"Config value '{field_name}' must be a relative project path")

    normalized = project_dir.joinpath(relative).resolve()
    try:
        normalized.relative_to(project_dir.resolve())
    except ValueError:
        raise DumbJuiceConfigError(f"Config value '{field_name}' points outside the project directory")

    if required and (not normalized.is_file()):
        raise DumbJuiceConfigError(f"Config value '{field_name}' does not exist: {value}")
    if not required and value and not normalized.is_file():
        return None

    return relative.as_posix()


def load_config(target_folder=None) -> DumbJuiceConfig:
    """Load and validate dumbjuice.conf for a project directory."""
    project_dir = Path(target_folder if target_folder is not None else Path.cwd()).expanduser().resolve()
    if not project_dir.is_dir():
        raise DumbJuiceConfigError(f"Project directory does not exist: {project_dir}")

    config_path = project_dir / "dumbjuice.conf"
    if not config_path.is_file():
        raise DumbJuiceConfigError(f"Missing dumbjuice.conf file: {config_path}")

    try:
        with config_path.open("r", encoding="utf-8") as infile:
            data = json.load(infile)
    except json.JSONDecodeError as exc:
        raise DumbJuiceConfigError(f"Invalid JSON in dumbjuice.conf: {exc}") from exc

    if not isinstance(data, dict):
        raise DumbJuiceConfigError("dumbjuice.conf must contain a JSON object")

    program_name = _require_string(data, "program_name")
    if not SAFE_PROGRAM_NAME_RE.fullmatch(program_name):
        raise DumbJuiceConfigError("program_name contains characters that are unsafe for Windows paths")

    python_config = data.get("python")
    legacy_python_version = data.get("python_version")
    if isinstance(python_config, dict):
        python_version = python_config.get("version")
        python_architecture = python_config.get("architecture", "x64")
    else:
        python_version = legacy_python_version
        python_architecture = data.get("python_architecture", "x64")

    if python_version is None:
        raise DumbJuiceConfigError("Missing or empty required config value: python_version")
    if not isinstance(python_version, str) or not PYTHON_VERSION_RE.fullmatch(python_version.strip()):
        raise DumbJuiceConfigError("python_version must use major.minor or major.minor.patch syntax")
    python_version = python_version.strip()

    if python_architecture not in ("x86", "x64"):
        raise DumbJuiceConfigError("Python architecture must be 'x86' or 'x64'")

    gui = data.get("gui", False)
    if not isinstance(gui, bool):
        raise DumbJuiceConfigError("Config value 'gui' must be true or false")

    use_gitignore = data.get("use_gitignore", False)
    if not isinstance(use_gitignore, bool):
        raise DumbJuiceConfigError("Config value 'use_gitignore' must be true or false")

    mainfile_value = data.get("mainfile", "main.py")
    if not isinstance(mainfile_value, str) or not mainfile_value.strip():
        raise DumbJuiceConfigError("Config value 'mainfile' must be a non-empty relative path")
    mainfile = _project_relative_file(project_dir, mainfile_value.strip(), "mainfile")

    requirements_value = data.get("requirements", "requirements.txt")
    requirements = _project_relative_file(project_dir, requirements_value.strip(), "requirements", required=False)

    icon_value = data.get("icon", "djicon.ico")
    icon = None
    if isinstance(icon_value, str) and icon_value.strip():
        icon = _project_relative_file(project_dir, icon_value.strip(), "icon", required=False)

    addins = _optional_string_list(data, "addins")
    unsupported_addins = sorted(set(addins) - {"ffmpeg"})
    if unsupported_addins:
        raise DumbJuiceConfigError(
            "Unsupported add-ins: " + ", ".join(unsupported_addins) + ". Available add-ins: ffmpeg"
        )

    ignore = _optional_string_list(data, "ignore")
    include = _optional_string_list(data, "include")

    return DumbJuiceConfig(
        project_dir=project_dir,
        program_name=program_name,
        python_version=python_version,
        python_architecture=python_architecture,
        mainfile=mainfile,
        gui=gui,
        requirements=requirements,
        icon=icon,
        ignore=ignore,
        include=include,
        use_gitignore=use_gitignore,
        addins=addins,
    )


def validate_config(target_folder=None) -> DumbJuiceConfig:
    return load_config(target_folder)

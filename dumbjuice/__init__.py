"""DumbJuice: A simple Python installer automation tool"""

from .__version__ import __version__

__all__ = ["__version__", "build", "load_config", "validate_config"]


def build(target_folder=None):
    from .build import build as implementation

    return implementation(target_folder)


def load_config(target_folder=None):
    from .config import load_config as implementation

    return implementation(target_folder)


def validate_config(target_folder=None):
    from .config import validate_config as implementation

    return implementation(target_folder)
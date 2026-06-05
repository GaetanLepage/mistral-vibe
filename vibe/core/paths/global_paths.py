from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path

from vibe import VIBE_ROOT


class GlobalPath:
    def __init__(self, resolver: Callable[[], Path]) -> None:
        self._resolver = resolver

    @property
    def path(self) -> Path:
        return self._resolver()


_DEFAULT_VIBE_HOME = Path.home() / ".vibe"

_using_legacy_config: bool = False


def _get_vibe_home() -> Path:
    if vibe_home := os.getenv("VIBE_HOME"):
        return Path(vibe_home).expanduser().resolve()
    return _DEFAULT_VIBE_HOME


def _get_xdg_config_dir() -> Path:
    """Return the XDG-compliant config directory for vibe.

    Uses ``$XDG_CONFIG_HOME/vibe`` when the variable is set, otherwise
    falls back to ``~/.config/vibe`` per the XDG Base Directory
    Specification.
    """
    if xdg_config_home := os.getenv("XDG_CONFIG_HOME"):
        return Path(xdg_config_home).expanduser().resolve() / "vibe"
    return Path.home() / ".config" / "vibe"


def _get_global_config_dir() -> Path:
    """Resolve the global configuration directory with XDG support.

    Precedence:
    1. ``$VIBE_HOME`` env var — use it for everything (backward compat).
    2. XDG config dir exists — use it.
    3. Legacy ``~/.vibe`` has a ``config.toml`` — use it + flag for warning.
    4. Neither exists (new install) — default to XDG config dir.
    """
    global _using_legacy_config

    # Explicit VIBE_HOME takes full precedence
    if os.getenv("VIBE_HOME"):
        return _get_vibe_home()

    xdg_dir = _get_xdg_config_dir()
    legacy_dir = _DEFAULT_VIBE_HOME

    # Prefer XDG if it already exists
    if xdg_dir.exists():
        return xdg_dir

    # Fall back to legacy if it contains a config file
    if (legacy_dir / "config.toml").exists():
        _using_legacy_config = True
        return legacy_dir

    # New install: default to XDG
    return xdg_dir


def get_legacy_config_warning() -> str | None:
    """Return a deprecation warning if the legacy config path is in use."""
    if not _using_legacy_config:
        return None
    xdg_dir = _get_xdg_config_dir()
    return (
        f"Config loaded from legacy location ({_DEFAULT_VIBE_HOME}). "
        f"Please move your config to {xdg_dir} instead. "
        f"Support for the legacy location will be removed in a future release."
    )


VIBE_HOME = GlobalPath(_get_vibe_home)
GLOBAL_CONFIG_DIR = GlobalPath(_get_global_config_dir)
GLOBAL_CONFIG_FILE = GlobalPath(lambda: GLOBAL_CONFIG_DIR.path / "config.toml")
GLOBAL_ENV_FILE = GlobalPath(lambda: GLOBAL_CONFIG_DIR.path / ".env")
GLOBAL_TOOLS_DIR = GlobalPath(lambda: GLOBAL_CONFIG_DIR.path / "tools")
GLOBAL_SKILLS_DIR = GlobalPath(lambda: GLOBAL_CONFIG_DIR.path / "skills")
GLOBAL_AGENTS_DIR = GlobalPath(lambda: GLOBAL_CONFIG_DIR.path / "agents")
GLOBAL_PROMPTS_DIR = GlobalPath(lambda: GLOBAL_CONFIG_DIR.path / "prompts")
SESSION_LOG_DIR = GlobalPath(lambda: VIBE_HOME.path / "logs" / "session")
TRUSTED_FOLDERS_FILE = GlobalPath(lambda: VIBE_HOME.path / "trusted_folders.toml")
LOG_DIR = GlobalPath(lambda: VIBE_HOME.path / "logs")
LOG_FILE = GlobalPath(lambda: VIBE_HOME.path / "logs" / "vibe.log")

DEFAULT_TOOL_DIR = GlobalPath(lambda: VIBE_ROOT / "core" / "tools" / "builtins")

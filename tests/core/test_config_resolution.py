from __future__ import annotations

from pathlib import Path

import pytest

from vibe.core.paths import global_paths
from vibe.core.paths.config_paths import CONFIG_FILE
from vibe.core.paths.global_paths import (
    GLOBAL_CONFIG_DIR,
    GLOBAL_CONFIG_FILE,
    VIBE_HOME,
    get_legacy_config_warning,
)
from vibe.core.trusted_folders import trusted_folders_manager


class TestResolveConfigFile:
    def test_resolves_local_config_when_exists_and_folder_is_trusted(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        local_config_dir = tmp_path / ".vibe"
        local_config_dir.mkdir()
        local_config = local_config_dir / "config.toml"
        local_config.write_text('active_model = "test"', encoding="utf-8")

        monkeypatch.setattr(trusted_folders_manager, "is_trusted", lambda _: True)

        assert CONFIG_FILE.path == local_config
        assert CONFIG_FILE.path.is_file()
        assert CONFIG_FILE.path.read_text(encoding="utf-8") == 'active_model = "test"'

    def test_resolves_local_config_when_exists_and_folder_is_not_trusted(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        local_config_dir = tmp_path / ".vibe"
        local_config_dir.mkdir()
        local_config = local_config_dir / "config.toml"
        local_config.write_text('active_model = "test"', encoding="utf-8")

        assert CONFIG_FILE.path == GLOBAL_CONFIG_FILE.path

    def test_falls_back_to_global_config_when_local_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        # Ensure no local config exists
        assert not (tmp_path / ".vibe" / "config.toml").exists()

        assert CONFIG_FILE.path == GLOBAL_CONFIG_FILE.path

    def test_respects_vibe_home_env_var(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        assert VIBE_HOME.path != tmp_path
        monkeypatch.setenv("VIBE_HOME", str(tmp_path))
        assert VIBE_HOME.path == tmp_path


class TestXdgConfigResolution:
    """Tests for XDG Base Directory Specification compliance."""

    def test_xdg_dir_used_when_it_exists(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        xdg_dir = tmp_path / "xdg_config" / "vibe"
        xdg_dir.mkdir(parents=True)
        (xdg_dir / "config.toml").write_text('active_model = "xdg"', encoding="utf-8")

        monkeypatch.delenv("VIBE_HOME", raising=False)
        monkeypatch.setattr(global_paths, "_using_legacy_config", False)
        monkeypatch.setattr(global_paths, "_get_xdg_config_dir", lambda: xdg_dir)

        assert GLOBAL_CONFIG_DIR.path == xdg_dir
        assert GLOBAL_CONFIG_FILE.path == xdg_dir / "config.toml"

    def test_legacy_dir_used_when_xdg_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        legacy_dir = tmp_path / "legacy_vibe"
        legacy_dir.mkdir()
        (legacy_dir / "config.toml").write_text(
            'active_model = "legacy"', encoding="utf-8"
        )

        xdg_dir = tmp_path / "xdg_config" / "vibe"
        # xdg_dir does NOT exist

        monkeypatch.delenv("VIBE_HOME", raising=False)
        monkeypatch.setattr(global_paths, "_DEFAULT_VIBE_HOME", legacy_dir)
        monkeypatch.setattr(global_paths, "_using_legacy_config", False)
        monkeypatch.setattr(global_paths, "_get_xdg_config_dir", lambda: xdg_dir)

        assert GLOBAL_CONFIG_DIR.path == legacy_dir
        assert GLOBAL_CONFIG_FILE.path == legacy_dir / "config.toml"

    def test_legacy_dir_sets_warning_flag(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        legacy_dir = tmp_path / "legacy_vibe"
        legacy_dir.mkdir()
        (legacy_dir / "config.toml").write_text(
            'active_model = "legacy"', encoding="utf-8"
        )

        xdg_dir = tmp_path / "xdg_config" / "vibe"
        # xdg_dir does NOT exist

        monkeypatch.delenv("VIBE_HOME", raising=False)
        monkeypatch.setattr(global_paths, "_DEFAULT_VIBE_HOME", legacy_dir)
        monkeypatch.setattr(global_paths, "_using_legacy_config", False)
        monkeypatch.setattr(global_paths, "_get_xdg_config_dir", lambda: xdg_dir)

        # Trigger resolution
        _ = GLOBAL_CONFIG_DIR.path

        assert global_paths._using_legacy_config is True
        warning = get_legacy_config_warning()
        assert warning is not None
        assert str(legacy_dir) in warning
        assert str(xdg_dir) in warning

    def test_xdg_dir_default_for_new_install(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        legacy_dir = tmp_path / "legacy_vibe"
        # legacy_dir does NOT exist
        xdg_dir = tmp_path / "xdg_config" / "vibe"
        # xdg_dir does NOT exist either

        monkeypatch.delenv("VIBE_HOME", raising=False)
        monkeypatch.setattr(global_paths, "_DEFAULT_VIBE_HOME", legacy_dir)
        monkeypatch.setattr(global_paths, "_using_legacy_config", False)
        monkeypatch.setattr(global_paths, "_get_xdg_config_dir", lambda: xdg_dir)

        assert GLOBAL_CONFIG_DIR.path == xdg_dir

    def test_vibe_home_overrides_xdg(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        vibe_home = tmp_path / "custom_home"
        vibe_home.mkdir()

        xdg_dir = tmp_path / "xdg_config" / "vibe"
        xdg_dir.mkdir(parents=True)

        monkeypatch.setenv("VIBE_HOME", str(vibe_home))
        monkeypatch.setattr(global_paths, "_using_legacy_config", False)
        monkeypatch.setattr(global_paths, "_get_xdg_config_dir", lambda: xdg_dir)

        assert GLOBAL_CONFIG_DIR.path == vibe_home

    def test_xdg_config_home_env_var_respected(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import os

        custom_xdg = tmp_path / "custom_xdg"
        custom_xdg.mkdir()
        expected = custom_xdg.resolve() / "vibe"

        monkeypatch.delenv("VIBE_HOME", raising=False)
        monkeypatch.setenv("XDG_CONFIG_HOME", str(custom_xdg))
        # Re-implement the real XDG resolution to pick up the env var
        monkeypatch.setattr(
            global_paths,
            "_get_xdg_config_dir",
            lambda: Path(os.environ["XDG_CONFIG_HOME"]).expanduser().resolve() / "vibe",
        )

        # Neither XDG dir nor legacy exists, so it should default to XDG
        legacy_dir = tmp_path / "no_legacy"
        monkeypatch.setattr(global_paths, "_DEFAULT_VIBE_HOME", legacy_dir)
        monkeypatch.setattr(global_paths, "_using_legacy_config", False)

        assert GLOBAL_CONFIG_DIR.path == expected

    def test_no_warning_when_xdg_used(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(global_paths, "_using_legacy_config", False)
        assert get_legacy_config_warning() is None

    def test_xdg_preferred_over_legacy_when_both_exist(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        legacy_dir = tmp_path / "legacy_vibe"
        legacy_dir.mkdir()
        (legacy_dir / "config.toml").write_text(
            'active_model = "legacy"', encoding="utf-8"
        )

        xdg_dir = tmp_path / "xdg_config" / "vibe"
        xdg_dir.mkdir(parents=True)
        (xdg_dir / "config.toml").write_text('active_model = "xdg"', encoding="utf-8")

        monkeypatch.delenv("VIBE_HOME", raising=False)
        monkeypatch.setattr(global_paths, "_DEFAULT_VIBE_HOME", legacy_dir)
        monkeypatch.setattr(global_paths, "_using_legacy_config", False)
        monkeypatch.setattr(global_paths, "_get_xdg_config_dir", lambda: xdg_dir)

        assert GLOBAL_CONFIG_DIR.path == xdg_dir

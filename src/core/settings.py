"""Settings (JSON in the app-data dir) + secrets (OS keyring only).

API keys are NEVER written to the settings file. On Windows, keyring uses
Windows Credential Manager. If no keyring backend is available we raise
instead of falling back to plain text.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

APP_NAME = "ReaVideoStudio"
SERVICE = "rea-video-studio"


def app_data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = base / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


@dataclass
class Settings:
    language: str = "en"
    theme: str = "dark"                 # dark | light
    ffmpeg_path: str = ""               # folder containing ffmpeg/ffprobe, or ""
    output_root: str = ""               # default library folder, or ""
    provider: str = "gemini"
    endpoint: str = ""
    model: str = ""
    reduce_motion: bool = False
    first_run_done: bool = False
    perf_preset: str = "Balanced"
    perf_custom: dict = field(default_factory=dict)   # name -> PerfProfile dict
    perf_current: dict = field(default_factory=dict)  # last used profile

    @classmethod
    def load(cls) -> "Settings":
        path = app_data_dir() / "settings.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
            return cls(**known)
        except (OSError, json.JSONDecodeError, TypeError):
            return cls()

    def save(self) -> None:
        path = app_data_dir() / "settings.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False),
                       encoding="utf-8")
        tmp.replace(path)

    def library_root(self) -> Path:
        if self.output_root:
            return Path(self.output_root)
        return Path.home() / "Documents" / "rea-video-breakdowns"


# -- secrets ------------------------------------------------------------

class SecretStoreUnavailable(RuntimeError):
    pass


def _keyring():
    try:
        import keyring
        from keyring.backends import fail
        if isinstance(keyring.get_keyring(), fail.Keyring):
            raise SecretStoreUnavailable(
                "No OS credential store is available; refusing to save the "
                "API key in plain text.")
        return keyring
    except ImportError as exc:
        raise SecretStoreUnavailable(
            "keyring package missing; refusing to save the API key in plain text."
        ) from exc


def set_api_key(provider: str, key: str) -> None:
    if key:
        _keyring().set_password(SERVICE, provider, key)
    else:
        delete_api_key(provider)


def get_api_key(provider: str) -> str | None:
    try:
        return _keyring().get_password(SERVICE, provider)
    except SecretStoreUnavailable:
        return None


def delete_api_key(provider: str) -> None:
    try:
        _keyring().delete_password(SERVICE, provider)
    except Exception:
        pass

"""Filesystem locations. Works from source and from a PyInstaller bundle."""
import os
import sys
from pathlib import Path


def resource_dir() -> Path:
    """Folder holding bundled read-only assets (fonts, 3D viewer)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Per-user writable folder. Survives uninstall/reinstall of the app."""
    base = os.environ.get("APPDATA") or str(Path.home() / ".local" / "share")
    p = Path(os.environ.get("MUSCLEFORGE_HOME", Path(base) / "MuscleForge"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def db_path() -> Path:
    return data_dir() / "muscleforge.db"


def backup_dir() -> Path:
    p = data_dir() / "backups"
    p.mkdir(parents=True, exist_ok=True)
    return p

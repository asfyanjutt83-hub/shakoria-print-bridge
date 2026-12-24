"""Windows per-user auto-start registration via HKCU Run registry key."""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import winreg
except ImportError:  # pragma: no cover
    winreg = None


RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "ShakoriaPrintBridge"


def build_startup_command() -> str:
    """Build the command registered in HKCU Run to start quietly in the system tray."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'

    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    runner = pythonw if pythonw.exists() else exe
    project_root = Path(__file__).resolve().parent.parent
    return f'"{runner}" -m desktop.main --minimized --cwd "{project_root}"'


def is_startup_enabled() -> bool:
    """Return True if ShakoriaPrintBridge is registered in HKCU Run."""
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, APP_REG_NAME)
            return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_startup_enabled(enabled: bool) -> bool:
    """Enable or disable per-user Windows login auto-start."""
    if winreg is None:
        return False
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH) as key:
        if enabled:
            winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, build_startup_command())
            return True
        try:
            winreg.DeleteValue(key, APP_REG_NAME)
        except FileNotFoundError:
            pass
        return False

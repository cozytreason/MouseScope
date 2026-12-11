"""Desktop-app integration: bundled assets, taskbar identity, single running copy, About window."""

from __future__ import annotations

import ctypes
import os
import sys

from .. import __version__

APP_ID = "cozytreason.MouseScope"
REPO_URL = "https://github.com/cozytreason/MouseScope"
_MUTEX_NAME = "Local\\MouseScope.SingleInstance"
_mutex_handle = None


def asset_path(name: str) -> str:
    """assets/<name>, both when running from source and from the packaged .exe."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, "assets", name)
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "assets", name))


def set_taskbar_identity() -> None:
    """Group MouseScope's windows under its own taskbar icon (instead of Python's)."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass


def claim_single_instance(window_title: str = "MouseScope") -> bool:
    """True if this is the only running copy. Otherwise bring the existing window forward and return False.
    Two copies capturing at once would only confuse results."""
    global _mutex_handle
    if sys.platform != "win32":
        return True
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    _mutex_handle = k32.CreateMutexW(None, False, _MUTEX_NAME)
    if ctypes.get_last_error() != 183:          # ERROR_ALREADY_EXISTS
        return True
    u32.FindWindowW.restype = ctypes.c_void_p
    u32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    hwnd = u32.FindWindowW(None, window_title)
    if hwnd:
        u32.ShowWindow(ctypes.c_void_p(hwnd), 9)          # SW_RESTORE
        u32.SetForegroundWindow(ctypes.c_void_p(hwnd))
    return False


def about_html(data_dir: str, muted: str = "#94A6BD") -> str:
    return (
        f"<h3>MouseScope {__version__}</h3>"
        "<p>See what Windows actually receives from your mouse.<br><i>Beyond the specifications.</i></p>"
        f"<p><a href='{REPO_URL}'>{REPO_URL}</a><br>"
        f"<a href='{REPO_URL}/releases/latest'>Check for a newer version</a></p>"
        "<p>Free and open source under the MIT licence. Uses Qt (PySide6, LGPL-3.0), pyqtgraph and NumPy. "
        "See THIRD-PARTY-NOTICES.</p>"
        "<p>Measures software-observed input only: not USB polling, wireless timing or latency. "
        "Not affiliated with Razer, Microsoft or any mouse maker.</p>"
        f"<p style='color:{muted}'>Logs: {data_dir}</p>"
    )

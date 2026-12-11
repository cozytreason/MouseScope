"""Windows Raw Input capture (mouse only). See docs/WINDOWS_APIS.md.

A dedicated thread owns a hidden window that Raw Input is registered to, then loops:

    wait (MsgWaitForMultipleObjectsEx, QS_RAWINPUT)  ->  t = perf_counter_ns()
    -> drain everything waiting with GetRawInputBuffer (plus a WM_INPUT fallback)
    -> parse all records from this wake-up together, stamped with t

If a wake-up returned exactly one record, its timestamp is its own ("individual").
If it returned several, they share t and are marked as a batch. Nothing is invented.

Registration: usage page 0x01 / usage 0x02 (mouse) only. Never the keyboard.
RIDEV_INPUTSINK is used so capture never silently stops; the UI logs when MouseScope
loses focus, because Windows 11 throttles background raw-mouse listeners. The thread
only exists between Start and Stop, so there is no background recording.
"""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from ctypes import wintypes as W
from typing import Optional

import numpy as np

from . import records
from .base import CaptureBase, CaptureError

IS_WINDOWS = sys.platform == "win32"

# ---- constants -------------------------------------------------------------------------------
WM_INPUT_DEVICE_CHANGE = 0x00FE
WM_INPUT = 0x00FF
WM_CLOSE = 0x0010
GIDC_ARRIVAL, GIDC_REMOVAL = 1, 2
RIDEV_REMOVE = 0x00000001
RIDEV_INPUTSINK = 0x00000100
RIDEV_DEVNOTIFY = 0x00002000
RID_INPUT = 0x10000003
QS_POSTMESSAGE, QS_SENDMESSAGE, QS_ALLPOSTMESSAGE, QS_RAWINPUT = 0x0008, 0x0040, 0x0100, 0x0400
MWMO_INPUTAVAILABLE = 0x0004
WAIT_TIMEOUT, WAIT_FAILED = 0x00000102, 0xFFFFFFFF
PM_REMOVE = 0x0001
UINT_ERROR = 0xFFFFFFFF
BUFFER_RECORDS = 2048                     # 96 KB drain buffer

if IS_WINDOWS:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [("cbSize", W.UINT), ("style", W.UINT), ("lpfnWndProc", WNDPROC),
                    ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                    ("hInstance", W.HINSTANCE), ("hIcon", W.HICON), ("hCursor", W.HANDLE),
                    ("hbrBackground", W.HBRUSH), ("lpszMenuName", W.LPCWSTR),
                    ("lpszClassName", W.LPCWSTR), ("hIconSm", W.HICON)]

    class RAWINPUTDEVICE(ctypes.Structure):
        _fields_ = [("usUsagePage", W.USHORT), ("usUsage", W.USHORT),
                    ("dwFlags", W.DWORD), ("hwndTarget", W.HWND)]

    user32.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
    user32.DefWindowProcW.restype = LRESULT
    user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    user32.RegisterClassExW.restype = W.ATOM
    user32.UnregisterClassW.argtypes = [W.LPCWSTR, W.HINSTANCE]
    user32.UnregisterClassW.restype = W.BOOL
    user32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int,
                                       ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HWND,
                                       W.HMENU, W.HINSTANCE, W.LPVOID]
    user32.CreateWindowExW.restype = W.HWND
    user32.DestroyWindow.argtypes = [W.HWND]
    user32.DestroyWindow.restype = W.BOOL
    user32.RegisterRawInputDevices.argtypes = [ctypes.POINTER(RAWINPUTDEVICE), W.UINT, W.UINT]
    user32.RegisterRawInputDevices.restype = W.BOOL
    user32.GetRawInputBuffer.argtypes = [ctypes.c_void_p, ctypes.POINTER(W.UINT), W.UINT]
    user32.GetRawInputBuffer.restype = W.UINT
    user32.GetRawInputData.argtypes = [W.HANDLE, W.UINT, ctypes.c_void_p, ctypes.POINTER(W.UINT), W.UINT]
    user32.GetRawInputData.restype = W.UINT
    user32.MsgWaitForMultipleObjectsEx.argtypes = [W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.DWORD]
    user32.MsgWaitForMultipleObjectsEx.restype = W.DWORD
    user32.PeekMessageW.argtypes = [ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT, W.UINT]
    user32.PeekMessageW.restype = W.BOOL
    user32.TranslateMessage.argtypes = [ctypes.POINTER(W.MSG)]
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(W.MSG)]
    user32.DispatchMessageW.restype = LRESULT
    kernel32.GetModuleHandleW.argtypes = [W.LPCWSTR]
    kernel32.GetModuleHandleW.restype = W.HMODULE


def _err(what: str) -> str:
    return f"{what} failed (Windows error {ctypes.get_last_error()})"


class WindowsRawInputCapture(CaptureBase):
    backend_name = "Windows Raw Input (buffered drain, per-wake timestamp)"
    simulated = False

    def __init__(self) -> None:
        super().__init__()
        if not IS_WINDOWS:
            raise CaptureError("Windows Raw Input is only available on Windows.")
        self._ready = threading.Event()
        self._start_error: Optional[str] = None
        self._wndproc = None   # keep the callback alive while the window exists

    def start(self, selected_handle: Optional[int]) -> None:
        if self.running:
            return
        self._reset(selected_handle)
        self._ready.clear()
        self._start_error = None
        self._thread = threading.Thread(target=self._run, name="mousescope-capture", daemon=True)
        self._thread.start()
        if not self._ready.wait(3.0):
            self._stop.set()
            raise CaptureError("Capture thread did not start in time.")
        if self._start_error:
            self._thread.join(timeout=2)
            self._thread = None
            raise CaptureError(self._start_error)

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)
        self._thread = None

    # ---- capture thread ----------------------------------------------------------------------
    def _run(self) -> None:
        hinst = kernel32.GetModuleHandleW(None)
        cls_name = f"MouseScopeCapture{id(self):x}"
        hwnd = None
        registered = False

        def wndproc(h, msg, wparam, lparam):
            if msg == WM_INPUT_DEVICE_CHANGE:
                self._on_device_change(wparam, lparam)
                return 0
            return user32.DefWindowProcW(h, msg, wparam, lparam)

        self._wndproc = WNDPROC(wndproc)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = hinst
        wc.lpszClassName = cls_name
        try:
            if not user32.RegisterClassExW(ctypes.byref(wc)):
                self._start_error = _err("RegisterClassExW")
                return
            # A plain hidden top-level window (never shown). It must belong to THIS thread,
            # because Raw Input is queued to the thread that owns hwndTarget.
            hwnd = user32.CreateWindowExW(0, cls_name, "MouseScope capture", 0, 0, 0, 0, 0,
                                          None, None, hinst, None)
            if not hwnd:
                self._start_error = _err("CreateWindowExW")
                return
            rid = RAWINPUTDEVICE(0x01, 0x02, RIDEV_INPUTSINK | RIDEV_DEVNOTIFY, hwnd)
            if not user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(RAWINPUTDEVICE)):
                self._start_error = _err("RegisterRawInputDevices")
                return
            registered = True
            self._ready.set()
            self._loop()
        except Exception as exc:  # never leave the UI waiting
            self._start_error = self._start_error or f"Capture error: {exc!r}"
            self._note_error(self._start_error)
        finally:
            if registered:
                rid = RAWINPUTDEVICE(0x01, 0x02, RIDEV_REMOVE, None)
                user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(RAWINPUTDEVICE))
            if hwnd:
                user32.DestroyWindow(hwnd)
            user32.UnregisterClassW(cls_name, hinst)
            self._ready.set()

    def _loop(self) -> None:
        buf = (ctypes.c_uint64 * (BUFFER_RECORDS * records.MOUSE_RECORD_SIZE // 8))()   # 8-byte aligned
        buf_bytes = ctypes.sizeof(buf)
        one = (ctypes.c_uint64 * 8)()                                                   # 64 bytes
        msg = W.MSG()
        size = W.UINT(0)
        hdr = records.HEADER_SIZE
        mask = QS_RAWINPUT | QS_POSTMESSAGE | QS_SENDMESSAGE | QS_ALLPOSTMESSAGE
        perf = time.perf_counter_ns

        while not self._stop.is_set():
            r = user32.MsgWaitForMultipleObjectsEx(0, None, 20, mask, MWMO_INPUTAVAILABLE)
            t_wake = perf()                      # timestamp point: immediately after waking
            if r == WAIT_FAILED:
                self._note_error(_err("MsgWaitForMultipleObjectsEx"))
                time.sleep(0.01)
                continue

            parts, bad = [], 0
            # 1) buffered drain (bounded so a flood can't starve the stop check)
            for _ in range(16):
                size.value = buf_bytes
                n = user32.GetRawInputBuffer(buf, ctypes.byref(size), hdr)
                if n == UINT_ERROR:
                    self._note_error(_err("GetRawInputBuffer"))
                    break
                if n == 0:
                    break
                raw, b = records.walk_buffer(buf, n)
                parts.append(raw)
                bad += b
            # 2) fallback: any WM_INPUT the buffer didn't consume
            msg_raw = []
            while user32.PeekMessageW(ctypes.byref(msg), None, WM_INPUT, WM_INPUT, PM_REMOVE):
                size.value = ctypes.sizeof(one)
                got = user32.GetRawInputData(msg.lParam, RID_INPUT, one, ctypes.byref(size), hdr)
                if got != UINT_ERROR and got >= records.MOUSE_RECORD_SIZE:
                    raw, b = records.walk_buffer(one, 1)
                    msg_raw.append(raw)
                    bad += b
                user32.DispatchMessageW(ctypes.byref(msg))   # lets DefWindowProc clean up
            # 3) everything else (device arrival/removal, etc.)
            for lo, hi in ((0, WM_INPUT - 1), (WM_INPUT + 1, 0xFFFFFFFF)):
                while user32.PeekMessageW(ctypes.byref(msg), None, lo, hi, PM_REMOVE):
                    if msg.message == WM_INPUT_DEVICE_CHANGE:
                        self._on_device_change(msg.wParam, msg.lParam)
                        continue
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))

            if parts or msg_raw:
                if msg_raw and not parts:
                    allraw = np.concatenate(msg_raw)
                    path = records.PATH_MESSAGE
                else:
                    allraw = np.concatenate(parts + msg_raw) if len(parts) + len(msg_raw) > 1 else parts[0]
                    path = records.PATH_BUFFER
                self.deliver(allraw, t_wake, path, bad)
                if msg_raw and parts:
                    with self._lock:
                        self._counters.message_path_records += sum(len(m) for m in msg_raw)
            elif bad:
                self.deliver(records.walk_buffer(b"", 0)[0], t_wake, records.PATH_BUFFER, bad)

    def _on_device_change(self, wparam, lparam) -> None:
        handle = int(lparam or 0)
        kind = "arrival" if int(wparam) == GIDC_ARRIVAL else "removal" if int(wparam) == GIDC_REMOVAL else "change"
        self._note_device_event(time.perf_counter_ns(), kind, handle)

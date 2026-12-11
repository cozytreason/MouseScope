"""Find mice that Windows exposes through Raw Input, and describe them honestly.

Identity comes from evidence, not names: interface path, VID:PID, ContainerId and the
parent-device chain. Connection mode is only stated when there is evidence for it;
a USB receiver is never called "wired".
"""

from __future__ import annotations

import ctypes
import hashlib
import re
import sys
from dataclasses import dataclass, field
from typing import Optional

from . import winprops

IS_WINDOWS = sys.platform == "win32"

# Verified in BatteryBar against Razer Synapse on the owner's hardware (2026-12-11).
RAZER_VID = 0x1532
KNOWN = {
    (RAZER_VID, 0x00DE): ("Razer Viper V3 Pro SE", "Wired USB (cable)"),
    (RAZER_VID, 0x00DF): ("Razer Viper V3 Pro SE", "Proprietary 2.4 GHz (HyperSpeed dongle)"),
    (RAZER_VID, 0x00B4): ("Razer Naga V2 HyperSpeed", "Proprietary 2.4 GHz (HyperSpeed receiver)"),
    # Bluetooth LE: 0x068E is Razer's Bluetooth vendor ID. Identified by the owner with Identify (2026-12-12).
    (0x068E, 0x00B5): ("Razer Naga V2 HyperSpeed", "Bluetooth"),
}

BT_SERVICE_IDS = ("00001124-0000-1000-8000-00805F9B34FB", "00001812-0000-1000-8000-00805F9B34FB")


@dataclass
class MouseDevice:
    handle: int
    path: str
    name: str
    connection: str
    vid: Optional[int] = None
    pid: Optional[int] = None
    interface: Optional[str] = None           # e.g. "MI_00" / "Col01"
    container_id: Optional[str] = None
    buttons: Optional[int] = None
    has_hwheel: Optional[bool] = None
    driver_sample_rate: Optional[int] = None   # RID_DEVICE_INFO_MOUSE.dwSampleRate (usually meaningless)
    evidence: list = field(default_factory=list)
    simulated: bool = False

    @property
    def usb_id(self) -> str:
        return f"{self.vid:04X}:{self.pid:04X}" if self.vid is not None and self.pid is not None else "unknown ID"

    @property
    def short_connection(self) -> str:
        c = self.connection
        if c.startswith("Wired"):
            return "Wired USB"
        if "(" in c and c.startswith("Proprietary"):
            return c[c.index("(") + 1:].rstrip(")")
        return c.split(" (")[0]

    @property
    def label(self) -> str:
        bits = [self.name] if self.simulated else [self.name, self.short_connection]
        if self.interface:
            bits.append(self.interface)
        return f"{' · '.join(bits)}  ({self.usb_id})" if not self.simulated else self.name

    @property
    def stable_key(self) -> str:
        """Session-to-session identity (handles change on reconnect)."""
        basis = self.container_id or self.path
        return hashlib.sha1(f"{basis}|{self.interface}".encode()).hexdigest()[:12]


def parse_ids(path: str) -> tuple[Optional[int], Optional[int], Optional[str]]:
    up = path.upper()
    m = re.search(r"VID_([0-9A-F]{4}).*?PID_([0-9A-F]{4})", up)
    if not m:  # Bluetooth HID: ..._VID&0002046D_PID&B023 or VID&02xxxx
        m = re.search(r"VID&[0-9A-F]{0,4}?([0-9A-F]{4})_PID&([0-9A-F]{4})", up)
    vid = int(m.group(1), 16) if m else None
    pid = int(m.group(2), 16) if m else None
    iface = re.search(r"(MI_[0-9A-F]{2})", up)
    col = re.search(r"(COL[0-9A-F]{2})", up)
    parts = [x.group(1) for x in (iface, col) if x]
    return vid, pid, (" ".join(parts) or None)


def classify(path: str, ancestor_ids: list[str], vid: Optional[int], pid: Optional[int]) -> tuple[str, list[str]]:
    """Return (connection label, evidence lines)."""
    up = path.upper()
    chain = " ".join(a.upper() for a in ancestor_ids)
    own = ancestor_ids[0].upper() if ancestor_ids else ""
    if "RDP_MOU" in up or up.startswith("\\\\?\\ROOT#") or own.startswith("ROOT\\"):
        return "Virtual", ["interface path is a root/virtual device"]
    if any(s in up for s in BT_SERVICE_IDS) or "BTHENUM" in chain or "BTHLE" in chain:
        return "Bluetooth", ["Bluetooth HID service or BTHENUM/BTHLE in the device chain"]
    if vid is not None and (vid, pid) in KNOWN:
        return KNOWN[(vid, pid)][1], [f"USB ID {vid:04X}:{pid:04X} in MouseScope's verified Razer list"]
    if "USB\\" in chain or "#VID_" in up:
        return "USB (cable or wireless receiver: not distinguishable)", ["USB parent device found"]
    if up.startswith("\\\\?\\HID#") and "VID" not in up:
        return "Internal (not USB or Bluetooth)", ["no USB or Bluetooth IDs in the device path"]
    return "Unknown", []


def _name_for(vid, pid, ancestors, path: str = "") -> str:
    if vid is not None and (vid, pid) in KNOWN:
        return KNOWN[(vid, pid)][0]
    for _iid, nm in ancestors:
        if nm and "hid-compliant" not in nm.lower() and not nm.lower().startswith("bluetooth le service"):
            return nm
    m = re.match(r"\\\\\?\\HID#([A-Z0-9]+)&", path.upper())
    if vid is None and m:
        return f"Built-in pointing device {m.group(1)} (e.g. touchpad)"
    return "Mouse (name not reported)"


if IS_WINDOWS:
    from ctypes import wintypes as W

    _u32 = ctypes.WinDLL("user32", use_last_error=True)

    class RAWINPUTDEVICELIST(ctypes.Structure):
        _fields_ = [("hDevice", W.HANDLE), ("dwType", W.DWORD)]

    class RID_DEVICE_INFO_MOUSE(ctypes.Structure):
        _fields_ = [("dwId", W.DWORD), ("dwNumberOfButtons", W.DWORD),
                    ("dwSampleRate", W.DWORD), ("fHasHorizontalWheel", W.BOOL)]

    class RID_DEVICE_INFO(ctypes.Structure):
        _fields_ = [("cbSize", W.DWORD), ("dwType", W.DWORD), ("mouse", RID_DEVICE_INFO_MOUSE),
                    ("_pad", ctypes.c_byte * 8)]   # union is 24 bytes (keyboard variant)

    _u32.GetRawInputDeviceList.argtypes = [ctypes.c_void_p, ctypes.POINTER(W.UINT), W.UINT]
    _u32.GetRawInputDeviceList.restype = W.UINT
    _u32.GetRawInputDeviceInfoW.argtypes = [W.HANDLE, W.UINT, ctypes.c_void_p, ctypes.POINTER(W.UINT)]
    _u32.GetRawInputDeviceInfoW.restype = W.UINT

RIDI_DEVICENAME = 0x20000007
RIDI_DEVICEINFO = 0x2000000B
RIM_TYPEMOUSE = 0


def _device_name(h) -> str:
    n = W.UINT(0)
    _u32.GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, None, ctypes.byref(n))
    if n.value == 0:
        return ""
    buf = ctypes.create_unicode_buffer(n.value + 1)
    if _u32.GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, buf, ctypes.byref(n)) == 0xFFFFFFFF:
        return ""
    return buf.value


def _device_info(h) -> Optional["RID_DEVICE_INFO"]:
    info = RID_DEVICE_INFO()
    info.cbSize = ctypes.sizeof(RID_DEVICE_INFO)
    n = W.UINT(ctypes.sizeof(RID_DEVICE_INFO))
    got = _u32.GetRawInputDeviceInfoW(h, RIDI_DEVICEINFO, ctypes.byref(info), ctypes.byref(n))
    return info if got not in (0, 0xFFFFFFFF) else None


def list_mice() -> list[MouseDevice]:
    """All Raw Input mouse devices. Empty list off Windows."""
    if not IS_WINDOWS:
        return []
    size = ctypes.sizeof(RAWINPUTDEVICELIST)
    for _ in range(3):   # the list can change between the two calls
        count = W.UINT(0)
        _u32.GetRawInputDeviceList(None, ctypes.byref(count), size)
        arr = (RAWINPUTDEVICELIST * max(count.value, 1))()
        got = _u32.GetRawInputDeviceList(arr, ctypes.byref(count), size)
        if got != 0xFFFFFFFF:
            break
    else:
        return []
    out = []
    for i in range(got):
        d = arr[i]
        if d.dwType != RIM_TYPEMOUSE:
            continue
        handle = int(d.hDevice or 0)
        path = _device_name(d.hDevice)
        vid, pid, iface = parse_ids(path)
        iid = winprops.path_to_instance_id(path) if path else None
        anc = winprops.ancestors(iid)
        conn, evidence = classify(path, [a for a, _ in anc], vid, pid)
        info = _device_info(d.hDevice)
        out.append(MouseDevice(
            handle=handle, path=path, name=_name_for(vid, pid, anc, path), connection=conn,
            vid=vid, pid=pid, interface=iface, container_id=winprops.container_id(iid),
            buttons=int(info.mouse.dwNumberOfButtons) if info else None,
            has_hwheel=bool(info.mouse.fHasHorizontalWheel) if info else None,
            driver_sample_rate=int(info.mouse.dwSampleRate) if info else None,
            evidence=evidence))
    # Known mice first, then the rest; virtual last.
    out.sort(key=lambda m: (m.connection == "Virtual", (m.vid, m.pid) not in KNOWN, m.name, m.interface or ""))
    return out


def present_handles() -> Optional[set[int]]:
    """Handles of all Raw Input devices right now (cheap; used to notice a removed mouse).
    None if the list can't be read."""
    if not IS_WINDOWS:
        return None
    size = ctypes.sizeof(RAWINPUTDEVICELIST)
    count = W.UINT(0)
    _u32.GetRawInputDeviceList(None, ctypes.byref(count), size)
    arr = (RAWINPUTDEVICELIST * (count.value + 8))()
    count.value += 8
    got = _u32.GetRawInputDeviceList(arr, ctypes.byref(count), size)
    if got == 0xFFFFFFFF:
        return None
    return {int(arr[i].hDevice or 0) for i in range(got)}


def simulated_device() -> MouseDevice:
    from .mock import MOCK_HANDLE
    return MouseDevice(handle=MOCK_HANDLE, path="(simulated)", name="Simulated mouse (demo data, not a real device)",
                       connection="Simulated", simulated=True,
                       evidence=["generated by MouseScope; never physical evidence"])

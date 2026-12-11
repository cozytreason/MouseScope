"""Raw Input record layout and parsing. Platform-neutral, so it can be unit-tested anywhere.

A Windows x64 RAWINPUT for a mouse is 48 bytes:
    RAWINPUTHEADER (24): dwType u32, dwSize u32, hDevice ptr, wParam ptr
    RAWMOUSE       (24): usFlags u16, pad, usButtonFlags u16, usButtonData *signed* i16,
                         ulRawButtons u32, lLastX i32, lLastY i32, ulExtraInformation u32
See docs/WINDOWS_APIS.md section 2.
"""

from __future__ import annotations

import struct

import numpy as np

RIM_TYPEMOUSE = 0
HEADER_SIZE = 24
MOUSE_RECORD_SIZE = 48

# RAWMOUSE.usFlags
MOUSE_MOVE_ABSOLUTE = 0x01
MOUSE_VIRTUAL_DESKTOP = 0x02
MOUSE_ATTRIBUTES_CHANGED = 0x04
MOUSE_MOVE_NOCOALESCE = 0x08

# RAWMOUSE.usButtonFlags
BUTTON_FLAGS = {
    "Left": (0x0001, 0x0002),
    "Right": (0x0004, 0x0008),
    "Middle": (0x0010, 0x0020),
    "Back (X1)": (0x0040, 0x0080),
    "Forward (X2)": (0x0100, 0x0200),
}
RI_MOUSE_WHEEL = 0x0400
RI_MOUSE_HWHEEL = 0x0800
ANY_BUTTON_MASK = 0x03FF

RAW_DTYPE = np.dtype({
    "names": ["dwType", "dwSize", "hDevice", "wParam", "usFlags", "usButtonFlags",
              "usButtonData", "ulRawButtons", "lLastX", "lLastY", "ulExtra"],
    "formats": ["<u4", "<u4", "<u8", "<u8", "<u2", "<u2", "<i2", "<u4", "<i4", "<i4", "<u4"],
    "offsets": [0, 4, 8, 16, 24, 28, 30, 32, 36, 40, 44],
    "itemsize": MOUSE_RECORD_SIZE,
})

# How a record reached MouseScope
PATH_BUFFER = 0    # GetRawInputBuffer
PATH_MESSAGE = 1   # WM_INPUT + GetRawInputData (fallback)
PATH_MOCK = 2      # simulated, never physical evidence

# One observed record for the selected device (32 bytes).
# t_ns is MouseScope's QueryPerformanceCounter reading taken when the capture loop woke.
# batch_n = number of records (from ANY mouse) read in that wake-up. batch_n == 1 means the
# timestamp belongs to this record alone ("individual" quality); otherwise it is a batch timestamp.
EVENT_DTYPE = np.dtype([
    ("t_ns", "<i8"), ("batch_id", "<u4"), ("batch_n", "<u2"), ("path", "u1"), ("_pad", "u1"),
    ("flags", "<u2"), ("btn", "<u2"), ("wheel", "<i2"), ("_pad2", "<u2"),
    ("dx", "<i4"), ("dy", "<i4"),
])


def pack_mouse_record(h_device: int, dx: int = 0, dy: int = 0, flags: int = 0,
                      button_flags: int = 0, button_data: int = 0) -> bytes:
    """Build one 48-byte RAWINPUT exactly as Windows x64 lays it out (used by tests and the mock)."""
    header = struct.pack("<IIQQ", RIM_TYPEMOUSE, MOUSE_RECORD_SIZE, h_device, 0)
    mouse = struct.pack("<HxxHhIiiI", flags, button_flags, button_data, 0, dx, dy, 0)
    return header + mouse


def walk_buffer(buf, n: int) -> tuple[np.ndarray, int]:
    """Return the mouse records among the first n RAWINPUT blocks in buf, plus a count of
    non-mouse or malformed blocks. Fast path when every block is a 48-byte mouse record."""
    if n <= 0:
        return np.empty(0, RAW_DTYPE), 0
    mv = memoryview(buf).cast("B")
    if len(mv) >= n * MOUSE_RECORD_SIZE:
        arr = np.frombuffer(mv, RAW_DTYPE, count=n)
        if bool(np.all(arr["dwSize"] == MOUSE_RECORD_SIZE)) and bool(np.all(arr["dwType"] == RIM_TYPEMOUSE)):
            return arr.copy(), 0
    # Slow path: walk block by block like NEXTRAWINPUTBLOCK (8-byte alignment on x64).
    keep, bad, off = [], 0, 0
    for _ in range(n):
        if off + HEADER_SIZE > len(mv):
            bad += 1
            break
        dw_type, dw_size = struct.unpack_from("<II", mv, off)
        if dw_type == RIM_TYPEMOUSE and dw_size >= MOUSE_RECORD_SIZE and off + MOUSE_RECORD_SIZE <= len(mv):
            keep.append(bytes(mv[off:off + MOUSE_RECORD_SIZE]))
        else:
            bad += 1
        if dw_size == 0:
            break
        off += (dw_size + 7) & ~7
    raw = np.frombuffer(b"".join(keep), RAW_DTYPE).copy() if keep else np.empty(0, RAW_DTYPE)
    return raw, bad


def to_events(raw: np.ndarray, t_ns: int, batch_id: int, batch_n: int, path: int,
              selected_handle: int) -> tuple[np.ndarray, int, int]:
    """Keep only records from selected_handle. Returns (events, n_other_device, n_unidentified)."""
    h = raw["hDevice"]
    unident = h == 0
    mine = h == np.uint64(selected_handle & 0xFFFFFFFFFFFFFFFF)
    sel = raw[mine]
    ev = np.zeros(len(sel), EVENT_DTYPE)
    ev["t_ns"] = t_ns
    ev["batch_id"] = batch_id
    ev["batch_n"] = min(batch_n, 65535)
    ev["path"] = path
    ev["flags"] = sel["usFlags"]
    ev["btn"] = sel["usButtonFlags"]
    ev["wheel"] = sel["usButtonData"]
    ev["dx"] = sel["lLastX"]
    ev["dy"] = sel["lLastY"]
    n_unident = int(unident.sum())
    return ev, int(len(raw) - len(sel) - n_unident), n_unident


def other_device_breakdown(raw: np.ndarray, selected_handle: int) -> dict[int, tuple[int, int, int, int]]:
    """For records NOT from the selected device: handle -> (records, movement records, sum dx, sum dy)."""
    other = raw[raw["hDevice"] != np.uint64(selected_handle & 0xFFFFFFFFFFFFFFFF)]
    out = {}
    for h in np.unique(other["hDevice"]):
        sub = other[other["hDevice"] == h]
        mv = (sub["lLastX"] != 0) | (sub["lLastY"] != 0)
        out[int(h)] = (int(len(sub)), int(mv.sum()), int(sub["lLastX"].sum()), int(sub["lLastY"].sum()))
    return out


def movement_counts_by_handle(raw: np.ndarray) -> dict[int, int]:
    """Movement-containing record counts per device handle (used by 'Identify')."""
    moving = raw[(raw["lLastX"] != 0) | (raw["lLastY"] != 0)]
    if len(moving) == 0:
        return {}
    handles, counts = np.unique(moving["hDevice"], return_counts=True)
    return {int(h): int(c) for h, c in zip(handles, counts)}

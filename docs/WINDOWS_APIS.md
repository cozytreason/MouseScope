# Windows APIs: Raw Input research (Phase 0)

Status markers: **[doc]** = taken from Microsoft documentation; **[reported]** = taken from
secondary sources and needs confirming on hardware; **[computed]** = checked in Phase 0 on an
x86-64 Python with equivalent ctypes types (must be re-checked on Windows x64 in Phase 1);
**[to verify]** = hypothesis for Phase 1.

## 1. Registration

```
RAWINPUTDEVICE { usUsagePage = 0x01 (Generic Desktop), usUsage = 0x02 (Mouse),
                 dwFlags = RIDEV_DEVNOTIFY, hwndTarget = <MouseScope's capture window> }
```

- Mouse only. Keyboard (0x01/0x06) is never registered. No `RIDEV_PAGEONLY` (it would pull in joysticks and other devices).
- `RIDEV_DEVNOTIFY` (0x2000) gives `WM_INPUT_DEVICE_CHANGE` on arrival and removal **[doc]**.
- **Not** `RIDEV_NOLEGACY`: it suppresses legacy mouse messages for our window **[doc]**, which we don't need and which would make the window awkward to use.
- `RIDEV_INPUTSINK` **is used (revised in Phase 1, D5)**: the target is a hidden window owned by the capture thread, which never has focus itself. Capture exists only between Start and Stop; focus loss of the MouseScope window is logged and makes the session Limited.
- Stop = register again with `RIDEV_REMOVE` and `hwndTarget = NULL` (otherwise the call fails **[doc]**), then destroy the window.

## 2. The structures (x64)

| Structure | Size | Notes |
|---|---:|---|
| `RAWINPUTHEADER` | 24 B | `dwType` u32, `dwSize` u32, `hDevice` HANDLE (8), `wParam` (8) |
| `RAWMOUSE` | 24 B | `usFlags` u16 @0, (pad), `usButtonFlags` u16 @4, `usButtonData` u16 @6, `ulRawButtons` u32 @8, `lLastX` i32 @12, `lLastY` i32 @16, `ulExtraInformation` u32 @20 |
| `RAWINPUT` (mouse) | **48 B**, mouse data at offset 24 | **[computed]**; agrees with Microsoft's WOW64 example placing the data at `16+8` **[doc]** |

Because a mouse record is a fixed 48 bytes (a multiple of 8, so `NEXTRAWINPUTBLOCK` alignment adds
no padding on x64), a whole buffer can be read with one NumPy structured dtype instead of a
Python loop. Every record's `dwType == RIM_TYPEMOUSE` and `dwSize == 48` will still be checked,
and if they ever disagree MouseScope falls back to walking the buffer record by record.

ctypes pitfalls to avoid: `ctypes.c_ulong` is 4 bytes on Windows but 8 on Linux, so use
`wintypes`/fixed-width types. `usButtonData` must be read as **signed 16-bit** for wheel deltas
(`ctypes.c_short` / NumPy `<i2`), otherwise −120 appears as 65,416. `lLastX/Y` are signed 32-bit.

## 3. Field interpretation

- `usFlags`: `MOUSE_MOVE_RELATIVE 0x00`, `MOUSE_MOVE_ABSOLUTE 0x01`, `MOUSE_VIRTUAL_DESKTOP 0x02`,
  `MOUSE_ATTRIBUTES_CHANGED 0x04`, `MOUSE_MOVE_NOCOALESCE 0x08` **[doc]**. With ABSOLUTE set, `lLastX/Y`
  are normalised 0–65,535 screen coordinates **[doc]**. They are excluded from movement analysis.
- `usButtonFlags`: L down/up `0x0001/0x0002`, R `0x0004/0x0008`, M `0x0010/0x0020`, X1 `0x0040/0x0080`,
  X2 `0x0100/0x0200`, vertical wheel `0x0400`, horizontal wheel `0x0800` **[doc]**. Several can be set in one record.
- Wheel: signed `usButtonData`. Positive = forward/right. Usually multiples of `WHEEL_DELTA` (120), but
  finer wheels may send smaller values **[doc]**. Raw values are stored; "notches" are derived, never assumed.
- Only 5 buttons exist in `RAWMOUSE`. The Naga's 12-button thumb grid is normally remapped by Synapse to
  keyboard keys or delivered on other HID collections. **MouseScope will not capture these**, and the UI
  will say "not observable through standard mouse input".
- `hDevice` can be 0 (commonly reported for input injected through `SendInput`/remote tools)
  **[reported]**. Such records are counted as *unidentified* and never assigned to a mouse.

## 4. Acquisition options compared

| | A. Message mode (`WM_INPUT` → `GetRawInputData`) | B. Buffered mode (`GetRawInputBuffer`) |
|---|---|---|
| Per-call cost | One Python window-procedure callback + one ctypes call per record | One ctypes call drains many records; parse with NumPy |
| Timestamps | One per record, taken at dequeue → `individual` quality when no backlog | One per batch → `batch` quality when n ≥ 2 |
| Throughput risk in Python | Rises with rate; the 8 kHz case is unproven | Low; designed for high rates (SDL and Godot use buffered reads **[reported]**) |
| Notes | `WM_INPUT` must reach `DefWindowProc` | Reads the **calling thread's** queue and removes the `WM_INPUT` messages it consumes **[doc]**; returns the record count, −1 on error |

**Recommended hybrid (one backend, not two):** a dedicated capture thread owns the window
and loops:

1. Wait with `MsgWaitForMultipleObjectsEx(QS_RAWINPUT …)` (no busy-spin).
2. Take `t = perf_counter_ns()` immediately on wake.
3. Drain with `GetRawInputBuffer` until it returns 0.
4. Each drain call's result becomes one batch. A batch of exactly 1 is `individual`-quality, n ≥ 2 is `batch`.
5. Pump any remaining non-input messages (`PeekMessage` / `DispatchMessage`), including `WM_INPUT_DEVICE_CHANGE`.

At 1,000 Hz with a responsive loop, most batches should have size 1, giving per-record timing
for free. At higher rates or under load, batches grow and the data **honestly** downgrades to
batch-level timing. The batch-size distribution is itself a capture-health metric.
Phase 1 must confirm this on hardware (hypothesis H1 in PHASE0_REPORT.md). If it fails,
fall back to plain message mode for timing tests.

## 5. Windows 11 background throttling (critical constraint)

Microsoft's 2023 change (Windows 11 22H2 configuration update, then broadly in the July 2023
cumulative update) **caps the message rate of background raw-mouse listeners**. A Microsoft
engineer gave the example of a 1,000 Hz mouse arriving as about 125 messages per second, each
carrying coalesced data **[reported]**. MouseTester-style foreground tools still show full rates **[reported]**.

Consequences for MouseScope:

- **The capture window must be the foreground window during a test.** A console program's text window
  belongs to `conhost`/Windows Terminal, **not** to our process, so "console only" capture would be
  throttled or receive nothing.
- Phase 1 therefore uses MouseScope's desktop window as the focused window (D2, D10). The test is marked Limited/Invalid if focus is lost
  (`WM_ACTIVATE`/`WM_KILLFOCUS` are logged as capture-health events).
- Coalesced records may combine several reports' movement. Treat `MOUSE_MOVE_NOCOALESCE` as informational.
- Windows 10 did not get this change **[reported]**, so behaviour may differ between OS versions.
  The OS build is recorded with every session.

## 6. Timing

- `time.perf_counter_ns()` uses QueryPerformanceCounter on Windows (per PEP 418) **[to verify]** with
  `time.get_clock_info("perf_counter")` on the owner's PC.
- QPC is monotonic, consistent across processors (±1 tick ordering ambiguity across threads), unaffected
  by wall-clock changes; its frequency is fixed at boot and is often 10 MHz (100 ns tick) on modern Windows **[doc]**.
  A QPC call costs tens to hundreds of cycles on a TSC-based system, or about 1 µs with a platform timer **[doc]**.
- Resolution ≠ accuracy **[doc]**. Python's own scheduling, the GIL and garbage collection add
  microseconds to milliseconds of jitter. This **host-side overhead must be measured on its own**
  (an idle loop timing test with no mouse input) before any interval statistic is shown.
- Timestamps are stored as integer nanoseconds (int64). No floating point in the capture path.
- `GetMessageTime` (1 ms resolution, 32-bit wrap) is not used.
- MouseScope will not change the timer resolution, process priority or power plan.

## 7. Device identity

1. `GetRawInputDeviceList` → handles of type `RIM_TYPEMOUSE`.
2. `GetRawInputDeviceInfoW(RIDI_DEVICENAME)` → interface path such as `\\?\HID#VID_1532&PID_00DF&MI_00#…#{GUID}`.
3. `GetRawInputDeviceInfoW(RIDI_DEVICEINFO)` → `RID_DEVICE_INFO_MOUSE` (button count, sample rate field,
   which is usually meaningless, so it's shown as "reported by driver" at most).
4. Path → device instance ID → **ContainerId** with cfgmgr32. **BatteryBar's `providers/winprops.py`
   already implements this, read-only and failure-safe. Reuse it** (same owner, same licence decision).
5. VID/PID parsing from the path, and connection-mode evidence: VID_1532 PIDs from BatteryBar's verified
   catalogue (see COMPATIBILITY.md); Bluetooth = an enumerator chain containing `BTHLE`/`BTHENUM`
   (walk parents with `CM_Get_Parent`); otherwise "Unknown". A USB receiver is **never** labelled "wired".
6. Handles are session-scoped: on `WM_INPUT_DEVICE_CHANGE (GIDC_REMOVAL)` for the bound handle, the session
   is interrupted. Re-arrival gets a new handle and needs a new session.
7. Multiple interfaces of one mouse (e.g. a receiver exposing several mouse collections) are kept as
   separate sources by default. Combining them is an explicit user choice that is recorded in the session.

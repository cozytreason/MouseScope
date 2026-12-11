import ctypes

import numpy as np

from mousescope.acquisition import records as r


def test_record_layout_matches_windows_x64():
    # Independent ctypes model of the x64 structures, using fixed-width types.
    class H(ctypes.Structure):
        _fields_ = [("dwType", ctypes.c_uint32), ("dwSize", ctypes.c_uint32),
                    ("hDevice", ctypes.c_uint64), ("wParam", ctypes.c_uint64)]

    assert ctypes.sizeof(H) == 24
    assert r.RAW_DTYPE.itemsize == 48
    assert len(r.pack_mouse_record(1)) == 48
    assert r.RAW_DTYPE.fields["usButtonFlags"][1] == 24 + 4
    assert r.RAW_DTYPE.fields["lLastX"][1] == 24 + 12
    assert r.EVENT_DTYPE.itemsize == 32


def test_signed_values_and_flags_round_trip():
    b = r.pack_mouse_record(0x1234, dx=-7, dy=300000, button_flags=r.RI_MOUSE_WHEEL | 0x0001,
                            button_data=-120)
    raw, bad = r.walk_buffer(b, 1)
    assert bad == 0
    assert raw["hDevice"][0] == 0x1234
    assert raw["lLastX"][0] == -7 and raw["lLastY"][0] == 300000
    assert raw["usButtonData"][0] == -120          # not 65416
    assert raw["usButtonFlags"][0] == 0x0401       # wheel and left-down in ONE record


def test_filtering_by_device_and_batch_size():
    blob = b"".join([r.pack_mouse_record(10, 1, 0), r.pack_mouse_record(20, 2, 0),
                     r.pack_mouse_record(0, 3, 0), r.pack_mouse_record(10, 4, 0)])
    raw, _ = r.walk_buffer(blob, 4)
    ev, other, unident = r.to_events(raw, t_ns=999, batch_id=5, batch_n=4, path=r.PATH_BUFFER, selected_handle=10)
    assert list(ev["dx"]) == [1, 4]
    assert other == 1 and unident == 1
    assert set(ev["batch_n"]) == {4} and set(ev["t_ns"]) == {999}


def test_slow_path_skips_non_mouse_blocks():
    keyboard_like = (1).to_bytes(4, "little") + (40).to_bytes(4, "little") + bytes(32)   # 40 bytes, aligned to 40
    blob = r.pack_mouse_record(10, 5, 5) + keyboard_like + r.pack_mouse_record(10, 6, 6)
    raw, bad = r.walk_buffer(blob, 3)
    assert bad == 1
    assert list(raw["lLastX"]) == [5, 6]


def test_movement_counts_by_handle_ignores_still_records():
    blob = b"".join([r.pack_mouse_record(7, 1, 0), r.pack_mouse_record(7, 0, 0),
                     r.pack_mouse_record(9, 0, -1)])
    raw, _ = r.walk_buffer(blob, 3)
    assert r.movement_counts_by_handle(raw) == {7: 1, 9: 1}


def test_empty_buffer():
    raw, bad = r.walk_buffer(b"", 0)
    assert len(raw) == 0 and bad == 0
    assert np.dtype(raw.dtype) == r.RAW_DTYPE


def test_other_device_breakdown():
    blob = b"".join([r.pack_mouse_record(10, 1, 0), r.pack_mouse_record(20, 5, -2),
                     r.pack_mouse_record(20, 0, 0), r.pack_mouse_record(0, 3, 3)])
    raw, _ = r.walk_buffer(blob, 4)
    b = r.other_device_breakdown(raw, 10)
    assert b == {20: (2, 1, 5, -2), 0: (1, 1, 3, 3)}

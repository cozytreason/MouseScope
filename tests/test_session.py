import time

import numpy as np

from mousescope.acquisition import records as r
from mousescope.acquisition.device_discovery import classify, parse_ids, simulated_device
from mousescope.acquisition.mock import MOCK_HANDLE, MockCapture
from mousescope.core.session import Session, SessionConfig


def _session(warmup=1.0, rate=1000):
    cfg = SessionConfig(device=simulated_device(), configured_rate_hz=rate, duration_s=3.0,
                        warmup_s=warmup, backend="test", simulated=True)
    return Session(cfg, t_start_ns=0)


def _events(times, dx=1):
    ev = np.zeros(len(times), r.EVENT_DTYPE)
    ev["t_ns"] = times
    ev["batch_n"] = 1
    ev["dx"] = dx
    return ev


def test_warmup_records_are_kept_but_not_analysed():
    s = _session()
    s.add([_events(np.arange(0, 3_000_000_000, 1_000_000))])
    s.stop(3_000_000_000)
    out = s.summary(3_000_000_000)
    assert out["n_total"] == 3000
    assert out["n_warmup"] == 1000
    assert out["n_analysed"] == 2000
    assert abs(out["rate_hz"] - 1000) < 1
    assert out["sum_dx"] == 2000


def test_focus_loss_makes_rate_limited():
    s = _session()
    s.add([_events(np.arange(0, 3_000_000_000, 1_000_000))])
    s.focus(2_000_000_000, False)
    s.stop(3_000_000_000)
    out = s.summary(3_000_000_000)
    assert out["focus_lost"] == 1
    assert out["quality"]["rate"][0] == "Limited"


def test_report_and_csv(tmp_path):
    s = _session()
    s.add([_events(np.arange(0, 3_000_000_000, 1_000_000))])
    s.stop(3_000_000_000)
    from mousescope.acquisition.base import CaptureCounters
    text = s.report_text(s.summary(3_000_000_000), CaptureCounters(), {"os": "test"})
    assert "SIMULATED DATA" in text
    p = tmp_path / "x.csv"
    assert s.export_csv(str(p)) == 3000
    first = p.read_text().splitlines()[1]
    assert ",individual," in first and first.endswith(",raw_input_buffer")


def test_mock_runs_through_real_parser():
    m = MockCapture(rate_hz=1000)
    m.start(MOCK_HANDLE)
    time.sleep(0.5)
    m.stop()
    ev = np.concatenate(m.take())
    c = m.counters()
    assert 300 < len(ev) < 700
    assert c.records_selected == len(ev)
    assert set(np.unique(ev["path"])) == {r.PATH_MOCK}


def test_identify_mode_counts_movement_per_device():
    m = MockCapture(rate_hz=500)
    m.start(None)
    time.sleep(0.3)
    m.stop()
    assert m.take() == []
    assert m.counters().identify_counts.get(MOCK_HANDLE, 0) > 50


def test_device_id_parsing_and_classification():
    p = r"\\?\HID#VID_1532&PID_00DF&MI_00#7&2b1c&0&0000#{378de44c-56ef-11d1-bc8c-00a0c91405dd}"
    vid, pid, iface = parse_ids(p)
    assert (vid, pid, iface) == (0x1532, 0x00DF, "MI_00")
    conn, _ = classify(p, [], vid, pid)
    assert "2.4 GHz" in conn
    bt = r"\\?\HID#{00001124-0000-1000-8000-00805f9b34fb}_VID&00021532_PID&00b4#9&1&0000#{378de44c}"
    vid, pid, _ = parse_ids(bt)
    assert (vid, pid) == (0x1532, 0x00B4)
    assert classify(bt, [], vid, pid)[0] == "Bluetooth"       # Bluetooth wins over the Razer table
    unknown = r"\\?\HID#VID_046D&PID_C077#6&1#{x}"
    assert classify(unknown, ["HID\\VID_046D&PID_C077\\6&1", "USB\\VID_046D&PID_C077\\5&2"], 0x046D, 0xC077)[0] \
        .startswith("USB (cable or wireless receiver")
    assert classify(r"\\?\Root#RDP_MOU#0000#{x}", [], None, None)[0] == "Virtual"


def test_owner_pc_devices_from_t0():
    """Paths reported by the owner's Windows PC (T0, 2026-12-12)."""
    from mousescope.acquisition.device_discovery import _name_for
    viper = r"\\?\HID#VID_1532&PID_00DF&MI_01&Col02#8&6bf31eb&0&0001#{378de44c-56ef-11d1-bc8c-00a0c91405dd}"
    vid, pid, iface = parse_ids(viper)
    assert (vid, pid, iface) == (0x1532, 0x00DF, "MI_01 COL02")
    pad = r"\\?\HID#FTCS0038&Col01#4&396700d9&1&0000#{378de44c-56ef-11d1-bc8c-00a0c91405dd}"
    vid, pid, iface = parse_ids(pad)
    assert vid is None and iface == "COL01"
    assert classify(pad, [], None, None)[0] == "Internal (not USB or Bluetooth)"
    assert _name_for(None, None, [], pad).startswith("Built-in pointing device FTCS0038")


def test_focus_split_matches_owner_t5_shape():
    """1 kHz in front for 10 s, then 125 Hz in the background for 10 s."""
    s = _session(warmup=0)
    t = np.concatenate([np.arange(0, 10_000_000_000, 1_000_000), np.arange(10_000_000_000, 20_000_000_000, 8_000_000)])
    s.add([_events(t)])
    s.focus(10_000_000_000, False)
    s.stop(20_000_000_000)
    fs = s.summary(20_000_000_000)["focus_split"]
    assert abs(fs["focused_rate"] - 1000) < 1 and abs(fs["background_rate"] - 125) < 1
    assert abs(fs["focused_s"] - 10) < 1e-6 and abs(fs["background_s"] - 10) < 1e-6


def test_labels_show_connection_and_naga_bluetooth_is_known():
    from mousescope.acquisition.device_discovery import KNOWN, MouseDevice, classify, parse_ids
    bt = r"\\?\HID#{00001812-0000-1000-8000-00805f9b34fb}_Dev_VID&02068e_PID&00b5_REV&0001#9&1&0000#{x}"
    vid, pid, _ = parse_ids(bt)
    assert (vid, pid) == (0x068E, 0x00B5) and KNOWN[(vid, pid)][0] == "Razer Naga V2 HyperSpeed"
    conn, _ = classify(bt, [], vid, pid)
    d = MouseDevice(1, bt, KNOWN[(vid, pid)][0], conn, vid, pid, "COL01")
    assert d.label.startswith("Razer Naga V2 HyperSpeed · Bluetooth")
    wired = MouseDevice(2, "", "Razer Viper V3 Pro SE", "Wired USB (cable)", 0x1532, 0xDE, "MI_00")
    dongle = MouseDevice(3, "", "Razer Viper V3 Pro SE", "Proprietary 2.4 GHz (HyperSpeed dongle)", 0x1532, 0xDF, "MI_00")
    assert "Wired USB" in wired.label and "HyperSpeed dongle" in dongle.label

# HANDOFF

- **Version:** 0.0.0 (no code)
- **Approved phase:** Phase 0 only. **Phase 0 complete; awaiting owner approval for Phase 1.**
- **Last verified checkpoint:** tag `phase0-complete` (local repo created in a cloud workspace and delivered as a zip; not yet pushed or on the owner's PC)
- **Implemented features:** none. Planning documents only.
- **Acquisition backend (planned):** Raw Input, mouse usage 0x01/0x02, `RIDEV_DEVNOTIFY`, own window that must be in focus; buffered drain with a per-wake `perf_counter_ns` timestamp (see WINDOWS_APIS.md §4–5).
- **Timestamp semantics:** MEASUREMENT_METHODS.md §2.5 (individual / batch / unavailable).
- **Statistical methodology:** MSM-0.1 draft (MEASUREMENT_METHODS.md).
- **Hardware results:** none yet. Owner's mice: Viper V3 Pro SE (1532:00DE cable, 1532:00DF HyperSpeed dongle, max 1 kHz), Naga V2 HyperSpeed (1532:00B4 receiver; Bluetooth). IDs from BatteryBar, verified against Synapse.
- **Automated tests:** none (no code). Phase 0 checked the x64 RAWINPUT layout with ctypes on Linux x86-64: 24 + 24 = 48 bytes. Must be re-confirmed on Windows.
- **Performance measurements:** none.
- **Environment inspection:** the owner's Windows PC was **not reachable** during Phase 0 (desktop bridge offline), so Python version, Windows build and QPC frequency are unknown. `selftest` in Phase 1 collects them.
- **Known risks:** Win 11 background throttling (mitigated by D2); 8 kHz untestable without a HyperPolling dongle; Python per-record cost unmeasured; Naga extra buttons not observable.
- **Open owner decisions:** licence; whether to buy a HyperPolling dongle (later); repo name on GitHub; USB Sentinel repo location.
- **Next assignment:** Phase 1 as scoped in ROADMAP.md.
- **Restrictions:** no keyboard capture, no background recording, no hooks, no admin, no changes to mouse/OS settings, no fabricated results.

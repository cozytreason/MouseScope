# Phase 1 hardware tests (for the owner)

These tests decide whether Phase 1 is complete. Nothing has been tested on real hardware yet.
For each test, press **Copy results** (or copy the **Diagnostics** tab where asked) and paste
it back into the chat with the test ID. It takes about 20 minutes in total.

**During event-rate tests, don't press any buttons: clicking makes the movement uneven and lowers the rate.**

**Before you start**
- Close games and anything heavy. Laptop on mains power.
- Set the mouse up in Razer Synapse first, then minimise Synapse.
- Double-click `run.bat`. The first run installs things (1–2 minutes). The MouseScope window opens
  with a console window behind it. Leave the console open: it shows any error messages.
- **During every recording, keep the MouseScope window in front.** Don't click other windows.

| ID | Do this | Settings in MouseScope | Paste back |
|---|---|---|---|
| **T0** ✅ | Just open the app and go to **Diagnostics** | — | Done 2026-12-12 |
| **T1** ✅ | Viper on its **HyperSpeed dongle**, Synapse at **1000 Hz**. Click **Identify**, move the Viper for 3 s. Check it selected the Viper. Start; move in steady circles for the whole test | 1,000 Hz · 20 s · warm-up 2 s | Copy results |
| **T2** ✅ | Same mouse. Start, then move **only right** in slow strokes (lift and return). Repeat with only left, only toward you, only away | 1,000 Hz · 10 s each | Copy results ×4 (or the Σdx/Σdy lines) |
| **T3** ✅ | Start and **don't touch** the mouse | 1,000 Hz · 10 s | Copy results |
| **T4** ✅ (500 Hz) | Repeat T1 at Synapse **125 Hz** and **500 Hz** (change "Configured polling rate" to match) | 125 / 500 Hz · 20 s | Copy results ×2 |
| **T5** ✅ | Like T1, but halfway through **Alt+Tab to another window** and keep moving the mouse | 1,000 Hz · 20 s | Copy results |
| **T6** ✅ | Select the Viper, but move **the Naga** (leave the Viper still) | 1,000 Hz · 10 s | Copy results |
| **T7** ✅ | Viper on the **USB-C cable**. Press ↻, select it, repeat T1 | 1,000 Hz · 20 s | Copy results |
| **T8** ✅ | Naga on its **HyperSpeed receiver** at 1000 Hz, repeat T1 | 1,000 Hz · 20 s | Copy results |
| **T9** ✅ | Naga on **Bluetooth**, repeat T1 | Not stated · 20 s | Copy results |
| **T10** ❌→ retest on 0.2.2 | Start a 60 s test on the Viper dongle, then **unplug the dongle** after about 10 s | 1,000 Hz · 60 s | Screenshot or copy results |
| **T11** | With the Viper selected, record 10 s and press each button once, slowly: left, right, middle, back, forward. Then scroll 5 notches up and 5 down | Not stated · 20 s | Copy results |
| **T12** | Start/stop 10 short (5 s) sessions in a row, then open Task Manager → Details and note MouseScope's (python.exe) memory | 5 s | The memory figure + Diagnostics |
| **T13** ✅ | Repeat T1 with **Live charts** unticked | 1,000 Hz · 20 s | Copy results |
| **T14** | **CPI** tab: set your Synapse CPI, 20 cm, X axis. Do 5 trials along a ruler, then 5 on the Y axis | — | Copy results (includes the trials) |
| **T15** | **Buttons** tab: record 20 s and click left 10 times *slowly*, one at a time | Not stated · 20 s | Screenshot of the Buttons tab |

**What I'm looking for (no need to judge this yourself):**
- T1: does capture work at all, and what share of records get their own timestamp?
- T2: are the directions right? (Right = +dx, toward you = +dy)
- T3: does a still mouse give few records and no false alarms?
- T5: how big is the Windows 11 background slowdown on your PC?
- T6: is the other mouse kept out?
- T10: is the session marked Interrupted, with no crash?
- T11: do the button and wheel counts match what you did?
- T12: does memory stay stable?

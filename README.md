# MouseScope

**High-Fidelity Mouse Input Instrumentation and Performance Analysis Platform**
*Beyond the specifications.*

MouseScope is a planned free, open-source Windows tool that captures, analyses and reports
what Windows actually delivers from your mouse: event rate, timing consistency, movement,
buttons and scroll wheel. It also says clearly what software alone **cannot** measure.

> **Status: Phase 0 (investigation and planning) complete. There is no application code yet.**
> Phase 1, a console proof of concept, needs the owner's approval before work starts.

## What it will measure, and what it won't

| It will observe (software-side) | It cannot measure on its own |
|---|---|
| Raw Input records Windows delivers to MouseScope | Physical USB polling timing |
| Observed event rate and observed delivery intervals | Wireless radio timing, packet loss, interference |
| Relative movement counts, button transitions, wheel deltas | Absolute click or motion latency |
| Estimated CPI from guided ruler trials | Sensor-internal behaviour |

The full vocabulary is in [docs/MEASUREMENT_METHODS.md](docs/MEASUREMENT_METHODS.md).

## Planning documents

| Document | Purpose |
|---|---|
| [docs/PHASE0_REPORT.md](docs/PHASE0_REPORT.md) | **Start here.** Feasibility findings, recommendations, open questions, Phase 1 proposal |
| [docs/MEASUREMENT_METHODS.md](docs/MEASUREMENT_METHODS.md) | Terminology, eligibility rules, formulas, quality classes |
| [docs/WINDOWS_APIS.md](docs/WINDOWS_APIS.md) | Raw Input, structure layout, acquisition modes, timing, device identity |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Minimal architecture, event and session models, buffering, capture health |
| [docs/TEST_PROTOCOLS.md](docs/TEST_PROTOCOLS.md) | Event-rate protocol and the physical test matrix for the owner's mice |
| [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) | What is known (and not yet verified) about each mouse |
| [docs/PERFORMANCE.md](docs/PERFORMANCE.md) | How CPU, memory and capture overhead will be measured |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Staged phases, console first |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decision log |
| [docs/HANDOFF.md](docs/HANDOFF.md) | Current state for the next development session |

## Principles

Local only, no accounts, no telemetry. It records only while you've started a test. It never
captures keyboard input, never modifies input, mouse settings or firmware, and never touches
games. Measurements are never fabricated, and simulated data is always labelled as simulated.

## Licence

Not chosen yet (owner decision pending; BatteryBar uses MIT).

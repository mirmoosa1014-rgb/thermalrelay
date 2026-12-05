# ThermalRelay

**A synthetic processor thermal-control lab: spend less energy without losing the deadline.**

ThermalRelay fits a tiny thermal-response model locally, then compares a deadline-aware frequency controller against fixed-speed and thermostat baselines on identical workloads. The paper-cut interactive demo lets you scrub through heat, clock speed, and queued work—including a case where learned control loses.

## Problem Statement

A processor can finish jobs quickly by running at a high clock, but the associated power can heat the chip. Throttling protects a temperature target at the cost of slower work. Can a model learned from telemetry select a lower clock while still meeting arriving jobs' deadlines? What happens when cooling, ambient temperature, or workload intensity changes?

This project investigates that tradeoff in a **single-node synthetic RC simulation**, not a physical processor. All workloads and telemetry are generated locally. No hardware was built, no external dataset was collected, and no cloud service or paid API is used.

![Interactive paper-cut chip replay](docs/images/demo-desktop.png)

## Run locally

Python 3.11+ is sufficient for the simulator, training, tests, and interactive server. No Python package installation is required for these steps. Run commands from the repository root.

```sh
git clone https://github.com/mirmoosa1014-rgb/thermalrelay.git
cd thermalrelay
python3 -m unittest discover -s tests -v
python3 -m thermalrelay.server
```

Open **http://127.0.0.1:8769**. Stop with Ctrl+C. If the port is occupied, use `--port 8770`. The server binds only to loopback and is intended for local use. The committed model and recorded experiment work immediately. An invalid or missing model stops startup rather than silently substituting a controller.

Choose a workload and integer seed, replay, switch controller, and scrub the timeline. JSON export includes all three histories, the trace hash, and the frozen tuning parameters. Editing inputs or a failed replay disables export until a successful run. The overload button restores the documented failure case.

## Reproduce the evidence

```sh
# Small training/tuning/evaluation smoke run; separate output directory
python3 -m thermalrelay.experiment --quick
# Full experiment: 96 held-out scenarios, three policies each
python3 -m thermalrelay.experiment
# Optional chart generation
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-figures.txt
.venv/bin/python scripts/figures.py
# Optional browser checks, requires Node 20+
npm ci
npx playwright install chromium
# In another terminal, start the server on port 8769 first
npm test
```

The full experiment fits 3,840 calibration samples, searches nine controller settings on 16 validation traces, and evaluates 288 test replays. Training and evaluation take seconds on the development machine; chart/browser dependencies require a one-time download. Quick mode writes only to `results/quick/`. The full run writes JSON and CSV under `results/`; charts are derived from those artifacts. Browser checks refresh the desktop/mobile screenshots.

## Measured results

Means over 24 held-out seeds per family. Each cell is **energy J / missed deadlines % / sampled seconds above 70°C**. Lower energy alone is not success: unfinished work is included in the replay output and unfinished jobs count as deadline misses.

| Workload | Fixed 3 GHz | Thermostat | Learned response |
|---|---:|---:|---:|
| Clustered | 3630.9 / 9.0 / 69.65 | 3338.1 / 59.3 / 5.03 | 3105.0 / 34.0 / 8.75 |
| Hot room | 3029.8 / 1.2 / 85.84 | 2385.5 / 71.7 / 6.80 | 2015.6 / 11.2 / 6.09 |
| Poor cooling | 3029.8 / 9.2 / 80.59 | 2497.7 / 54.5 / 4.73 | 2062.5 / 7.2 / 16.85 |
| Overload | 5128.4 / 89.4 / 102.53 | 3700.9 / 90.6 / 6.36 | 3907.3 / 91.8 / 19.16 |

Learned control improves energy and deadline outcomes versus this thermostat in three families, but increases sampled thermal exposure in two of those. Under overload it is worse on all three mean metrics. These results compare these specific controllers and assumptions, not all thermal-control algorithms.

![Held-out evaluation, paired deadline differences and failure trace](docs/images/evaluation.png)

The nominal predictor's one-step RMSE is **0.1375°C** against noisy held-out telemetry; under poorer cooling it rises to **0.2765°C**. Validation selects a **0°C margin** and **1.5× deadline headroom**. That selection does not guarantee the 70°C target: noise, model mismatch, and within-step peaks cause overshoot. The recorded overload example (seed 3014) misses **77/81** deadlines with learned control versus **74/81** with the thermostat. It was selected *after* testing to illustrate the largest deadline regression, not used for tuning.

## What is inside

- `thermalrelay/physics.py`: exact constant-power RC evolution, synthetic power curve.
- `thermalrelay/model.py`: two-coefficient least-squares thermal-response fitting and model validation.
- `thermalrelay/simulation.py`: causal first-come-first-served replay, three controllers, partial-tick accounting.
- `thermalrelay/experiment.py`: scenario-separated training, validation search, paired test evaluation.
- `thermalrelay/server.py`, `web/`: local replay API and accessible interactive visualization.
- `results/`: fitted coefficients, tuning scores, per-run metrics, recorded replay.
- `tests/`, `scripts/browser.mjs`: physics, conservation, artifacts, API, and browser regression checks.

Read [architecture](docs/architecture.md), [model](docs/model.md), [evaluation](docs/evaluation.md), [plain-language explanation](docs/explain.md), [90-second demo](docs/demo.md), and [project summary](docs/project-summary.md).

## Limits and credits

No voltage transition cost, leakage, fan dynamics, spatial hot spots, multicore interference, or real execution traces are modeled. Work arrival and deadline distributions are invented. The 85°C observed emergency pause is shared by all controllers but is not a certified safety bound. Temperature exposure is a conservative quarter-second occupancy count, not an exact crossing-time integral. There are no deployment or real-chip performance claims.

Thermal resistance/capacitance modeling is motivated by processor thermal-modeling literature, including [HotSpot / Temperature-Aware Microarchitecture](https://www.cs.virginia.edu/~skadron/Papers/hotspot_isca03.abstract.html). ThermalRelay is an independent, much simpler educational model; it does not implement or validate HotSpot. Visual direction references the **Paper Cut** entry in [TheRollerBlader/motion-graphic-style-library](https://github.com/TheRollerBlader/motion-graphic-style-library).

The repository owner supplied portfolio goals and authorized project selection/publication. Codex selected this scoped experiment and implemented the simulator, model, evaluation, tests, interface, and documentation. The owner should review and understand the work before presenting it as their own engineering experience. Code is MIT licensed; see [LICENSE](LICENSE).

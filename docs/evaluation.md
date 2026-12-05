# Evaluation protocol

Calibration: telemetry seeds 1001–1008. Predictor diagnostics: telemetry seeds 2001–2008. Controller validation: job seeds 2101–2108 across steady and soft-burst workloads. Final test: seeds 3001–3024 across clustered, hot-room, poor-cooling, and overload families. Complete scenarios are separated; no random row split leaks adjacent ticks across training and test. The selected controller is frozen before test evaluation.

Each family has 24 paired traces. `results/metrics.csv` contains all 288 policy/scenario rows. `benchmark.json` stores split identifiers, nine validation scores, selected parameters, model errors, full rows, family means, and counterexample provenance. No statistical significance or real-world generalization is claimed; the figure shows all paired miss differences, not just aggregate means.

Clustered jobs use bursts and scaled work. Hot room raises ambient from 29 to 42°C. Poor cooling raises R from 1.3 to 2 K/W and C from 10 to 14 J/K. Overload uses 4–6 Gcycles per job instead of 1.2–3.8. The generator specifies the exact probabilities and deadlines; these are synthetic distributions with no workload trace provenance beyond the code.

Metrics: total joules over 120 seconds; fraction of jobs completed after deadline or unfinished; unfinished count; global peak over active/idle endpoints; sampled time above 70°C. A tick counts 0.25 seconds if any endpoint exceeds 70°C, so this is conservative occupancy, not exact duration. Frequency changes and served/remaining work are also recorded. Lower energy with unfinished work must not be described as equal-throughput efficiency.

The learned controller beats the thermostat on mean energy and misses in clustered, hot-room and poor-cooling families, but not overload. It exceeds thermostat thermal exposure in clustered and poor-cooling cases. The fixed-speed policy often meets more deadlines while spending far more time above the target. There is no uniformly dominant policy.

The recorded overload seed 3014 maximizes learned-minus-thermostat miss fraction on this test set: +3.70 percentage points. It is a post-hoc illustrative counterexample, not a fresh unbiased estimate. See README for the complete family table and measured predictor errors.

Validation includes analytic RC equilibrium/semigroup checks, ODE derivative, nonfinite rejection, fitted coefficient sanity, deterministic fitting/traces, work/energy conservation, partial ticks, future-arrival isolation, hysteresis, split/pair checks, saved replay reproduction, and API validation. Browser smoke tests cover actual replay/export identity, edits, errors/recovery, time scrubbing, policy switching, screenshots and mobile overflow. Tests exercise a local TCP server and therefore need permission to bind loopback in restricted environments.

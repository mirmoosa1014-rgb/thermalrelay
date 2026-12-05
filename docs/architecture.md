# Architecture

The experiment is a deterministic pipeline: calibration telemetry → OLS coefficients → validation-only tuning → frozen controller → paired held-out replay → JSON/CSV → charts and browser. The web server loads committed artifacts at startup; replay requests generate a fresh synthetic trace and run all three policies using that trace.

## Plant and units

Time advances in 0.25 s control ticks. Temperature follows `Tnext = Ta + R P + (T - Ta - R P) exp(-dt/(R C))`, with °C, W, K/W, J/K, and seconds. Nominal R=1.3 and C=10. Active power is `5 + 1.4 f³` W for frequency f in GHz; idle power is 2 W. Frequency choices are 1, 1.5, 2, 2.5, and 3 GHz, plus idle. These are invented educational parameters.

A job's work is measured in billions of cycles, so frequency times seconds gives completed work. Jobs arrive for 96 seconds and the simulation ends at 120 seconds. A FIFO queue preserves arrival order; deadlines influence learned frequency but do not reorder work. Jobs are never discarded when late. Partial-tick completion uses active power only while busy, then idle power for the remainder. Temperature is advanced for both portions, and their endpoints contribute to the peak. Work conservation and partial-tick energy are tested.

All policies see the same generated arrivals, ambient series, and 0.1°C Gaussian sensor-noise sequence. The learned controller receives only arrived queue work/deadlines, current noisy temperature, and ambient—not future jobs, true temperature, resistance, or capacitance. SHA-256 identifies the common trace after rounding floating-point inputs to 12 decimal places. This removes insignificant platform-specific Gaussian math differences; replay metrics are checked to eight decimal places.

## Local interface boundary

The stdlib threaded server binds 127.0.0.1. Explicit GET routes prevent filesystem traversal. POST replay requires the exact same-origin localhost/loopback origin, JSON, a bounded body, a valid integer seed and known workload. A nonblocking replay lock limits concurrent simulation work; sockets have a five-second timeout. There are no keys, external calls, uploads, shell commands, or persistent mutations through the API. This is a local teaching server, not a hardened internet service.

The browser renders returned measurements, disables settings while pending, and disables export after input edits or failure. Native form labels, a status live region, visible focus, keyboard slider controls, reduced-motion handling, and mobile layout are included. The table provides numerical results alongside color-coded traces.

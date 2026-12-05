# Build record

2026-12-04: Selected ThermalRelay after checking existing portfolio scope and the local Paper Cut style reference. Implemented synthetic RC physics, FCFS job replay and locally fitted linear model. Evaluated nine validation settings and 288 held-out policy replays. Added measured PNG/SVG figures, an overload counterexample, local interactive UI, artifact/API tests, browser checks and documentation. Fixed mobile overflow exposed by the browser check. No hardware or paid service used.

Validation: 21 Python tests and browser replay/export/error/mobile checks passed locally. Publication and CI outcome are reported in the automation chat after verification.

Publication CI caught last-bit cross-platform Gaussian differences in raw trace hashes. Canonical 12-decimal hashing now ignores subprecision noise while detecting meaningful trace changes; numerical replay checks retain eight-decimal tolerance. Added a regression check, bringing the Python total to 22.

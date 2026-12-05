# Explain it without jargon

Think of a chip as a warm cup. It gains heat while doing work and loses heat to the room. Turning up the clock finishes the waiting jobs faster, but costs more power. Turning it down saves power while a queue of unfinished jobs grows. The experiment asks how to balance those costs.

The learned part watches generated temperature readings and learns two numbers: how quickly the chip cools toward room temperature, and how much power changes its temperature. It then tries several clock speeds and chooses one using the current queue. It cannot see tomorrow's jobs. The colorful paper layers are a drawing, not a model of separate physical layers.

## Ten reviewer questions

1. **What is real?** The code, trained coefficients, measurements from running it, tests and UI. The chip and workloads are simulated.
2. **Why machine learning?** To estimate an unknown thermal response from telemetry rather than supply the plant's coefficients directly.
3. **Why not a large neural model?** Two physically motivated features are sufficient for this small linear system.
4. **What are the baselines?** Fixed 3 GHz and a 70/64°C hysteresis thermostat, sharing an observed 85°C emergency stop.
5. **How is leakage avoided?** Whole calibration, validation and test scenarios have distinct seed sets; future arrivals never reach the controller.
6. **What is optimized?** A declared weighted combination of misses, thermal exposure and energy on validation traces only.
7. **Does it always win?** No. Overload worsens all three mean metrics compared with the thermostat.
8. **Why can it cross 70°C?** Sensor noise, prediction approximation, zero chosen margin and changed cooling cause mismatch.
9. **Does lower energy mean better efficiency?** Not automatically: some jobs may remain unfinished. Inspect work and missed deadlines together.
10. **What would make it more realistic?** Measured power/thermal traces, switching costs, multicore/spatial models, broader controllers and uncertainty-aware control; none is claimed here.

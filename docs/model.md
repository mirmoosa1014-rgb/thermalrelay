# Model and controller

Eight calibration runs (seeds 1001–1008) each contain 480 samples. Uniform random power steps (2–43 W, changed every 12 ticks) excite the nominal RC plant. Ambient is uniform 24–34°C per run. Independent Gaussian sensor noise has standard deviation 0.1°C.

The model fits `ΔT = alpha (ambient - observed_T) + beta power` by two-variable least squares without an intercept. This is a locally trained linear system-identification model, not a neural network. Fitted alpha=0.01916855351 and beta=0.02488735803. A first-order RC response motivates the features. Noise in the input temperature and differenced target is correlated, so ordinary least squares has errors-in-variables bias; low RMSE is not physical identification proof.

Held-out telemetry seeds 2001–2008 give nominal RMSE 0.13750°C and MAE 0.11002°C. Reusing those seed values for a separate poorer-cooling plant gives RMSE 0.27648°C and MAE 0.23075°C. These telemetry diagnostics are not controller-tuning data. Reported errors compare predictions against noisy next observations, not clean ground truth.

For each FIFO prefix, the learned controller divides cumulative remaining work by time to that prefix's deadline (floored at one tick). It takes the maximum, multiplies by selected headroom, then chooses the lowest discrete frequency that reaches this target while predicting temperature below `70 - margin`. If the target cannot be met, it uses the highest thermally feasible frequency; if none is feasible it idles. Its candidate power is the tick-average busy/idle power. The plant evolves busy and idle phases separately, so the prediction does not exactly capture within-tick peaks.

Validation searches margin {0,2,4}°C and headroom {1,1.2,1.5}. Selection minimizes mean `miss_fraction + hot_sample_s/120 + energy_j/20000`; equal coefficients after scaling are a design choice, not universal engineering priorities. Selected settings are margin 0 and headroom 1.5. A zero margin is the optimizer's outcome and helps explain thermal overshoot.

The fixed-speed baseline always uses 3 GHz when busy. The thermostat uses 3 GHz until observed temperature reaches 70°C, then 1 GHz until it falls to 64°C. Every policy idles when empty or at observed temperature ≥85°C. The learned model artifact validates feature order, tick interval, schema, finite coefficient bounds; malformed models fail startup. All training is local and uses no pretrained assets or external API.

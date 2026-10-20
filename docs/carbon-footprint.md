# Carbon footprint estimation

## Basic method

1. Integrate measured power over time to estimate energy in Wh.
2. Convert Wh to kWh by dividing by 1000.
3. Multiply energy in kWh by a documented electricity-grid emissions factor in kg CO2e/kWh.

`estimated_kgCO2e = energy_kWh * grid_factor_kgCO2e_per_kWh`

Record the factor's source, publication year, geography, and scope. Use an appropriate authoritative source for the study area. Do not hardcode an unverified factor.

## Evaluating reduction

Compare a defined baseline and an optimized/control strategy under comparable conditions. Report both absolute energy difference and percentage change, and state experimental limitations. Carbon savings are an estimate derived from energy savings and the chosen factor.

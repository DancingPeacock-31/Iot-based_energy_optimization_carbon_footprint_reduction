# Carbon footprint estimation

## Objective

This project estimates electricity-related carbon emissions using measured
energy consumption and a documented electricity-grid emissions factor.

Carbon emissions are calculated estimates, not direct measurements from
the ESP32 sensors.

## Basic calculation

### Step 1: Obtain energy consumption

Use the energy measurement recorded in the `sensor_readings` table.

Energy is stored in watt-hours (Wh).

### Step 2: Convert energy to kilowatt-hours

`energy_kWh = energy_Wh / 1000`

### Step 3: Apply the electricity emissions factor

`estimated_kgCO2e = energy_kWh * grid_factor_kgCO2e_per_kWh`

The emissions factor represents the estimated greenhouse-gas emissions
associated with consuming one kilowatt-hour of electricity.

## Emissions factor management

The `carbon_factors` table stores electricity emissions-factor information.

For every factor used in a calculation, document:

- Factor value.
- Unit, such as kg CO2e/kWh.
- Geographic scope.
- Source or issuing authority.
- Publication or reference year.
- Applicable validity period.

Use an appropriate and authoritative emissions factor for the study area.

Do not hardcode an unverified factor or silently substitute a missing factor.

A factor should only be used when its geographic scope, units, and validity
period are appropriate for the measurement being evaluated.

## Database relationship

The backend uses the following data relationship:

| Table | Responsibility |
|---|---|
| `sensor_readings` | Provides measured energy consumption in Wh |
| `carbon_factors` | Provides documented electricity emissions factors |
| `carbon_emissions` | Stores calculated carbon-emission results |

The calculation uses the energy consumption associated with the selected
measurement period and the applicable emissions factor.

The resulting estimate can be stored in `carbon_emissions` with its
associated database references and calculation metadata.

## Evaluating energy reduction

Compare a defined baseline with an optimized or control strategy.

Use the following procedure:

1. Define the baseline operating conditions.
2. Record energy consumption during the baseline period.
3. Apply the optimization strategy.
4. Record energy consumption during the optimized period.
5. Calculate the absolute energy difference.
6. Calculate the percentage energy reduction.
7. Apply a consistent, documented emissions factor to estimate the
   corresponding emissions difference.

### Absolute energy reduction

`energy_saved_Wh = baseline_energy_Wh - optimized_energy_Wh`

### Percentage energy reduction

`reduction_pct = ((baseline_energy_Wh - optimized_energy_Wh) / baseline_energy_Wh) * 100`

The baseline energy must be greater than zero for percentage reduction
to be calculated.

### Estimated carbon reduction

`carbon_saved_kgCO2e = (energy_saved_Wh / 1000) * grid_factor_kgCO2e_per_kWh`

Use the same emissions factor for both periods when the comparison is
intended to isolate the effect of the optimization strategy.

## Experimental comparability

For reliable comparisons, keep the following conditions consistent
wherever practical:

- Measurement duration.
- Electrical load and equipment.
- Environmental conditions.
- Occupancy conditions.
- Device configuration.
- Sensor calibration and measurement methodology.

Report any differences that could influence the results.

## Interpretation and limitations

- Carbon emissions are estimated from energy consumption and an emissions
  factor; they are not directly measured by the project's sensors.
- Results depend on the selected factor, its geographic scope, units, and
  reference period.
- Missing, invalid, or mismatched factor data must not be silently replaced
  with an arbitrary value.
- Energy savings and carbon savings should be reported separately.
- Negative energy differences indicate increased consumption rather than
  energy savings.
- Experimental limitations and assumptions must be documented.

## Reporting recommendations

For each evaluation, report:

- Baseline energy consumption (Wh or kWh).
- Optimized energy consumption (Wh or kWh).
- Absolute energy difference.
- Percentage energy reduction.
- Emissions-factor value, unit, source, geography, and reference year.
- Baseline and optimized estimated emissions (kg CO2e).
- Estimated carbon difference (kg CO2e).
- Measurement period and experimental limitations.

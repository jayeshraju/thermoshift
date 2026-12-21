# ThermoShift Assessment Methodology & Limitations

## Purpose
ThermoShift provides a transparent **0–100 Shift Planning Indicator** to help outdoor teams and supervisors anticipate cold-weather discomfort and plan practical controls (layering, windbreaks, warm-up breaks, and supervisor check-ins).

## Separation of Signals
1. **Raw Weather Score (0–100)**:
   - **Apparent temperature (0–50 pts)**: Banded from `> 15°C` (0 pts) to `≤ -10°C` (50 pts).
   - **Sustained wind (0–25 pts)**: Banded from `< 15 km/h` (0 pts) to `≥ 50 km/h` (25 pts).
   - **Wind gusts (0–10 pts)**: `40–54 km/h` (6 pts), `≥ 55 km/h` (10 pts).
   - **Wet-weather exposure (0–15 pts)**: Light rain/snow (9 pts), `≥ 2 mm` rain or `≥ 1 cm` snow (15 pts).
   - **Wind chill**: Computed separately via the Environment Canada / NWS formula when `T ≤ 10°C` and `wind > 4.8 km/h`; otherwise reported as `null`.
2. **Contextual Adjustments**:
   - **Outdoor exposure share** (`0–100%`): Linearly scales weather exposure.
   - **Warm-up shelter access**: `0.85x` multiplier when sheltered warm-up space is available.
   - **Work intensity**: `light` (`1.05x`), `moderate` (`1.0x`), `heavy` (`0.92x`).
   - **Clothing / PPE level**: `standard` (`1.0x`), `insulated` (`0.88x`), `arctic_ppe` (`0.78x`).

## Reference Guidance
Thresholds and break-interval guidance are informed by public occupational cold-stress concepts from:
- **NIOSH Cold Stress** (warm-up break planning and wind-chill awareness)
- **OSHA Cold Stress Guide** (layered dry clothing, buddy/supervisor monitoring)

## Limitations & Validation Status
- **Not a medical or regulatory standard**: This heuristic is not a validated occupational cold-stress index (e.g., ISO 11079 IREQ) and does not replace workplace-safety regulations or qualified occupational health expertise.
- **Missing forecast data**: Unavailable Open-Meteo fields are preserved as `null` and explicitly reported in `methodology.limitations` rather than fabricated.
- **Human decision-making**: Supervisors and workers remain responsible for all operational and safety decisions.

# ThermoShift Module 2 — Explainable shift assessment

## What's new
- Replaces the first-pass scoring heuristic with a transparent 0–100 planning indicator.
- Uses hourly apparent temperature, sustained wind, wind gusts and wet-weather signals.
- Scales hourly weather contributions by the selected outdoor-work share and sheltered warm-up access.
- Adds per-hour condition labels and an interactive selected-hour detail panel.
- Adds a clickable action checklist with local completion state.
- Expands recommendations into category, priority, title and explanation fields.
- Adds deterministic backend tests for mild conditions, cold/windy/wet conditions and shift-hour selection.

## Scoring model
Each forecast hour receives up to 100 raw weather points:
- Apparent temperature: 0–50
- Sustained wind: 0–25
- Wind gusts: 0–10
- Wet-weather exposure: 0–15

The hour's planning indicator is:

`hourScore = round(rawWeatherScore × outdoorShare × shelterMultiplier)`

where `outdoorShare = outdoorPercent / 100`, and `shelterMultiplier = 0.85` when sheltered warm-up access is available and outdoor exposure is non-zero; otherwise it is `1.0`.

The shift score is the rounded average of the selected hourly planning indicators. Labels are Lower (0–19), Watch (20–39), Elevated (40–64), and High (65–100).

These thresholds and weights are product heuristics for planning UX, not a validated occupational cold-stress index, medical assessment, or regulatory classification. They should be reviewed with qualified occupational-safety expertise before any real workplace deployment. A low score must never be interpreted as proof that conditions are safe.

## Run locally
Backend:

```powershell
cd .\backend
python -m unittest -v
python app.py
```

Frontend, in a separate terminal:

```powershell
cd .\frontend
npm install
npm run dev
```

## Current limitations
- Action checklist completion is currently browser-session UI state, not persisted.
- Local plan history is in-memory. AWS persistence and Cognito identity isolation are separate upcoming modules.
- The forecast is supplied by Open-Meteo and is subject to forecast availability and provider terms.
- The current app does not learn from worker data or make ML predictions. It uses deterministic, explainable rules. Any future personalization must be opt-in, transparent and validated.

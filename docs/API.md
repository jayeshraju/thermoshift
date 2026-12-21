# ThermoShift REST API Reference

Base URL: `VITE_API_BASE_URL` (local: `http://127.0.0.1:8000`)

## Public Endpoints
- `GET /health` — Service health check.
- `GET /locations?query=<text>` — Open-Meteo geocoding search (min 2 chars, max 100 chars). Returns multiple matching locations with `name`, `admin1`, `country`, `latitude`, `longitude`, `timezone`.
- `GET /weather?latitude=<lat>&longitude=<lon>&date=<YYYY-MM-DD>` — Live current + hourly Open-Meteo forecast with `windChillC`, `visibilityM`, `fetchedAt`, `dataType` (`observed`/`forecast`), and `missingFields`.
- `POST /shifts/assess` (alias: `POST /assessment`) — Calculates hourly & overall shift planning indicator, factor breakdown, recommendations, and warm-up/check-in schedules.

## Authenticated Endpoints (Cognito Bearer JWT)
- `GET /profile` — Retrieve authenticated user's profile and verified role.
- `PUT /profile` — Update user preferences and default shift settings.
- `POST /shifts` (alias: `POST /plans`) — Save a shift assessment to DynamoDB under `USER#<sub >`.
- `GET /shifts?limit=20&nextToken=...&startDate=YYYY-MM-DD&endDate=YYYY-MM-DD&workerId=...` — Paginated, date-filtered shift list (`workerId` requires `supervisor` or `admin` role).
- `GET /shifts/{shift_id}` — Retrieve a single shift.
- `PUT /shifts/{shift_id}` — Update or re-assess a shift.
- `DELETE /shifts/{shift_id}` — Delete a shift owned by the authenticated user.
- `POST /shifts/{shift_id}/actions/{action_id}/complete` — Persist action checklist state (`{ "completed": true }`).
- `POST /shifts/{shift_id}/review` — Supervisor/Admin only: attach a review note (`{ "workerId": "...", "note": "..." }`).

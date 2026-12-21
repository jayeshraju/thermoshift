# ThermoShift — Intelligent Winter Workforce Planning & Exposure Management Platform

ThermoShift is an AWS-backed winter workforce planning platform that combines live Open-Meteo weather intelligence with shift-specific outdoor exposure, shelter, work intensity, and PPE context to generate explainable hourly assessments and actionable precautions.

## Problem Statement
Outdoor workers (delivery riders, security guards, construction crews, field technicians) and supervisors often rely on generic daily weather summaries that ignore shift timing, wind chill, precipitation, shelter access, and exposure duration.

## Proposed Solution
ThermoShift provides a shift-aware decision-support platform with:
- **Location Intelligence**: City autocomplete (with ambiguity support, loading/empty/error states) and an interactive Leaflet map pin picker.
- **Real Weather Intelligence**: Live Open-Meteo current + 7-day hourly forecasts (`temperature_2m`, `apparent_temperature`, `relative_humidity_2m`, `wind_speed_10m`, `wind_gusts_10m`, `precipitation`, `rain`, `snowfall`, `visibility`, `weather_code`), computed wind chill, DST-safe `zoneinfo` shift slicing, and explicit missing-data handling.
- **Explainable Assessment Engine**: Configurable 0–100 planning heuristic separating raw weather signals from contextual adjustments (`outdoorPercent`, `hasShelter`, `workIntensity`, `clothingLevel`).
- **Context-Aware Action Center**: Deduplicated, factor-linked precautions, warm-up break intervals, supervisor check-in schedules, and persisted action completion.
- **Enterprise Analytics Dashboard**: Multi-view React + Recharts interface (Overview, Hourly Forecast, Insights, Action Center, Location Map, History with side-by-side comparison, Profile).
- **Security & AWS Cloud**: Amazon Cognito authentication + RBAC (`worker`, `supervisor`, `admin`), single-table Amazon DynamoDB (`PK`/`SK` + `GSI1`, zero scans), API Gateway HTTP API, AWS Lambda, and CloudWatch monitoring.

## System Architecture
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md).

```text
React + Vite (Amplify) -> API Gateway HTTP API -> AWS Lambda (Python 3.12) -> DynamoDB + Open-Meteo
                                |
                          Amazon Cognito (JWT + RBAC)
```

## Technology Stack
- **Frontend**: React 18, Vite 6, React Router, Recharts, Leaflet, Lucide React, Vitest + React Testing Library.
- **Backend**: Python 3.12, modular service/repository architecture, PyJWT, boto3, `unittest`.
- **AWS**: API Gateway HTTP API, AWS Lambda, Amazon DynamoDB, Amazon Cognito, AWS Amplify Hosting, Amazon CloudWatch, AWS SAM.

## Local Setup (Windows PowerShell)

### 1. Backend
```powershell
cd thermoshift\backend
python -m pip install -r requirements.txt
copy .env.example .env
python app.py
```
The local API runs at `http://127.0.0.1:8000`.

### 2. Frontend
```powershell
cd thermoshift\frontend
npm install
copy .env.example .env
npm run dev
```
Open the local Vite URL (typically `http://localhost:5173`).

## Environment Variables
- **Backend** ([backend/.env.example](backend/.env.example)): `PORT`, `THERMOSHIFT_AUTH_MODE`, `CORS_ALLOWED_ORIGIN`, `AWS_REGION`, `COGNITO_USER_POOL_ID`, `COGNITO_CLIENT_ID`, `THERMOSHIFT_TABLE`.
- **Frontend** ([frontend/.env.example](frontend/.env.example)): `VITE_API_BASE_URL`, `VITE_COGNITO_REGION`, `VITE_COGNITO_USER_POOL_ID`, `VITE_COGNITO_CLIENT_ID`.

## API Documentation
Full endpoint reference in [docs/API.md](docs/API.md).

## AWS Deployment & Rollback
Full SAM + Amplify deployment, Free-Tier cost posture, billing alerts, and rollback instructions in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Testing
```powershell
# Backend unit & integration tests
python -m unittest discover -s thermoshift/backend -t thermoshift/backend -p "test_*.py" -v

# Frontend component tests
npm --prefix thermoshift/frontend test

# Frontend production build
npm --prefix thermoshift/frontend run build
```

## Security Considerations
- RS256 Cognito JWT verification (`iss`, `aud`/`client_id`, `exp`) with API Gateway JWT Authorizer support.
- Backend RBAC (`worker`, `supervisor`, `admin`) and strict `USER#<user_id>` DynamoDB partitioning.
- Rate limiting (`429`), strict CORS configuration, no plaintext passwords, and sanitized error responses (no internal stack traces).

## Limitations & Scope
See [docs/ASSESSMENT_METHODOLOGY.md](docs/ASSESSMENT_METHODOLOGY.md). ThermoShift is a planning heuristic informed by NIOSH/OSHA cold-stress concepts; it is **not** a medical diagnosis tool or certified regulatory index. Supervisors remain responsible for operational decisions.

## Future Improvements
- Optional occupational health expert validation and ISO 11079 IREQ calibration.
- Automated team-level shift scheduling and supervisor push/email alerts via SNS.
- Additional weather provider implementations behind `WeatherProvider`.

## AI Tool Usage Disclosure
AI coding assistance was used to audit the existing codebase, design the modular backend/frontend architecture, write unit/component tests, and draft documentation. All code and tests were executed and verified locally.

## Third-Party Licenses & Attributions
- Weather & Geocoding: Open-Meteo (`https://open-meteo.com/`).
- Map Tiles: OpenStreetMap contributors via Leaflet.
- Libraries: React, Vite, React Router, Recharts, Leaflet, Lucide React, boto3, PyJWT.
- Project license: [LICENSE](LICENSE).

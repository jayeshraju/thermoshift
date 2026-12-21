# ThermoShift System Architecture

```mermaid
flowchart LR
  User["Worker / Supervisor Browser"] --> Amplify["AWS Amplify Hosting (React + Vite)"]
  User --> Cognito["Amazon Cognito User Pool (JWT + RBAC)"]
  Amplify --> APIGW["Amazon API Gateway HTTP API"]
  Cognito -.-> APIGW
  APIGW --> Lambda["AWS Lambda (Python 3.12)"]
  Lambda --> OpenMeteo["Open-Meteo Geocoding & Forecast APIs"]
  Lambda --> DDB["Amazon DynamoDB (ThermoShiftTable)"]
  Lambda --> CW["Amazon CloudWatch Logs & Error Alarms"]
```

## Components
- **Frontend**: React 18, Vite 6, React Router, Recharts, Leaflet, Lucide React.
- **Authentication**: Amazon Cognito User Pool (`worker`, `supervisor`, `admin` groups) issuing RS256 JWTs verified on the backend.
- **API & Compute**: Amazon API Gateway HTTP API routing to a modular Python 3.12 AWS Lambda (`backend/app.py` + `backend/src/`).
- **Persistence**: Amazon DynamoDB single-table (`PK`/`SK` + `GSI1`) with zero table scans.
- **Weather Data**: `WeatherProvider` abstraction backed by Open-Meteo Geocoding and Forecast APIs.
- **Observability**: CloudWatch Log Group (30-day retention) and CloudWatch Alarm on Lambda errors.

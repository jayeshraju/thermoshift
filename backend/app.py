"""ThermoShift API: local development server and AWS Lambda handler."""
from __future__ import annotations

import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from src.core.auth import (
    AuthContext,
    AuthenticationError,
    AuthorizationError,
    authenticate_request,
    hash_password,
    issue_local_jwt,
    require_role,
    resolve_target_user_id,
    verify_password,
)
from src.core.rate_limit import RateLimiter
from src.repositories.shift_repository import (
    DynamoDBShiftRepository,
    InMemoryShiftRepository,
    ShiftRepository,
)
from src.services.assessment_engine import (
    evaluate_shift_hours,
    risk_level as _engine_risk_level,
    score_hour,
)
from src.services.open_meteo import OpenMeteoProvider, opt_number
from src.services.recommendation_engine import generate_recommendations
from src.services.shift_slicer import select_shift_hours
from src.services.weather_provider import WeatherProvider, WeatherProviderError

logger = logging.getLogger("thermoshift")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

TABLE_NAME = os.environ.get("THERMOSHIFT_TABLE") or os.environ.get("PLANS_TABLE", "")
CORS_ORIGIN = os.environ.get("CORS_ALLOWED_ORIGIN", "*")

WEATHER_PROVIDER: WeatherProvider = OpenMeteoProvider()
LOCAL_REPOSITORY: ShiftRepository = InMemoryShiftRepository()
_AWS_REPOSITORY: ShiftRepository | None = None
RATE_LIMITER = RateLimiter(max_requests=120, window_seconds=60)

SHIFT_ITEM_RE = re.compile(r"^/shifts/([^/]+)$")
ACTION_COMPLETE_RE = re.compile(r"^/shifts/([^/]+)/actions/([^/]+)/complete$")
SHIFT_REVIEW_RE = re.compile(r"^/shifts/([^/]+)/review$")


def get_repository(use_aws: bool) -> ShiftRepository:
    global _AWS_REPOSITORY
    if not use_aws:
        return LOCAL_REPOSITORY
    if _AWS_REPOSITORY is None:
        _AWS_REPOSITORY = DynamoDBShiftRepository(TABLE_NAME)
    return _AWS_REPOSITORY


def _json_response(status: int, payload: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "access-control-allow-origin": CORS_ORIGIN,
            "access-control-allow-headers": "content-type,authorization,x-dev-user,x-dev-role",
            "access-control-allow-methods": "GET,POST,PUT,DELETE,OPTIONS",
        },
        "body": json.dumps(payload, default=str),
    }


def search_locations(query: str, limit: int = 8) -> list[dict]:
    return [loc.to_dict() for loc in WEATHER_PROVIDER.search_locations(query, limit=limit)]


def _number(value, decimals: int = 1):
    return opt_number(value, decimals=decimals)


def get_weather(
    latitude: float,
    longitude: float,
    city_label: str,
    target_date: str | None = None,
) -> dict:
    return WEATHER_PROVIDER.get_weather(latitude, longitude, city_label, target_date=target_date)


def _hour_points(hour: dict) -> tuple[int, list[dict]]:
    """Transparent 0-100 planning heuristic for one forecast hour."""
    return score_hour(hour)


def _risk_level(score: int) -> tuple[str, str]:
    return _engine_risk_level(score)


def assess_shift(
    location: dict,
    shift_start: str,
    shift_hours: float,
    outdoor_percent: int,
    has_shelter: bool,
    work_intensity: str = "moderate",
    clothing_level: str = "standard",
) -> dict:
    if not location or "latitude" not in location or "longitude" not in location:
        raise ValueError("Choose a location from the search suggestions.")
    if not 1 <= shift_hours <= 12:
        raise ValueError("Shift duration must be between 1 and 12 hours.")
    if not 0 <= outdoor_percent <= 100:
        raise ValueError("Outdoor work must be between 0 and 100 percent.")

    city_label = location.get("label") or location.get("name") or "Selected location"
    weather = get_weather(float(location["latitude"]), float(location["longitude"]), city_label)

    sliced = select_shift_hours(
        weather["hourly"],
        shift_start_iso=shift_start,
        shift_hours=shift_hours,
        tz_name=weather.get("timezone"),
        utc_offset_seconds=weather.get("utcOffsetSeconds", 0),
    )
    selected = sliced["selected"]
    if not selected:
        raise ValueError(
            "The selected shift is outside the available forecast window. Choose a start time within the next seven days."
        )

    evaluated = evaluate_shift_hours(
        selected_hours=selected,
        outdoor_percent=outdoor_percent,
        has_shelter=has_shelter,
        work_intensity=work_intensity,
        clothing_level=clothing_level,
    )
    rec_bundle = generate_recommendations(
        hourly=evaluated["hourly"],
        shift_hours=shift_hours,
        outdoor_percent=outdoor_percent,
        has_shelter=has_shelter,
        overall_score=evaluated["score"],
        clothing_level=clothing_level,
    )

    return {
        "planId": str(uuid.uuid4()),
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "scoringVersion": evaluated["scoringVersion"],
        "city": weather["city"],
        "location": {
            "latitude": weather["latitude"],
            "longitude": weather["longitude"],
            "timezone": weather["timezone"],
        },
        "shiftStart": sliced["shiftStart"],
        "shiftEnd": sliced["shiftEnd"],
        "shiftHours": shift_hours,
        "outdoorPercent": outdoor_percent,
        "hasShelter": has_shelter,
        "workIntensity": work_intensity,
        "clothingLevel": clothing_level,
        "coverage": {
            "expectedHours": sliced["expectedHours"],
            "coveredHours": sliced["coveredHours"],
            "missingCoverageHours": sliced["missingCoverageHours"],
            "hasPartialCoverage": sliced["hasPartialCoverage"],
        },
        "rawWeatherScore": evaluated["rawWeatherScore"],
        "score": evaluated["score"],
        "riskLevel": evaluated["riskLevel"],
        "summary": evaluated["summary"],
        "contextualAdjustments": evaluated["contextualAdjustments"],
        "weather": {k: v for k, v in weather.items() if k != "hourly"},
        "hourly": evaluated["hourly"],
        "peakHour": evaluated["peakHour"],
        "challengingHours": evaluated["challengingHours"],
        "factors": evaluated["factors"],
        "recommendations": rec_bundle["recommendations"],
        "warmUpSchedule": rec_bundle["warmUpSchedule"],
        "checkInSchedule": rec_bundle["checkInSchedule"],
        "methodology": evaluated["methodology"],
        "scoringNote": "The 0–100 shift planning indicator separates raw weather signals (apparent temperature, sustained wind, wind gusts, wet weather) from contextual adjustments (outdoor share, warm-up shelter, work intensity, and clothing level). It is a transparent planning heuristic, not a validated medical or regulatory risk index.",
        "disclaimer": "Planning guidance only. Not a medical assessment or certified workplace-safety standard. Follow local occupational-safety rules and supervisor instructions.",
    }


def _validate_iso_date(val: str | None, field_name: str) -> str | None:
    if not val:
        return None
    # strptime accepts some non-zero-padded values (for example, 2026-1-2).
    # Enforce the documented YYYY-MM-DD wire format before validating the date.
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", val):
        raise ValueError(f"{field_name} must be in YYYY-MM-DD format.")
    try:
        datetime.strptime(val, "%Y-%m-%d")
        return val
    except ValueError as exc:
        raise ValueError(f"{field_name} must be in YYYY-MM-DD format.") from exc


def dispatch(
    method: str,
    path: str,
    query: dict,
    body: dict | None,
    use_aws: bool,
    headers: dict[str, str] | None = None,
    request_context: dict | None = None,
) -> tuple[int, dict]:
    if method == "OPTIONS":
        return 200, {"ok": True}

    if path == "/health" and method == "GET":
        return 200, {"status": "ok", "service": "ThermoShift API", "version": "1.0.0"}

    # Public location & weather intelligence routes (still rate-limited)
    rate_key = (headers or {}).get("x-forwarded-for", "local")
    if not RATE_LIMITER.allow(rate_key):
        return 429, {"error": "Too many requests. Please wait a moment and try again."}

    if path == "/locations" and method == "GET":
        try:
            raw_query = query.get("query", [""])[0]
            return 200, {"locations": search_locations(raw_query)}
        except ValueError as exc:
            return 400, {"error": str(exc)}
        except WeatherProviderError:
            logger.exception("Location search provider failure")
            return 502, {"error": "Location search is temporarily unavailable. Please try again."}
        except Exception:
            logger.exception("Unexpected error in /locations")
            return 502, {"error": "Location search is temporarily unavailable."}

    if path == "/weather" and method == "GET":
        try:
            lat_raw = query.get("latitude", [None])[0]
            lon_raw = query.get("longitude", [None])[0]
            if lat_raw is None or lon_raw is None:
                return 400, {"error": "Both latitude and longitude query parameters are required."}
            lat = float(lat_raw)
            lon = float(lon_raw)
            target_date = query.get("date", [None])[0]
            label = query.get("label", ["Selected location"])[0]
            return 200, get_weather(lat, lon, label, target_date=target_date)
        except ValueError as exc:
            return 400, {"error": str(exc)}
        except WeatherProviderError:
            logger.exception("Weather provider failure")
            return 502, {"error": "Weather forecast service is temporarily unavailable."}
        except Exception:
            logger.exception("Unexpected error in /weather")
            return 502, {"error": "Unable to retrieve weather forecast."}

    if path in ("/assessment", "/shifts/assess") and method == "POST":
        try:
            if not body:
                return 400, {"error": "Assessment details are required."}
            return 200, assess_shift(
                body.get("location"),
                body.get("shiftStart"),
                float(body.get("shiftHours", 8)),
                int(body.get("outdoorPercent", 60)),
                bool(body.get("hasShelter", True)),
                str(body.get("workIntensity", "moderate")),
                str(body.get("clothingLevel", "standard")),
            )
        except ValueError as exc:
            return 400, {"error": str(exc)}
        except WeatherProviderError:
            logger.exception("Weather lookup failed during assessment")
            return 502, {"error": "Weather lookup failed. Check the location and try again."}
        except Exception:
            logger.exception("Unexpected error in /shifts/assess")
            return 502, {"error": "Weather lookup failed. Check the location and try again."}

    # Public authentication routes (local/standalone mode)
    if path == "/auth/register" and method == "POST":
        try:
            if not isinstance(body, dict):
                return 400, {"error": "Registration details are required."}
            email = str(body.get("email", "")).strip().lower()
            password = str(body.get("password", ""))
            full_name = str(body.get("fullName", "")).strip()[:100]
            role = str(body.get("role", "worker")).strip().lower()
            if "@" not in email or len(email) < 5:
                return 400, {"error": "Enter a valid email address."}
            if role not in ("worker", "supervisor"):
                role = "worker"
            pw_hash = hash_password(password)
            user_id = str(uuid.uuid4())
            repo = get_repository(use_aws)
            repo.create_auth_user(
                email,
                {
                    "userId": user_id,
                    "email": email,
                    "fullName": full_name,
                    "role": role,
                    "passwordHash": pw_hash,
                    "createdAt": datetime.now(timezone.utc).isoformat(),
                },
            )
            repo.put_profile(user_id, {"email": email, "fullName": full_name, "role": role})
            token = issue_local_jwt(user_id=user_id, email=email, role=role, full_name=full_name)
            return 201, {
                "token": token,
                "user": {"userId": user_id, "email": email, "fullName": full_name, "role": role},
            }
        except ValueError as exc:
            return 400, {"error": str(exc)}
        except Exception:
            logger.exception("Registration failed")
            return 500, {"error": "Unable to register account right now."}

    if path == "/auth/login" and method == "POST":
        try:
            if not isinstance(body, dict):
                return 400, {"error": "Email and password are required."}
            email = str(body.get("email", "")).strip().lower()
            password = str(body.get("password", ""))
            if not email or not password:
                return 400, {"error": "Email and password are required."}
            repo = get_repository(use_aws)
            account = repo.get_auth_user(email)
            if not account or not verify_password(password, account.get("passwordHash", "")):
                return 401, {"error": "Invalid email or password."}
            token = issue_local_jwt(
                user_id=account["userId"],
                email=account["email"],
                role=account.get("role", "worker"),
                full_name=account.get("fullName", ""),
            )
            return 200, {
                "token": token,
                "user": {
                    "userId": account["userId"],
                    "email": account["email"],
                    "fullName": account.get("fullName", ""),
                    "role": account.get("role", "worker"),
                },
            }
        except Exception:
            logger.exception("Login failed")
            return 500, {"error": "Unable to sign in right now."}

    # Authenticated routes
    try:
        auth: AuthContext = authenticate_request(headers or {}, request_context=request_context)
    except AuthenticationError as exc:
        return 401, {"error": str(exc)}

    if path == "/auth/me" and method == "GET":
        return 200, {"user": {"userId": auth.user_id, "email": auth.email, "role": auth.role}}

    repo = get_repository(use_aws)

    # Profile endpoints
    if path == "/profile" and method == "GET":
        try:
            prof = repo.get_profile(auth.user_id) or {
                "userId": auth.user_id,
                "email": auth.email,
                "role": auth.role,
                "fullName": "",
                "team": "",
                "defaultShiftHours": "8",
                "defaultOutdoorPercent": "70",
                "defaultHasShelter": True,
                "defaultWorkIntensity": "moderate",
                "defaultClothingLevel": "standard",
            }
            prof["role"] = auth.role  # Never trust client-stored role over verified JWT role
            return 200, {"profile": prof}
        except Exception:
            logger.exception("Failed to fetch profile")
            return 500, {"error": "Could not load user profile."}

    if path == "/profile" and method == "PUT":
        try:
            if not isinstance(body, dict):
                return 400, {"error": "Profile payload is required."}
            sanitized = {
                "email": auth.email,
                "role": auth.role,
                "fullName": str(body.get("fullName", ""))[:100],
                "team": str(body.get("team", ""))[:100],
                "defaultLocation": body.get("defaultLocation"),
                "defaultShiftHours": str(body.get("defaultShiftHours", "8")),
                "defaultOutdoorPercent": str(body.get("defaultOutdoorPercent", "70")),
                "defaultHasShelter": bool(body.get("defaultHasShelter", True)),
                "defaultWorkIntensity": str(body.get("defaultWorkIntensity", "moderate")),
                "defaultClothingLevel": str(body.get("defaultClothingLevel", "standard")),
            }
            saved = repo.put_profile(auth.user_id, sanitized)
            return 200, {"profile": saved}
        except Exception:
            logger.exception("Failed to update profile")
            return 500, {"error": "Could not update user profile."}

    # Create shift (supports /shifts and legacy /plans)
    if path in ("/shifts", "/plans") and method == "POST":
        try:
            if not body or not body.get("planId"):
                return 400, {"error": "A completed assessment is required before saving."}
            saved = repo.create_shift(auth.user_id, body)
            return 200, {"saved": True, "planId": saved["planId"], "shift": saved}
        except Exception:
            logger.exception("Failed to save shift")
            return 500, {"error": "Could not save the shift plan."}

    # List shifts (supports /shifts and legacy /plans)
    if path in ("/shifts", "/plans") and method == "GET":
        try:
            requested_worker = query.get("workerId", [None])[0]
            target_user = resolve_target_user_id(auth, requested_worker)
            limit = int(query.get("limit", ["20"])[0])
            next_token = query.get("nextToken", [None])[0]
            start_date = _validate_iso_date(query.get("startDate", [None])[0], "startDate")
            end_date = _validate_iso_date(query.get("endDate", [None])[0], "endDate")
            result = repo.list_shifts(
                target_user,
                limit=limit,
                next_token=next_token,
                start_date=start_date,
                end_date=end_date,
            )
            return 200, {
                "shifts": result["items"],
                "plans": result["items"],
                "nextToken": result["nextToken"],
            }
        except AuthorizationError as exc:
            return 403, {"error": str(exc)}
        except ValueError as exc:
            return 400, {"error": str(exc)}
        except Exception:
            logger.exception("Failed to list shifts")
            return 500, {"error": "Could not load saved plans."}

    # Action completion: POST /shifts/{shift_id}/actions/{action_id}/complete
    action_match = ACTION_COMPLETE_RE.match(path)
    if action_match and method == "POST":
        try:
            shift_id, action_id = action_match.groups()
            completed = True if body is None else bool(body.get("completed", True))
            updated = repo.set_action_completed(auth.user_id, shift_id, action_id, completed=completed)
            if not updated:
                return 404, {"error": "Shift not found."}
            return 200, {"shift": updated, "completedActions": updated.get("completedActions", [])}
        except Exception:
            logger.exception("Failed to update action state")
            return 500, {"error": "Could not update action completion."}

    # Supervisor review: POST /shifts/{shift_id}/review
    review_match = SHIFT_REVIEW_RE.match(path)
    if review_match and method == "POST":
        try:
            require_role(auth, ("supervisor", "admin"))
            shift_id = review_match.group(1)
            if not body or not str(body.get("note", "")).strip():
                return 400, {"error": "Review note is required."}
            target_user = str(body.get("workerId") or auth.user_id)
            reviewed = repo.review_shift(target_user, shift_id, auth.user_id, str(body["note"]).strip()[:500])
            if not reviewed:
                return 404, {"error": "Shift not found."}
            return 200, {"shift": reviewed}
        except AuthorizationError as exc:
            return 403, {"error": str(exc)}
        except Exception:
            logger.exception("Failed to review shift")
            return 500, {"error": "Could not save supervisor review."}

    # Single shift CRUD: GET / PUT / DELETE /shifts/{shift_id}
    shift_match = SHIFT_ITEM_RE.match(path)
    if shift_match:
        shift_id = shift_match.group(1)
        if method == "GET":
            try:
                requested_worker = query.get("workerId", [None])[0]
                target_user = resolve_target_user_id(auth, requested_worker)
                item = repo.get_shift(target_user, shift_id)
                if not item:
                    return 404, {"error": "Shift not found."}
                return 200, {"shift": item}
            except AuthorizationError as exc:
                return 403, {"error": str(exc)}
            except Exception:
                logger.exception("Failed to retrieve shift")
                return 500, {"error": "Could not retrieve shift."}

        if method == "PUT":
            try:
                if not isinstance(body, dict):
                    return 400, {"error": "Shift update payload is required."}
                # If shift inputs are provided, re-assess; otherwise update metadata
                if "location" in body and "shiftStart" in body:
                    reassessed = assess_shift(
                        body.get("location"),
                        body.get("shiftStart"),
                        float(body.get("shiftHours", 8)),
                        int(body.get("outdoorPercent", 60)),
                        bool(body.get("hasShelter", True)),
                        str(body.get("workIntensity", "moderate")),
                        str(body.get("clothingLevel", "standard")),
                    )
                    reassessed["planId"] = shift_id
                    updated = repo.update_shift(auth.user_id, shift_id, reassessed)
                else:
                    updated = repo.update_shift(auth.user_id, shift_id, body)
                if not updated:
                    return 404, {"error": "Shift not found."}
                return 200, {"shift": updated}
            except ValueError as exc:
                return 400, {"error": str(exc)}
            except Exception:
                logger.exception("Failed to update shift")
                return 500, {"error": "Could not update shift."}

        if method == "DELETE":
            try:
                deleted = repo.delete_shift(auth.user_id, shift_id)
                if not deleted:
                    return 404, {"error": "Shift not found."}
                return 200, {"deleted": True, "shiftId": shift_id}
            except Exception:
                logger.exception("Failed to delete shift")
                return 500, {"error": "Could not delete shift."}

    return 404, {"error": "Route not found."}


def lambda_handler(event, context):
    req_ctx = event.get("requestContext", {})
    method = req_ctx.get("http", {}).get("method", "GET")
    path = event.get("rawPath", "/")
    query = parse_qs(event.get("rawQueryString", ""))
    headers = event.get("headers") or {}
    raw = event.get("body")
    try:
        body = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        return _json_response(400, {"error": "Request body must be valid JSON."})
    status, payload = dispatch(
        method,
        path,
        query,
        body,
        use_aws=True,
        headers=headers,
        request_context=req_ctx,
    )
    return _json_response(status, payload)


class LocalHandler(BaseHTTPRequestHandler):
    def _handle(self):
        parsed = urlparse(self.path)
        body = None
        if self.command in ("POST", "PUT"):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode()) if length else None
            except Exception:
                self._send(400, {"error": "Request body must be valid JSON."})
                return
        headers = {k.lower(): v for k, v in self.headers.items()}
        status, payload = dispatch(
            self.command,
            parsed.path,
            parse_qs(parsed.query),
            body,
            use_aws=False,
            headers=headers,
        )
        self._send(status, payload)

    def _send(self, status, payload):
        raw = json.dumps(payload, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", CORS_ORIGIN)
        self.send_header("Access-Control-Allow-Headers", "content-type,authorization,x-dev-user,x-dev-role")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    do_GET = _handle
    do_POST = _handle
    do_PUT = _handle
    do_DELETE = _handle
    do_OPTIONS = _handle

    def log_message(self, fmt, *args):
        print("[local-api] " + fmt % args)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"ThermoShift local API running at http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), LocalHandler).serve_forever()

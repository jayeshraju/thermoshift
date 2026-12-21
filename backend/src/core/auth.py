"""Amazon Cognito JWT verification, local PBKDF2 auth, and RBAC."""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any

VALID_ROLES = ("worker", "supervisor", "admin")
_LOCAL_JWT_SECRET = os.environ.get("THERMOSHIFT_JWT_SECRET") or secrets.token_hex(32)


class AuthenticationError(PermissionError):
    """Raised when a request lacks valid authentication credentials (HTTP 401)."""


class AuthorizationError(PermissionError):
    """Raised when an authenticated user lacks required permissions (HTTP 403)."""


@dataclass(frozen=True)
class AuthContext:
    """Verified identity and role for the current request."""

    user_id: str
    email: str | None = None
    role: str = "worker"
    groups: tuple[str, ...] = ()


def _normalize_role(groups: list[str] | tuple[str, ...], custom_role: str | None = None) -> str:
    lowered = {str(g).strip().lower() for g in groups if g}
    if "admin" in lowered or "administrator" in lowered:
        return "admin"
    if "supervisor" in lowered:
        return "supervisor"
    if custom_role and custom_role.strip().lower() in VALID_ROLES:
        return custom_role.strip().lower()
    return "worker"


def claims_to_auth_context(claims: dict[str, Any]) -> AuthContext:
    """Build an AuthContext from verified JWT claims."""
    sub = claims.get("sub")
    if not sub:
        raise AuthenticationError("Token is missing subject claim.")
    raw_groups = claims.get("cognito:groups") or []
    if isinstance(raw_groups, str):
        raw_groups = [raw_groups]
    groups = tuple(str(g) for g in raw_groups)
    role = _normalize_role(groups, claims.get("custom:role"))
    return AuthContext(
        user_id=str(sub),
        email=claims.get("email"),
        role=role,
        groups=groups,
    )


@lru_cache(maxsize=4)
def _get_jwk_client(jwks_url: str):
    import jwt

    return jwt.PyJWKClient(jwks_url)


def verify_cognito_jwt(
    token: str,
    region: str,
    user_pool_id: str,
    client_id: str,
) -> AuthContext:
    """Verify a Cognito RS256 ID or Access JWT (signature, issuer, audience, expiry)."""
    import jwt

    issuer = f"https://cognito-idp.{region}.amazonaws.com/{user_pool_id}"
    jwks_url = f"{issuer}/.well-known/jwks.json"
    try:
        jwk_client = _get_jwk_client(jwks_url)
        signing_key = jwk_client.get_signing_key_from_jwt(token)
        # Decode first without audience so we can validate both id (aud) and access (client_id) tokens cleanly.
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=issuer,
            options={"verify_aud": False, "require": ["exp", "iss", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Authentication token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid authentication token.") from exc

    token_use = claims.get("token_use")
    if token_use == "id":
        if claims.get("aud") != client_id:
            raise AuthenticationError("Token audience does not match application client.")
    elif token_use == "access":
        if claims.get("client_id") != client_id:
            raise AuthenticationError("Access token client_id does not match application client.")
    else:
        raise AuthenticationError("Unsupported token_use claim.")

    return claims_to_auth_context(claims)


def hash_password(password: str) -> str:
    """Hash a password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    salt = os.urandom(16)
    iterations = 200_000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification of a PBKDF2-HMAC-SHA256 password hash."""
    try:
        algo, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iter_str),
        )
        return hmac.compare_digest(digest.hex(), hash_hex)
    except Exception:
        return False


def issue_local_jwt(user_id: str, email: str, role: str, full_name: str = "") -> str:
    """Issue a signed HS256 JWT for local/standalone authentication."""
    import jwt

    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "name": full_name,
        "custom:role": role if role in VALID_ROLES else "worker",
        "iss": "thermoshift-local",
        "iat": now,
        "exp": now + timedelta(hours=24),
    }
    return jwt.encode(payload, _LOCAL_JWT_SECRET, algorithm="HS256")


def verify_local_jwt(token: str) -> AuthContext:
    """Verify a local HS256 JWT issued by ThermoShift."""
    import jwt

    try:
        claims = jwt.decode(
            token,
            _LOCAL_JWT_SECRET,
            algorithms=["HS256"],
            issuer="thermoshift-local",
            options={"require": ["exp", "iss", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Session expired. Please sign in again.") from exc
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid authentication token.") from exc
    return claims_to_auth_context(claims)


def authenticate_request(
    headers: dict[str, str],
    request_context: dict[str, Any] | None = None,
) -> AuthContext:
    """Authenticate an incoming HTTP/Lambda request.

    Priority:
    1. API Gateway JWT Authorizer verified claims (when present).
    2. Bearer JWT verified against Cognito JWKS (when Cognito env vars are set).
    3. Local HS256 Bearer JWT (when Cognito is unconfigured and Bearer token is supplied).
    4. Local development mode (only when Cognito is unconfigured and AUTH_MODE != 'strict').
    """
    normalized = {str(k).lower(): v for k, v in (headers or {}).items()}

    # 1. API Gateway HTTP API JWT Authorizer claims
    jwt_claims = (
        (request_context or {})
        .get("authorizer", {})
        .get("jwt", {})
        .get("claims")
    )
    if isinstance(jwt_claims, dict) and jwt_claims.get("sub"):
        return claims_to_auth_context(jwt_claims)

    auth_header = normalized.get("authorization", "")
    pool_id = os.environ.get("COGNITO_USER_POOL_ID", "").strip()
    client_id = os.environ.get("COGNITO_CLIENT_ID", "").strip()
    region = os.environ.get("COGNITO_REGION") or os.environ.get("AWS_REGION", "ap-south-1")
    auth_mode = os.environ.get("THERMOSHIFT_AUTH_MODE", "dev").strip().lower()

    if pool_id and client_id:
        if not auth_header.startswith("Bearer "):
            raise AuthenticationError("Missing Bearer authorization token.")
        token = auth_header[7:].strip()
        if not token:
            raise AuthenticationError("Empty authorization token.")
        return verify_cognito_jwt(token, region=region, user_pool_id=pool_id, client_id=client_id)

    # Local HS256 Bearer token support
    if auth_header:
        if not auth_header.startswith("Bearer ") or len(auth_header) <= 7:
            raise AuthenticationError("Invalid authorization header format.")
        return verify_local_jwt(auth_header[7:].strip())

    # Strict mode without Cognito configured must fail closed
    if auth_mode == "strict":
        raise AuthenticationError("Authentication provider is not configured.")

    dev_user = normalized.get("x-dev-user", "").strip() or "local-dev-user"
    dev_role = normalized.get("x-dev-role", "worker").strip().lower()
    if dev_role not in VALID_ROLES:
        dev_role = "worker"
    return AuthContext(user_id=dev_user, email=f"{dev_user}@local.dev", role=dev_role, groups=(dev_role,))


def require_role(auth: AuthContext, allowed_roles: tuple[str, ...]) -> None:
    """Enforce role-based permissions on the backend."""
    if auth.role not in allowed_roles:
        raise AuthorizationError("You do not have permission to perform this action.")


def resolve_target_user_id(auth: AuthContext, requested_worker_id: str | None) -> str:
    """Enforce user isolation: only supervisors/admins may query another user's shifts."""
    if not requested_worker_id or requested_worker_id == auth.user_id:
        return auth.user_id
    require_role(auth, ("supervisor", "admin"))
    return requested_worker_id.strip()

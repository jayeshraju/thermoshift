"""Repository layer for user profiles, shift plans, and action completions."""
from __future__ import annotations

import base64
import json
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any


def _to_decimal(value: Any) -> Any:
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: _to_decimal(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_to_decimal(v) for v in value]
    return value


def _from_decimal(value: Any) -> Any:
    if isinstance(value, Decimal):
        return int(value) if value == int(value) else float(value)
    if isinstance(value, dict):
        return {k: _from_decimal(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_decimal(v) for v in value]
    return value


def _encode_cursor(key: dict[str, Any] | None) -> str | None:
    if not key:
        return None
    raw = json.dumps(key, default=str).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _decode_cursor(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii")).decode("utf-8")
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except Exception as exc:
        raise ValueError("Invalid pagination token.") from exc


class ShiftRepository(ABC):
    """Persistence contract for user-scoped profiles and shift plans."""

    @abstractmethod
    def get_auth_user(self, email: str) -> dict[str, Any] | None:
        """Retrieve an authentication account by normalized email."""

    @abstractmethod
    def create_auth_user(self, email: str, user_record: dict[str, Any]) -> dict[str, Any]:
        """Persist a new authentication account."""

    @abstractmethod
    def get_profile(self, user_id: str) -> dict[str, Any] | None:
        """Retrieve a user's profile."""

    @abstractmethod
    def put_profile(self, user_id: str, profile: dict[str, Any]) -> dict[str, Any]:
        """Create or update a user's profile."""

    @abstractmethod
    def create_shift(self, user_id: str, shift: dict[str, Any]) -> dict[str, Any]:
        """Persist a new shift assessment plan for ``user_id``."""

    @abstractmethod
    def get_shift(self, user_id: str, shift_id: str) -> dict[str, Any] | None:
        """Retrieve a single shift owned by ``user_id``."""

    @abstractmethod
    def update_shift(self, user_id: str, shift_id: str, shift: dict[str, Any]) -> dict[str, Any] | None:
        """Update an existing shift owned by ``user_id``."""

    @abstractmethod
    def delete_shift(self, user_id: str, shift_id: str) -> bool:
        """Delete a shift owned by ``user_id``. Returns True if deleted."""

    @abstractmethod
    def list_shifts(
        self,
        user_id: str,
        limit: int = 20,
        next_token: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        """List shifts for ``user_id`` with pagination and optional ISO date filters."""

    @abstractmethod
    def set_action_completed(
        self,
        user_id: str,
        shift_id: str,
        action_id: str,
        completed: bool = True,
    ) -> dict[str, Any] | None:
        """Mark a recommended action completed or pending on a shift."""

    @abstractmethod
    def review_shift(
        self,
        target_user_id: str,
        shift_id: str,
        reviewer_id: str,
        review_note: str,
    ) -> dict[str, Any] | None:
        """Attach a supervisor review note to a shift."""


class InMemoryShiftRepository(ShiftRepository):
    """In-memory repository for local development and unit tests."""

    def __init__(self) -> None:
        self._auth_users: dict[str, dict[str, Any]] = {}
        self._profiles: dict[str, dict[str, Any]] = {}
        self._shifts: dict[str, dict[str, dict[str, Any]]] = {}

    def get_auth_user(self, email: str) -> dict[str, Any] | None:
        user = self._auth_users.get(email.strip().lower())
        return dict(user) if user else None

    def create_auth_user(self, email: str, user_record: dict[str, Any]) -> dict[str, Any]:
        key = email.strip().lower()
        if key in self._auth_users:
            raise ValueError("An account with this email already exists.")
        record = {**user_record, "email": key}
        self._auth_users[key] = record
        return dict(record)

    def get_profile(self, user_id: str) -> dict[str, Any] | None:
        prof = self._profiles.get(user_id)
        return dict(prof) if prof else None

    def put_profile(self, user_id: str, profile: dict[str, Any]) -> dict[str, Any]:
        record = {
            **profile,
            "userId": user_id,
            "updatedAt": datetime.now(timezone.utc).isoformat(),
        }
        self._profiles[user_id] = record
        return dict(record)

    def create_shift(self, user_id: str, shift: dict[str, Any]) -> dict[str, Any]:
        user_shifts = self._shifts.setdefault(user_id, {})
        shift_id = shift["planId"]
        record = {
            **shift,
            "shiftId": shift_id,
            "userId": user_id,
            "completedActions": list(shift.get("completedActions") or []),
            "updatedAt": datetime.now(timezone.utc).isoformat(),
        }
        user_shifts[shift_id] = record
        return dict(record)

    def get_shift(self, user_id: str, shift_id: str) -> dict[str, Any] | None:
        item = self._shifts.get(user_id, {}).get(shift_id)
        return dict(item) if item else None

    def update_shift(self, user_id: str, shift_id: str, shift: dict[str, Any]) -> dict[str, Any] | None:
        existing = self._shifts.get(user_id, {}).get(shift_id)
        if not existing:
            return None
        record = {
            **existing,
            **shift,
            "planId": shift_id,
            "shiftId": shift_id,
            "userId": user_id,
            "updatedAt": datetime.now(timezone.utc).isoformat(),
        }
        self._shifts[user_id][shift_id] = record
        return dict(record)

    def delete_shift(self, user_id: str, shift_id: str) -> bool:
        user_shifts = self._shifts.get(user_id, {})
        if shift_id not in user_shifts:
            return False
        del user_shifts[shift_id]
        return True

    def list_shifts(
        self,
        user_id: str,
        limit: int = 20,
        next_token: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(int(limit), 50))
        items = list(self._shifts.get(user_id, {}).values())

        if start_date:
            items = [x for x in items if (x.get("shiftStart") or "")[:10] >= start_date]
        if end_date:
            items = [x for x in items if (x.get("shiftStart") or "")[:10] <= end_date]

        items.sort(key=lambda x: (x.get("shiftStart") or "", x.get("createdAt") or ""), reverse=True)

        offset = 0
        if next_token:
            cursor = _decode_cursor(next_token)
            offset = int(cursor.get("offset", 0)) if cursor else 0

        page = items[offset : offset + safe_limit]
        has_more = offset + safe_limit < len(items)
        return {
            "items": [dict(x) for x in page],
            "nextToken": _encode_cursor({"offset": offset + safe_limit}) if has_more else None,
        }

    def set_action_completed(
        self,
        user_id: str,
        shift_id: str,
        action_id: str,
        completed: bool = True,
    ) -> dict[str, Any] | None:
        item = self._shifts.get(user_id, {}).get(shift_id)
        if not item:
            return None
        current = list(item.get("completedActions") or [])
        if completed and action_id not in current:
            current.append(action_id)
        elif not completed and action_id in current:
            current.remove(action_id)
        item["completedActions"] = current
        item["updatedAt"] = datetime.now(timezone.utc).isoformat()
        return dict(item)

    def review_shift(
        self,
        target_user_id: str,
        shift_id: str,
        reviewer_id: str,
        review_note: str,
    ) -> dict[str, Any] | None:
        item = self._shifts.get(target_user_id, {}).get(shift_id)
        if not item:
            return None
        item["supervisorReview"] = {
            "reviewerId": reviewer_id,
            "note": review_note,
            "reviewedAt": datetime.now(timezone.utc).isoformat(),
        }
        item["updatedAt"] = datetime.now(timezone.utc).isoformat()
        return dict(item)


class DynamoDBShiftRepository(ShiftRepository):
    """Single-table DynamoDB repository using PK/SK and GSI1 (no table scans).

    Key design:
      Profile: PK = USER#<user_id>, SK = PROFILE
      Shift:   PK = USER#<user_id>, SK = SHIFT#<shift_id>
               GSI1PK = USER#<user_id>, GSI1SK = SHIFT#<shift_start>#<shift_id>
    """

    def __init__(self, table_name: str, resource: Any = None) -> None:
        if not table_name:
            raise RuntimeError("THERMOSHIFT_TABLE / PLANS_TABLE is not configured.")
        if resource is None:
            import boto3

            resource = boto3.resource("dynamodb")
        self._table = resource.Table(table_name)

    @staticmethod
    def _pk(user_id: str) -> str:
        return f"USER#{user_id}"

    @staticmethod
    def _shift_sk(shift_id: str) -> str:
        return f"SHIFT#{shift_id}"

    @staticmethod
    def _gsi1_sk(shift_start: str, shift_id: str) -> str:
        return f"SHIFT#{shift_start}#{shift_id}"

    @staticmethod
    def _strip_keys(item: dict[str, Any]) -> dict[str, Any]:
        cleaned = _from_decimal(dict(item))
        for k in ("PK", "SK", "GSI1PK", "GSI1SK", "entityType"):
            cleaned.pop(k, None)
        return cleaned

    def get_auth_user(self, email: str) -> dict[str, Any] | None:
        key = email.strip().lower()
        resp = self._table.get_item(Key={"PK": f"AUTH#{key}", "SK": "ACCOUNT"})
        item = resp.get("Item")
        return self._strip_keys(item) if item else None

    def create_auth_user(self, email: str, user_record: dict[str, Any]) -> dict[str, Any]:
        key = email.strip().lower()
        if self.get_auth_user(key) is not None:
            raise ValueError("An account with this email already exists.")
        item = {
            **user_record,
            "PK": f"AUTH#{key}",
            "SK": "ACCOUNT",
            "entityType": "AUTH_ACCOUNT",
            "email": key,
        }
        self._table.put_item(Item=_to_decimal(item))
        return self._strip_keys(item)

    def get_profile(self, user_id: str) -> dict[str, Any] | None:
        resp = self._table.get_item(Key={"PK": self._pk(user_id), "SK": "PROFILE"})
        item = resp.get("Item")
        return self._strip_keys(item) if item else None

    def put_profile(self, user_id: str, profile: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        item = {
            **profile,
            "PK": self._pk(user_id),
            "SK": "PROFILE",
            "entityType": "PROFILE",
            "userId": user_id,
            "updatedAt": now,
        }
        self._table.put_item(Item=_to_decimal(item))
        return self._strip_keys(item)

    def create_shift(self, user_id: str, shift: dict[str, Any]) -> dict[str, Any]:
        shift_id = shift["planId"]
        shift_start = shift.get("shiftStart") or datetime.now(timezone.utc).isoformat()
        now = datetime.now(timezone.utc).isoformat()
        item = {
            **shift,
            "PK": self._pk(user_id),
            "SK": self._shift_sk(shift_id),
            "GSI1PK": self._pk(user_id),
            "GSI1SK": self._gsi1_sk(shift_start, shift_id),
            "entityType": "SHIFT",
            "shiftId": shift_id,
            "userId": user_id,
            "completedActions": list(shift.get("completedActions") or []),
            "updatedAt": now,
        }
        self._table.put_item(Item=_to_decimal(item))
        return self._strip_keys(item)

    def get_shift(self, user_id: str, shift_id: str) -> dict[str, Any] | None:
        resp = self._table.get_item(Key={"PK": self._pk(user_id), "SK": self._shift_sk(shift_id)})
        item = resp.get("Item")
        return self._strip_keys(item) if item else None

    def update_shift(self, user_id: str, shift_id: str, shift: dict[str, Any]) -> dict[str, Any] | None:
        existing = self.get_shift(user_id, shift_id)
        if not existing:
            return None
        merged = {
            **existing,
            **shift,
            "planId": shift_id,
            "shiftId": shift_id,
            "userId": user_id,
        }
        return self.create_shift(user_id, merged)

    def delete_shift(self, user_id: str, shift_id: str) -> bool:
        existing = self.get_shift(user_id, shift_id)
        if not existing:
            return False
        self._table.delete_item(Key={"PK": self._pk(user_id), "SK": self._shift_sk(shift_id)})
        return True

    def list_shifts(
        self,
        user_id: str,
        limit: int = 20,
        next_token: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        from boto3.dynamodb.conditions import Key

        safe_limit = max(1, min(int(limit), 50))
        pk_cond = Key("GSI1PK").eq(self._pk(user_id))
        if start_date and end_date:
            key_cond = pk_cond & Key("GSI1SK").between(f"SHIFT#{start_date}", f"SHIFT#{end_date}\uffff")
        elif start_date:
            key_cond = pk_cond & Key("GSI1SK").gte(f"SHIFT#{start_date}")
        elif end_date:
            key_cond = pk_cond & Key("GSI1SK").between("SHIFT#", f"SHIFT#{end_date}\uffff")
        else:
            key_cond = pk_cond & Key("GSI1SK").begins_with("SHIFT#")

        kwargs: dict[str, Any] = {
            "IndexName": "GSI1",
            "KeyConditionExpression": key_cond,
            "ScanIndexForward": False,
            "Limit": safe_limit,
        }
        start_key = _decode_cursor(next_token)
        if start_key:
            kwargs["ExclusiveStartKey"] = start_key

        resp = self._table.query(**kwargs)
        items = [self._strip_keys(item) for item in resp.get("Items", [])]
        return {
            "items": items,
            "nextToken": _encode_cursor(resp.get("LastEvaluatedKey")),
        }

    def set_action_completed(
        self,
        user_id: str,
        shift_id: str,
        action_id: str,
        completed: bool = True,
    ) -> dict[str, Any] | None:
        existing = self.get_shift(user_id, shift_id)
        if not existing:
            return None
        current = list(existing.get("completedActions") or [])
        if completed and action_id not in current:
            current.append(action_id)
        elif not completed and action_id in current:
            current.remove(action_id)
        now = datetime.now(timezone.utc).isoformat()
        self._table.update_item(
            Key={"PK": self._pk(user_id), "SK": self._shift_sk(shift_id)},
            UpdateExpression="SET completedActions = :ca, updatedAt = :u",
            ExpressionAttributeValues={":ca": current, ":u": now},
        )
        existing["completedActions"] = current
        existing["updatedAt"] = now
        return existing

    def review_shift(
        self,
        target_user_id: str,
        shift_id: str,
        reviewer_id: str,
        review_note: str,
    ) -> dict[str, Any] | None:
        existing = self.get_shift(target_user_id, shift_id)
        if not existing:
            return None
        now = datetime.now(timezone.utc).isoformat()
        review = {
            "reviewerId": reviewer_id,
            "note": review_note,
            "reviewedAt": now,
        }
        self._table.update_item(
            Key={"PK": self._pk(target_user_id), "SK": self._shift_sk(shift_id)},
            UpdateExpression="SET supervisorReview = :sr, updatedAt = :u",
            ExpressionAttributeValues={":sr": review, ":u": now},
        )
        existing["supervisorReview"] = review
        existing["updatedAt"] = now
        return existing

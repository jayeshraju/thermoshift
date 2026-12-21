"""Integration tests for Phase 6-7 Auth, RBAC, Rate Limiting, and REST API."""
from __future__ import annotations

import os
import unittest
from unittest.mock import patch

import app
from src.core.rate_limit import RateLimiter
from src.repositories.shift_repository import InMemoryShiftRepository


class AuthAndApiTests(unittest.TestCase):
    def setUp(self):
        app.LOCAL_REPOSITORY = InMemoryShiftRepository()
        app.RATE_LIMITER = RateLimiter(max_requests=120, window_seconds=60)

    def test_strict_mode_rejects_unauthenticated_requests(self):
        with patch.dict(os.environ, {"THERMOSHIFT_AUTH_MODE": "strict"}, clear=False):
            status, data = app.dispatch("GET", "/shifts", {}, None, False, headers={})
            self.assertEqual(status, 401)
            self.assertIn("error", data)

    def test_api_gateway_jwt_claims_and_user_isolation(self):
        worker_a_ctx = {"authorizer": {"jwt": {"claims": {"sub": "worker-a", "email": "a@example.com"}}}}
        worker_b_ctx = {"authorizer": {"jwt": {"claims": {"sub": "worker-b", "email": "b@example.com"}}}}
        sup_ctx = {
            "authorizer": {
                "jwt": {
                    "claims": {
                        "sub": "sup-1",
                        "email": "sup@example.com",
                        "cognito:groups": ["supervisor"],
                    }
                }
            }
        }

        # Worker A saves a shift
        status, saved = app.dispatch(
            "POST",
            "/shifts",
            {},
            {"planId": "shift-a1", "city": "Shimla", "shiftStart": "2026-12-18T08:00"},
            False,
            request_context=worker_a_ctx,
        )
        self.assertEqual(status, 200)
        self.assertEqual(saved["planId"], "shift-a1")

        # Worker B cannot access Worker A's shift
        status, _ = app.dispatch(
            "GET",
            "/shifts/shift-a1",
            {},
            None,
            False,
            request_context=worker_b_ctx,
        )
        self.assertEqual(status, 404)

        status, _ = app.dispatch(
            "GET",
            "/shifts",
            {"workerId": ["worker-a"]},
            None,
            False,
            request_context=worker_b_ctx,
        )
        self.assertEqual(status, 403)

        # Worker A cannot post supervisor review
        status, _ = app.dispatch(
            "POST",
            "/shifts/shift-a1/review",
            {},
            {"workerId": "worker-a", "note": "Self review"},
            False,
            request_context=worker_a_ctx,
        )
        self.assertEqual(status, 403)

        # Supervisor CAN view and review Worker A's shift
        status, listed = app.dispatch(
            "GET",
            "/shifts",
            {"workerId": ["worker-a"]},
            None,
            False,
            request_context=sup_ctx,
        )
        self.assertEqual(status, 200)
        self.assertEqual(len(listed["shifts"]), 1)

        status, reviewed = app.dispatch(
            "POST",
            "/shifts/shift-a1/review",
            {},
            {"workerId": "worker-a", "note": "Wear windproof outer layer."},
            False,
            request_context=sup_ctx,
        )
        self.assertEqual(status, 200)
        self.assertEqual(reviewed["shift"]["supervisorReview"]["reviewerId"], "sup-1")

    def test_action_completion_and_profile_endpoints(self):
        headers = {"x-dev-user": "worker-x", "x-dev-role": "worker"}
        app.dispatch("POST", "/shifts", {}, {"planId": "s1", "city": "Leh", "shiftStart": "2026-12-18T09:00"}, False, headers=headers)

        status, res = app.dispatch(
            "POST",
            "/shifts/s1/actions/insulated-layers/complete",
            {},
            {"completed": True},
            False,
            headers=headers,
        )
        self.assertEqual(status, 200)
        self.assertIn("insulated-layers", res["completedActions"])

        status, prof = app.dispatch(
            "PUT",
            "/profile",
            {},
            {"fullName": "Rohan", "team": "Grid-2", "role": "admin"},  # role injection attempt
            False,
            headers=headers,
        )
        self.assertEqual(status, 200)
        self.assertEqual(prof["profile"]["role"], "worker")  # JWT/verified role preserved

    def test_rate_limiter_returns_429(self):
        app.RATE_LIMITER = RateLimiter(max_requests=2, window_seconds=60)
        headers = {"x-forwarded-for": "198.51.100.10"}
        self.assertEqual(app.dispatch("GET", "/locations", {"query": ["a"]}, None, False, headers=headers)[0], 200)
        self.assertEqual(app.dispatch("GET", "/locations", {"query": ["a"]}, None, False, headers=headers)[0], 200)
        self.assertEqual(app.dispatch("GET", "/locations", {"query": ["a"]}, None, False, headers=headers)[0], 429)

    def test_local_register_login_and_jwt_protection(self):
        status, reg = app.dispatch(
            "POST",
            "/auth/register",
            {},
            {
                "email": "crew.lead@example.com",
                "password": "WinterShift99",
                "fullName": "Crew Lead",
                "role": "supervisor",
            },
            False,
        )
        self.assertEqual(status, 201)
        self.assertTrue(reg["token"])
        self.assertEqual(reg["user"]["role"], "supervisor")

        # Duplicate email rejected
        status, _ = app.dispatch(
            "POST",
            "/auth/register",
            {},
            {"email": "crew.lead@example.com", "password": "WinterShift99"},
            False,
        )
        self.assertEqual(status, 400)

        # Wrong password rejected
        status, _ = app.dispatch(
            "POST",
            "/auth/login",
            {},
            {"email": "crew.lead@example.com", "password": "WrongPassword"},
            False,
        )
        self.assertEqual(status, 401)

        # Valid login + /auth/me with Bearer token
        status, login_res = app.dispatch(
            "POST",
            "/auth/login",
            {},
            {"email": "crew.lead@example.com", "password": "WinterShift99"},
            False,
        )
        self.assertEqual(status, 200)
        status, me = app.dispatch(
            "GET",
            "/auth/me",
            {},
            None,
            False,
            headers={"authorization": f"Bearer {login_res['token']}"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(me["user"]["email"], "crew.lead@example.com")
        self.assertEqual(me["user"]["role"], "supervisor")


if __name__ == "__main__":
    unittest.main()

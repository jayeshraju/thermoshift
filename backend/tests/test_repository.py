"""Unit tests for Phase 5 ShiftRepository (InMemory & DynamoDB)."""
from __future__ import annotations

import unittest
from unittest.mock import MagicMock

from src.repositories.shift_repository import (
    DynamoDBShiftRepository,
    InMemoryShiftRepository,
)


class InMemoryRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryShiftRepository()

    def test_profile_roundtrip(self):
        self.assertIsNone(self.repo.get_profile("u1"))
        saved = self.repo.put_profile("u1", {"fullName": "Aarav", "team": "North"})
        self.assertEqual(saved["userId"], "u1")
        self.assertEqual(self.repo.get_profile("u1")["fullName"], "Aarav")

    def test_user_isolation_and_crud(self):
        self.repo.create_shift("u1", {"planId": "s1", "city": "Shimla", "shiftStart": "2026-12-18T08:00"})
        self.assertIsNotNone(self.repo.get_shift("u1", "s1"))
        self.assertIsNone(self.repo.get_shift("u2", "s1"))
        self.assertFalse(self.repo.delete_shift("u2", "s1"))
        self.assertTrue(self.repo.delete_shift("u1", "s1"))
        self.assertIsNone(self.repo.get_shift("u1", "s1"))

    def test_pagination_and_date_filtering(self):
        for i, day in enumerate(["15", "16", "17", "18", "19"], start=1):
            self.repo.create_shift(
                "u1",
                {"planId": f"s{i}", "city": "Leh", "shiftStart": f"2026-12-{day}T09:00"},
            )

        page1 = self.repo.list_shifts("u1", limit=2)
        self.assertEqual(len(page1["items"]), 2)
        self.assertIsNotNone(page1["nextToken"])
        page2 = self.repo.list_shifts("u1", limit=2, next_token=page1["nextToken"])
        self.assertEqual(len(page2["items"]), 2)
        self.assertNotEqual(page1["items"][0]["planId"], page2["items"][0]["planId"])

        filtered = self.repo.list_shifts("u1", start_date="2026-12-17", end_date="2026-12-18")
        self.assertEqual([x["planId"] for x in filtered["items"]], ["s4", "s3"])

    def test_action_completion_and_supervisor_review(self):
        self.repo.create_shift("u1", {"planId": "s1", "city": "Manali", "shiftStart": "2026-12-18T08:00"})
        updated = self.repo.set_action_completed("u1", "s1", "insulated-layers", completed=True)
        self.assertEqual(updated["completedActions"], ["insulated-layers"])
        updated = self.repo.set_action_completed("u1", "s1", "insulated-layers", completed=False)
        self.assertEqual(updated["completedActions"], [])

        reviewed = self.repo.review_shift("u1", "s1", "sup-1", "Approved with 45m warm-up breaks.")
        self.assertEqual(reviewed["supervisorReview"]["reviewerId"], "sup-1")


class DynamoDBRepositoryTests(unittest.TestCase):
    def test_dynamodb_repository_uses_pk_sk_and_gsi1_query_not_scan(self):
        mock_table = MagicMock()
        mock_resource = MagicMock()
        mock_resource.Table.return_value = mock_table
        repo = DynamoDBShiftRepository("thermoshift-test", resource=mock_resource)

        repo.create_shift("user-abc", {"planId": "plan-1", "shiftStart": "2026-12-18T10:00", "score": 42.5})
        mock_table.put_item.assert_called_once()
        put_item = mock_table.put_item.call_args.kwargs["Item"]
        self.assertEqual(put_item["PK"], "USER#user-abc")
        self.assertEqual(put_item["SK"], "SHIFT#plan-1")
        self.assertEqual(put_item["GSI1PK"], "USER#user-abc")

        mock_table.query.return_value = {"Items": [put_item]}
        listed = repo.list_shifts("user-abc", limit=10, start_date="2026-12-01", end_date="2026-12-31")
        mock_table.query.assert_called_once()
        mock_table.scan.assert_not_called()
        self.assertEqual(len(listed["items"]), 1)
        self.assertNotIn("PK", listed["items"][0])


if __name__ == "__main__":
    unittest.main()

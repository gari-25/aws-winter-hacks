import json
import unittest
from unittest.mock import MagicMock, patch

from backend.api import handler
from backend.database.repository import RepositoryError


def api_event(method, path, body=None, query=None):
    event = {
        "rawPath": path,
        "requestContext": {"http": {"method": method, "path": path}},
        "queryStringParameters": query,
    }
    if body is not None:
        event["body"] = json.dumps(body) if not isinstance(body, str) else body
    return event


def guest_payload(**overrides):
    guest = {
        "id": "G010",
        "name": "Late RSVP Guest",
        "familyId": "F009",
        "isElderly": False,
        "wheelchairRequired": False,
        "avoidDraft": False,
        "mustSeparateFrom": [],
    }
    guest.update(overrides)
    return guest


class TestGuestRoutes(unittest.TestCase):

    @patch("backend.api.handler.repository")
    def test_get_guests(self, repo):
        repo.get_guests.return_value = [
            {"weddingId": "W1", "id": "G001", "name": "Aarav"}
        ]
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1/guests"), None
        )
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["weddingId"], "W1")
        self.assertEqual(len(data["guests"]), 1)
        repo.get_guests.assert_called_once_with("W1")

    @patch("backend.api.handler.repository")
    def test_get_tables(self, repo):
        repo.get_tables.return_value = [
            {"weddingId": "W1", "id": "T01", "capacity": 8}
        ]
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1/tables"), None
        )
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["tables"][0]["id"], "T01")

    @patch("backend.api.handler.repository")
    def test_upsert_guest_adds_new_guest(self, repo):
        repo.get_guest.return_value = None
        response = handler.lambda_handler(
            api_event("POST", "/weddings/W1/guests", guest_payload()), None
        )
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["guest"]["id"], "G010")

        repo.create_wedding.assert_called_once_with("W1")
        repo.get_guest.assert_called_once_with("W1", "G010")
        repo.add_guests.assert_called_once()
        added = repo.add_guests.call_args[0][1]
        self.assertEqual(added[0]["id"], "G010")
        self.assertEqual(added[0]["name"], "Late RSVP Guest")
        repo.update_guest.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_upsert_guest_updates_existing(self, repo):
        repo.get_guest.return_value = {"weddingId": "W1", "id": "G010"}
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/guests",
                guest_payload(name="Updated Name"),
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 200)
        repo.update_guest.assert_called_once()
        args = repo.update_guest.call_args[0]
        self.assertEqual(args[0], "W1")
        self.assertEqual(args[1], "G010")
        self.assertEqual(args[2]["name"], "Updated Name")
        self.assertNotIn("id", args[2])
        repo.add_guests.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_upsert_guest_invalid_payload(self, repo):
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/guests",
                guest_payload(name=""),
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)
        repo.add_guests.assert_not_called()
        repo.update_guest.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_upsert_guest_invalid_bool(self, repo):
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/guests",
                guest_payload(isElderly="yes"),
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)

    @patch("backend.api.handler.repository")
    def test_upsert_guest_strips_self_separation(self, repo):
        repo.get_guest.return_value = None
        handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/guests",
                guest_payload(mustSeparateFrom=["G010", "G002"]),
            ),
            None,
        )
        added = repo.add_guests.call_args[0][1][0]
        self.assertEqual(added["mustSeparateFrom"], ["G002"])

    @patch("backend.api.handler.repository")
    def test_delete_guest(self, repo):
        repo.get_guest.return_value = {"weddingId": "W1", "id": "G010"}
        repo.get_guests.return_value = [
            {"weddingId": "W1", "id": "G002",
             "mustSeparateFrom": ["G010", "G003"]},
            {"weddingId": "W1", "id": "G003", "mustSeparateFrom": []},
        ]

        response = handler.lambda_handler(
            api_event(
                "POST", "/weddings/W1/guests/delete", {"guestId": "G010"}
            ),
            None,
        )

        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["deleted"], "G010")
        repo.delete_guest.assert_called_once_with("W1", "G010")
        # Separation references to the deleted guest are cleaned up.
        repo.update_guest.assert_called_once_with(
            "W1", "G002", {"mustSeparateFrom": ["G003"]}
        )

    @patch("backend.api.handler.repository")
    def test_delete_guest_not_found(self, repo):
        repo.get_guest.return_value = None
        response = handler.lambda_handler(
            api_event(
                "POST", "/weddings/W1/guests/delete", {"guestId": "G999"}
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 404)
        repo.delete_guest.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_delete_guest_missing_id(self, repo):
        response = handler.lambda_handler(
            api_event("POST", "/weddings/W1/guests/delete", {}), None
        )
        self.assertEqual(response["statusCode"], 400)


class TestSeatingPlanRoutes(unittest.TestCase):

    @patch("backend.api.handler.repository")
    def test_get_latest_plan(self, repo):
        repo.get_latest_seating_plan.return_value = {
            "weddingId": "W1",
            "status": "success",
            "assignments": [],
        }
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1/seating-plans/latest"), None
        )
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["result"]["status"], "success")

    @patch("backend.api.handler.repository")
    def test_get_latest_plan_none(self, repo):
        repo.get_latest_seating_plan.return_value = None
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1/seating-plans/latest"), None
        )
        self.assertEqual(response["statusCode"], 404)

    @patch("backend.api.handler.repository")
    def test_get_latest_valid_plan(self, repo):
        repo.get_latest_valid_seating_plan.return_value = {
            "weddingId": "W1",
            "status": "success",
        }
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1/seating-plans/latest-valid"), None
        )
        self.assertEqual(response["statusCode"], 200)
        repo.get_latest_valid_seating_plan.assert_called_once_with("W1")


class TestAllocateRoutes(unittest.TestCase):

    @patch("backend.api.handler.stepfunctions")
    @patch("backend.api.handler.STATE_MACHINE_ARN", "arn:aws:states:test")
    def test_start_allocation_passes_wedding_id(self, sfn):
        sfn.start_execution.return_value = {
            "executionArn": "arn:exec:1"
        }
        body = {
            "weddingId": "W1",
            "guests": [{"id": "G1"}],
            "tables": [{"id": "T1"}],
        }
        response = handler.lambda_handler(
            api_event("POST", "/allocate", body), None
        )
        self.assertEqual(response["statusCode"], 202)

        sent = json.loads(sfn.start_execution.call_args[1]["input"])
        self.assertEqual(sent["weddingId"], "W1")
        self.assertEqual(sent["guests"], [{"id": "G1"}])

    @patch("backend.api.handler.stepfunctions")
    @patch("backend.api.handler.STATE_MACHINE_ARN", "arn:aws:states:test")
    def test_start_allocation_validates_body(self, sfn):
        response = handler.lambda_handler(
            api_event("POST", "/allocate", {"guests": "nope"}), None
        )
        self.assertEqual(response["statusCode"], 400)
        sfn.start_execution.assert_not_called()

    @patch("backend.api.handler.stepfunctions")
    def test_get_allocation_status_completed(self, sfn):
        sfn.describe_execution.return_value = {
            "status": "SUCCEEDED",
            "output": json.dumps({
                "statusCode": 200,
                "body": json.dumps({
                    "status": "success",
                    "assignments": [],
                    "unassignedGuests": [],
                    "constraintViolations": [],
                }),
            }),
        }
        response = handler.lambda_handler(
            api_event(
                "GET",
                "/allocate",
                query={"executionArn": "arn:exec:1"},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["status"], "completed")
        self.assertEqual(data["result"]["status"], "success")


    @patch("backend.api.handler.stepfunctions")
    @patch("backend.api.handler.STATE_MACHINE_ARN", "arn:aws:states:test")
    def test_start_allocation_malformed_json(self, sfn):
        response = handler.lambda_handler(
            api_event("POST", "/allocate", "{not valid json"), None
        )
        self.assertEqual(response["statusCode"], 400)
        sfn.start_execution.assert_not_called()

    @patch("backend.api.handler.stepfunctions")
    @patch("backend.api.handler.STATE_MACHINE_ARN", "arn:aws:states:test")
    def test_start_allocation_missing_guests(self, sfn):
        response = handler.lambda_handler(
            api_event("POST", "/allocate", {"tables": []}), None
        )
        self.assertEqual(response["statusCode"], 400)
        sfn.start_execution.assert_not_called()

    def test_get_allocation_status_requires_arn(self):
        response = handler.lambda_handler(
            api_event("GET", "/allocate"), None
        )
        self.assertEqual(response["statusCode"], 400)

    @patch("backend.api.handler.stepfunctions")
    def test_get_allocation_status_failed_hides_cause(self, sfn):
        sfn.describe_execution.return_value = {
            "status": "FAILED",
            "cause": "Lambda.Unknown: internal stack detail mongodb://user:pw@host",
        }
        response = handler.lambda_handler(
            api_event(
                "GET",
                "/allocate",
                query={"executionArn": "arn:exec:1"},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["status"], "failed")
        # Internal cause must never reach the client.
        self.assertNotIn("mongodb", response["body"])
        self.assertNotIn("stack detail", response["body"])

    @patch("backend.api.handler.stepfunctions")
    def test_get_allocation_status_running(self, sfn):
        sfn.describe_execution.return_value = {"status": "RUNNING"}
        response = handler.lambda_handler(
            api_event(
                "GET",
                "/allocate",
                query={"executionArn": "arn:exec:1"},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 202)
        self.assertEqual(json.loads(response["body"])["status"], "pending")

    @patch("backend.api.handler.stepfunctions")
    def test_get_allocation_status_error(self, sfn):
        sfn.describe_execution.side_effect = Exception("throttled")
        response = handler.lambda_handler(
            api_event(
                "GET",
                "/allocate",
                query={"executionArn": "arn:exec:1"},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 500)
        self.assertNotIn("throttled", response["body"])


class TestErrorHandling(unittest.TestCase):

    @patch("backend.api.handler.repository")
    def test_db_error_returns_503(self, repo):
        repo.get_guests.side_effect = RepositoryError("db down")
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1/guests"), None
        )
        self.assertEqual(response["statusCode"], 503)
        self.assertNotIn("db down", response["body"])

    @patch("backend.api.handler.repository")
    def test_db_error_on_write_returns_503(self, repo):
        repo.get_guest.side_effect = RepositoryError("db down")
        response = handler.lambda_handler(
            api_event("POST", "/weddings/W1/guests", guest_payload()), None
        )
        self.assertEqual(response["statusCode"], 503)

    def test_unknown_route(self):
        response = handler.lambda_handler(
            api_event("DELETE", "/weddings/W1/guests"), None
        )
        self.assertEqual(response["statusCode"], 405)

    def test_cors_preflight(self):
        response = handler.lambda_handler(
            api_event("OPTIONS", "/weddings/W1/guests"), None
        )
        self.assertEqual(response["statusCode"], 200)


class TestAllocatorPersistence(unittest.TestCase):
    """Verify the allocator handler persists results and survives
    persistence failures."""

    def _payload(self):
        return {
            "weddingId": "W1",
            "guests": [
                {
                    "id": "G001",
                    "name": "Aarav",
                    "familyId": "F001",
                    "isElderly": False,
                    "wheelchairRequired": False,
                    "avoidDraft": False,
                    "mustSeparateFrom": [],
                }
            ],
            "tables": [
                {"id": "T01", "capacity": 4, "zone": "quiet",
                 "wheelchairSpaces": 1}
            ],
        }

    @patch("backend.allocator.handler.persist_allocation")
    def test_success_result_is_persisted(self, persist):
        persist.return_value = "W1"
        from backend.allocator.handler import lambda_handler
        import json as _json

        response = lambda_handler(self._payload(), None)
        self.assertEqual(response["statusCode"], 200)
        persist.assert_called_once()
        args, kwargs = persist.call_args
        self.assertEqual(kwargs["wedding_id"], "W1")
        body = _json.loads(response["body"])
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["weddingId"], "W1")

    @patch("backend.allocator.handler.persist_allocation")
    def test_infeasible_result_is_persisted(self, persist):
        persist.return_value = "W1"
        from backend.allocator.handler import lambda_handler
        import json as _json

        payload = self._payload()
        # Two guests, one seat -> infeasible
        payload["guests"].append({
            "id": "G002", "name": "Riya", "familyId": "F002",
            "isElderly": False, "wheelchairRequired": False,
            "avoidDraft": False, "mustSeparateFrom": [],
        })
        payload["tables"] = [
            {"id": "T01", "capacity": 1, "zone": "normal",
             "wheelchairSpaces": 0}
        ]

        response = lambda_handler(payload, None)
        body = _json.loads(response["body"])
        self.assertEqual(body["status"], "infeasible")
        persist.assert_called_once()
        saved_result = persist.call_args[0][1]
        self.assertEqual(saved_result.status, "infeasible")
        self.assertTrue(saved_result.unassignedGuests)

    @patch("backend.allocator.handler.persist_allocation")
    def test_invalid_input_result_is_persisted_as_plan_only(self, persist):
        persist.return_value = "W1"
        from backend.allocator.handler import lambda_handler
        import json as _json

        payload = self._payload()
        payload["guests"].append(dict(payload["guests"][0]))  # duplicate id

        response = lambda_handler(payload, None)
        body = _json.loads(response["body"])
        self.assertEqual(body["status"], "invalid_input")
        self.assertTrue(body["constraintViolations"])
        persist.assert_called_once()
        saved_result = persist.call_args[0][1]
        self.assertEqual(saved_result.status, "invalid_input")

    @patch("backend.allocator.handler.persist_allocation")
    def test_persistence_failure_does_not_break_response(self, persist):
        persist.side_effect = Exception("mongo down")
        from backend.allocator.handler import lambda_handler
        import json as _json

        response = lambda_handler(self._payload(), None)
        self.assertEqual(response["statusCode"], 200)
        body = _json.loads(response["body"])
        self.assertEqual(body["status"], "success")
        self.assertNotIn("weddingId", body)


if __name__ == "__main__":
    unittest.main()

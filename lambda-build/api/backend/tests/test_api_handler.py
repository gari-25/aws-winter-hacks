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


def make_guest(gid, **overrides):
    guest = {
        "weddingId": "W1",
        "id": gid,
        "name": f"Guest {gid}",
        "familyId": "F1",
        "isElderly": False,
        "wheelchairRequired": False,
        "avoidDraft": False,
        "mustSeparateFrom": [],
    }
    guest.update(overrides)
    return guest


def make_table(tid, capacity=4, zone="normal", ws=0):
    return {
        "weddingId": "W1",
        "id": tid,
        "capacity": capacity,
        "zone": zone,
        "wheelchairSpaces": ws,
    }


class TestReassignGuest(unittest.TestCase):
    """POST /weddings/{id}/seating-plans/reassign"""

    GUESTS = [
        make_guest("G001"),
        make_guest("G002", wheelchairRequired=True),
        make_guest("G003", avoidDraft=True),
        make_guest("G004"),
    ]
    TABLES = [
        make_table("T01", capacity=3, zone="quiet", ws=1),
        make_table("T02", capacity=2, zone="drafty", ws=0),
        make_table("T03", capacity=4, zone="normal", ws=0),
    ]
    PLAN = {
        "weddingId": "W1",
        "status": "success",
        "assignments": [
            {"tableId": "T01", "guestIds": ["G001", "G002"]},
            {"tableId": "T03", "guestIds": ["G003"]},
        ],
        "unassignedGuests": ["G004"],
        "constraintViolations": [],
    }

    _DEFAULT = object()

    def _mock_repo(self, repo, guests=None, tables=None, plan=_DEFAULT):
        repo.get_guests.return_value = (
            self.GUESTS if guests is None else guests
        )
        repo.get_tables.return_value = (
            self.TABLES if tables is None else tables
        )
        repo.get_latest_valid_seating_plan.return_value = (
            self.PLAN if plan is self._DEFAULT else plan
        )
        repo.save_seating_plan.return_value = "plan-123"

    def _reassign(self, guest_id, table_id):
        return handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/seating-plans/reassign",
                {"guestId": guest_id, "toTableId": table_id},
            ),
            None,
        )

    @patch("backend.api.handler.repository")
    def test_valid_move_between_tables(self, repo):
        self._mock_repo(repo)
        response = self._reassign("G003", "T01")

        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["planId"], "plan-123")

        result = data["result"]
        t01 = next(a for a in result["assignments"]
                   if a["tableId"] == "T01")
        self.assertIn("G003", t01["guestIds"])
        # Guest removed from previous table; empty table dropped.
        self.assertFalse(
            any("G003" in a["guestIds"] and a["tableId"] != "T01"
                for a in result["assignments"])
        )
        self.assertNotIn(
            "T03", [a["tableId"] for a in result["assignments"]]
        )

        repo.save_seating_plan.assert_called_once()
        saved = repo.save_seating_plan.call_args[0][1]
        self.assertEqual(saved["status"], "success")
        self.assertEqual(saved["constraintViolations"], [])

    @patch("backend.api.handler.repository")
    def test_assign_unassigned_guest(self, repo):
        self._mock_repo(repo)
        response = self._reassign("G004", "T03")

        self.assertEqual(response["statusCode"], 200)
        result = json.loads(response["body"])["result"]
        t03 = next(a for a in result["assignments"]
                   if a["tableId"] == "T03")
        self.assertIn("G004", t03["guestIds"])
        self.assertNotIn("G004", result["unassignedGuests"])

    @patch("backend.api.handler.repository")
    def test_move_to_same_table_rejected(self, repo):
        self._mock_repo(repo)
        response = self._reassign("G001", "T01")
        self.assertEqual(response["statusCode"], 400)
        self.assertEqual(
            json.loads(response["body"])["status"], "invalid_move"
        )
        repo.save_seating_plan.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_capacity_violation(self, repo):
        plan = dict(self.PLAN)
        plan["assignments"] = [
            {"tableId": "T02", "guestIds": ["G004"]},
        ]
        tables = [make_table("T02", capacity=1, zone="normal", ws=0)]
        self._mock_repo(repo, tables=tables, plan=plan)

        response = self._reassign("G003", "T02")
        self.assertEqual(response["statusCode"], 400)
        self.assertIn("capacity", json.loads(response["body"])["message"])
        repo.save_seating_plan.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_wheelchair_violation(self, repo):
        # G002 needs a wheelchair; T02 has zero wheelchair spaces.
        self._mock_repo(repo)
        response = self._reassign("G002", "T02")
        self.assertEqual(response["statusCode"], 400)
        self.assertIn(
            "wheelchair", json.loads(response["body"])["message"]
        )

    @patch("backend.api.handler.repository")
    def test_avoid_draft_violation(self, repo):
        # G003 avoids drafts; T02 is a drafty table.
        self._mock_repo(repo)
        response = self._reassign("G003", "T02")
        self.assertEqual(response["statusCode"], 400)
        self.assertIn("draft", json.loads(response["body"])["message"])

    @patch("backend.api.handler.repository")
    def test_separation_violation(self, repo):
        guests = [
            make_guest("G001", mustSeparateFrom=["G003"]),
            make_guest("G003"),
        ]
        tables = [make_table("T01", capacity=4)]
        plan = {
            "status": "success",
            "assignments": [{"tableId": "T01", "guestIds": ["G001"]}],
            "unassignedGuests": ["G003"],
            "constraintViolations": [],
        }
        self._mock_repo(repo, guests=guests, tables=tables, plan=plan)

        response = self._reassign("G003", "T01")
        self.assertEqual(response["statusCode"], 400)
        self.assertIn("cannot share", json.loads(response["body"])["message"])
        repo.save_seating_plan.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_guest_not_found(self, repo):
        self._mock_repo(repo)
        response = self._reassign("G999", "T01")
        self.assertEqual(response["statusCode"], 404)

    @patch("backend.api.handler.repository")
    def test_table_not_found(self, repo):
        self._mock_repo(repo)
        response = self._reassign("G003", "T99")
        self.assertEqual(response["statusCode"], 404)

    @patch("backend.api.handler.repository")
    def test_no_plan_exists(self, repo):
        self._mock_repo(repo, plan=None)
        response = self._reassign("G003", "T01")
        self.assertEqual(response["statusCode"], 409)
        repo.save_seating_plan.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_no_valid_plan_rejects_reassign(self, repo):
        # Only an infeasible plan exists -> latest-valid returns None.
        self._mock_repo(repo, plan=None)
        response = self._reassign("G003", "T01")
        data = json.loads(response["body"])
        self.assertEqual(response["statusCode"], 409)
        self.assertEqual(data["status"], "no_plan")
        repo.get_latest_valid_seating_plan.assert_called_once_with("W1")
        repo.get_latest_seating_plan.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_existing_violations_are_preserved(self, repo):
        plan = dict(self.PLAN)
        plan["constraintViolations"] = ["Prior issue noted"]
        self._mock_repo(repo, plan=plan)

        response = self._reassign("G003", "T01")
        self.assertEqual(response["statusCode"], 200)

        saved = repo.save_seating_plan.call_args[0][1]
        self.assertEqual(saved["constraintViolations"],
                         ["Prior issue noted"])

    @patch("backend.api.handler.repository")
    def test_missing_fields(self, repo):
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/seating-plans/reassign",
                {"guestId": "G003"},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)
        repo.get_guests.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_db_failure_returns_503(self, repo):
        repo.get_guests.side_effect = RepositoryError("db down")
        response = self._reassign("G003", "T01")
        self.assertEqual(response["statusCode"], 503)
        self.assertNotIn("db down", response["body"])

    @patch("backend.api.handler.repository")
    def test_persistence_failure_returns_503_and_keeps_plan(self, repo):
        self._mock_repo(repo)
        repo.save_seating_plan.side_effect = RepositoryError("write failed")
        response = self._reassign("G003", "T01")
        self.assertEqual(response["statusCode"], 503)
        # The previous plan document is untouched (append-only store).


class TestReplaceTables(unittest.TestCase):
    """POST /weddings/{id}/tables/replace"""

    TABLES = [
        {"id": "T01", "capacity": 8, "zone": "quiet",
         "wheelchairSpaces": 2},
        {"id": "T02", "capacity": 6, "zone": "normal",
         "wheelchairSpaces": 0},
    ]

    @patch("backend.api.handler.repository")
    def test_replace_tables_success(self, repo):
        repo.replace_tables.return_value = 2
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/tables/replace",
                {"tables": self.TABLES},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["count"], 2)
        repo.create_wedding.assert_called_once_with("W1")
        saved = repo.replace_tables.call_args[0][1]
        self.assertEqual(len(saved), 2)
        self.assertEqual(saved[0]["id"], "T01")

    @patch("backend.api.handler.repository")
    def test_replace_tables_empty_list(self, repo):
        repo.replace_tables.return_value = 0
        response = handler.lambda_handler(
            api_event(
                "POST", "/weddings/W1/tables/replace", {"tables": []}
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 200)
        repo.replace_tables.assert_called_once_with("W1", [])

    @patch("backend.api.handler.repository")
    def test_replace_tables_not_a_list(self, repo):
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/tables/replace",
                {"tables": "nope"},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)
        repo.replace_tables.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_replace_tables_duplicate_ids(self, repo):
        tables = [self.TABLES[0], dict(self.TABLES[0])]
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/tables/replace",
                {"tables": tables},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)
        repo.replace_tables.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_replace_tables_invalid_zone(self, repo):
        tables = [dict(self.TABLES[0], zone="ballroom")]
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/tables/replace",
                {"tables": tables},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)

    @patch("backend.api.handler.repository")
    def test_replace_tables_invalid_capacity(self, repo):
        tables = [dict(self.TABLES[0], capacity=0)]
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/tables/replace",
                {"tables": tables},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)

    @patch("backend.api.handler.repository")
    def test_replace_tables_wheelchair_exceeds_capacity(self, repo):
        tables = [dict(self.TABLES[0], capacity=1, wheelchairSpaces=2)]
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/tables/replace",
                {"tables": tables},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)

    @patch("backend.api.handler.repository")
    def test_replace_tables_db_error(self, repo):
        repo.replace_tables.side_effect = RepositoryError("db down")
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1/tables/replace",
                {"tables": self.TABLES},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 503)


class TestWeddingRoutes(unittest.TestCase):

    @patch("backend.api.handler.repository")
    def test_get_wedding(self, repo):
        repo.get_wedding.return_value = {
            "weddingId": "W1",
            "details": {"name": "Sharma Wedding"},
        }
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1"), None
        )
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertEqual(data["wedding"]["details"]["name"],
                         "Sharma Wedding")
        repo.get_wedding.assert_called_once_with("W1")

    @patch("backend.api.handler.repository")
    def test_get_wedding_not_found(self, repo):
        repo.get_wedding.return_value = None
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1"), None
        )
        self.assertEqual(response["statusCode"], 404)

    @patch("backend.api.handler.repository")
    def test_update_wedding_details(self, repo):
        response = handler.lambda_handler(
            api_event(
                "POST", "/weddings/W1", {"name": "Sharma Wedding"}
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 200)
        repo.create_wedding.assert_called_once_with(
            "W1", details={"name": "Sharma Wedding"}
        )

    @patch("backend.api.handler.repository")
    def test_update_wedding_nested_details(self, repo):
        response = handler.lambda_handler(
            api_event(
                "POST",
                "/weddings/W1",
                {"details": {"venue": "Grand Hall"}},
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 200)
        repo.create_wedding.assert_called_once_with(
            "W1", details={"venue": "Grand Hall"}
        )

    @patch("backend.api.handler.repository")
    def test_update_wedding_invalid_details(self, repo):
        response = handler.lambda_handler(
            api_event(
                "POST", "/weddings/W1", {"details": "not-an-object"}
            ),
            None,
        )
        self.assertEqual(response["statusCode"], 400)
        repo.create_wedding.assert_not_called()

    @patch("backend.api.handler.repository")
    def test_get_wedding_db_error(self, repo):
        repo.get_wedding.side_effect = RepositoryError("db down")
        response = handler.lambda_handler(
            api_event("GET", "/weddings/W1"), None
        )
        self.assertEqual(response["statusCode"], 503)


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

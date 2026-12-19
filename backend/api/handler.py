
import base64
import json
import logging
import os
import uuid

try:
    import boto3
    stepfunctions = boto3.client("stepfunctions")
except ImportError:  # pragma: no cover - allows local unit tests
    stepfunctions = None

from backend.database import repository
from backend.database.repository import RepositoryError
from backend.validators.constraints import VALID_ZONES

logger = logging.getLogger(__name__)

STATE_MACHINE_ARN = os.environ.get("STATE_MACHINE_ARN", "")

GUEST_STRING_FIELDS = ["id", "name", "familyId"]
GUEST_BOOL_FIELDS = [
    "isElderly",
    "wheelchairRequired",
    "avoidDraft",
]


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
        },
        "body": json.dumps(body)
    }


def parse_body(event):
    raw_body = event.get("body") or "{}"

    if event.get("isBase64Encoded"):
        raw_body = base64.b64decode(raw_body).decode("utf-8")

    return json.loads(raw_body) if isinstance(raw_body, str) else raw_body


def request_method(event):
    return event.get("requestContext", {}).get(
        "http", {}
    ).get("method", event.get("httpMethod", ""))


def request_path(event):
    return (
        event.get("rawPath")
        or event.get("requestContext", {}).get("http", {}).get("path")
        or event.get("path")
        or ""
    )


def wedding_route(path):
    """Return (weddingId, resource) for /weddings/{id}/... paths."""
    segments = [s for s in path.split("/") if s]

    if "weddings" not in segments:
        return None

    index = segments.index("weddings")
    if len(segments) < index + 2:
        return None

    wedding_id = segments[index + 1]
    resource = "/".join(segments[index + 2:])
    return wedding_id, resource


def is_allocate_path(path):
    segments = [s for s in path.split("/") if s]
    return bool(segments) and segments[-1] == "allocate"


def lambda_handler(event, context):
    method = request_method(event)
    path = request_path(event)

    if method == "OPTIONS":
        return response(200, {"message": "CORS preflight successful"})

    route = wedding_route(path)

    if route is not None:
        wedding_id, resource = route
        if method == "GET":
            return get_wedding_resource(wedding_id, resource)
        if method == "POST":
            return post_wedding_resource(wedding_id, resource, event)
        return response(405, {"message": "Method not allowed"})

    if is_allocate_path(path) or not path:
        if method == "POST":
            return start_allocation(event)
        if method == "GET":
            return get_allocation_status(event)

    return response(405, {"message": "Method not allowed"})


# ---------------------------------------------------------------------------
# Wedding resources (guests, tables, seating plans)
# ---------------------------------------------------------------------------

def get_wedding_resource(wedding_id, resource):
    try:
        if resource == "":
            wedding = repository.get_wedding(wedding_id)
            if wedding is None:
                return response(404, {
                    "status": "not_found",
                    "message": "Wedding not found"
                })
            return response(200, {
                "weddingId": wedding_id,
                "wedding": wedding,
            })

        if resource == "guests":
            return response(200, {
                "weddingId": wedding_id,
                "guests": repository.get_guests(wedding_id),
            })

        if resource == "tables":
            return response(200, {
                "weddingId": wedding_id,
                "tables": repository.get_tables(wedding_id),
            })

        if resource == "seating-plans/latest":
            plan = repository.get_latest_seating_plan(wedding_id)
            if plan is None:
                return response(404, {
                    "status": "none",
                    "message": "No seating plan found for this wedding"
                })
            return response(200, {"status": "completed", "result": plan})

        if resource == "seating-plans/latest-valid":
            plan = repository.get_latest_valid_seating_plan(wedding_id)
            if plan is None:
                return response(404, {
                    "status": "none",
                    "message": "No valid seating plan found for this wedding"
                })
            return response(200, {"status": "completed", "result": plan})

        return response(404, {"message": "Unknown resource"})

    except RepositoryError:
        return response(503, {
            "message": "Database is temporarily unavailable"
        })
    except Exception as exc:
        logger.error(
            "Wedding resource request failed: %s: %s",
            type(exc).__name__,
            exc,
        )
        return response(500, {"message": "Internal server error"})


def post_wedding_resource(wedding_id, resource, event):
    try:
        body = parse_body(event)

        if not isinstance(body, dict):
            return response(400, {
                "message": "Request body must be a JSON object"
            })

        if resource == "":
            details = body.get("details", body)
            if not isinstance(details, dict):
                return response(400, {
                    "message": "Wedding details must be a JSON object"
                })
            repository.create_wedding(wedding_id, details=details)
            return response(200, {
                "status": "success",
                "weddingId": wedding_id,
            })

        if resource == "guests":
            return upsert_guest(wedding_id, body)

        if resource == "tables/replace":
            return replace_tables(wedding_id, body)

        if resource == "guests/delete":
            return delete_guest(wedding_id, body)

        if resource == "seating-plans/reassign":
            return reassign_guest(wedding_id, body)

        return response(404, {"message": "Unknown resource"})

    except json.JSONDecodeError:
        return response(400, {"message": "Invalid JSON request body"})
    except RepositoryError:
        return response(503, {
            "message": "Database is temporarily unavailable"
        })
    except Exception as exc:
        logger.error(
            "Wedding resource update failed: %s: %s",
            type(exc).__name__,
            exc,
        )
        return response(500, {"message": "Internal server error"})


def normalize_guest(data):
    """Validate and normalize a guest payload.

    Returns (guest_dict, error_message).
    """
    if not isinstance(data, dict):
        return None, "Guest must be a JSON object"

    guest = {}

    for field in GUEST_STRING_FIELDS:
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            return None, f"Guest field '{field}' must be a non-empty string"
        guest[field] = value.strip()

    for field in GUEST_BOOL_FIELDS:
        value = data.get(field)
        if not isinstance(value, bool):
            return None, f"Guest field '{field}' must be a boolean"
        guest[field] = value

    separate = data.get("mustSeparateFrom", [])
    if not isinstance(separate, list) or not all(
        isinstance(item, str) for item in separate
    ):
        return None, "Guest field 'mustSeparateFrom' must be a list of strings"

    guest["mustSeparateFrom"] = [
        item for item in separate if item != guest["id"]
    ]

    return guest, None


def upsert_guest(wedding_id, body):
    guest, error = normalize_guest(body)

    if error:
        return response(400, {"message": error})

    # Ensure the wedding record exists before attaching guests.
    repository.create_wedding(wedding_id)

    existing = repository.get_guest(wedding_id, guest["id"])

    if existing is None:
        repository.add_guests(wedding_id, [guest])
    else:
        fields = {
            key: value for key, value in guest.items() if key != "id"
        }
        repository.update_guest(wedding_id, guest["id"], fields)

    return response(200, {
        "status": "success",
        "weddingId": wedding_id,
        "guest": guest,
    })


def delete_guest(wedding_id, body):
    guest_id = body.get("guestId")

    if not isinstance(guest_id, str) or not guest_id.strip():
        return response(400, {
            "message": "guestId must be a non-empty string"
        })

    guest_id = guest_id.strip()

    if repository.get_guest(wedding_id, guest_id) is None:
        return response(404, {
            "status": "not_found",
            "message": f"Guest {guest_id} not found"
        })

    repository.delete_guest(wedding_id, guest_id)

    # Remove the deleted guest from other guests' separation lists so
    # stored data stays consistent with the allocation contract.
    for other in repository.get_guests(wedding_id):
        separate = other.get("mustSeparateFrom") or []
        if guest_id in separate:
            repository.update_guest(
                wedding_id,
                other["id"],
                {"mustSeparateFrom": [
                    item for item in separate if item != guest_id
                ]},
            )

    return response(200, {
        "status": "success",
        "weddingId": wedding_id,
        "deleted": guest_id,
    })


def reassign_guest(wedding_id, body):
    """Manually move one guest to a different table.

    Validates the destination table against every hard constraint,
    then stores the updated arrangement as a new seating-plan version.
    Previous plans are never modified.
    """
    guest_id = body.get("guestId")
    to_table_id = body.get("toTableId")

    if not isinstance(guest_id, str) or not guest_id.strip():
        return response(400, {
            "message": "guestId must be a non-empty string"
        })
    if not isinstance(to_table_id, str) or not to_table_id.strip():
        return response(400, {
            "message": "toTableId must be a non-empty string"
        })

    guest_id = guest_id.strip()
    to_table_id = to_table_id.strip()

    guests = repository.get_guests(wedding_id)
    tables = repository.get_tables(wedding_id)
    # Manual moves always start from the latest VALID plan so an
    # infeasible result can never be converted into a "success".
    plan = repository.get_latest_valid_seating_plan(wedding_id)

    guest = next((g for g in guests if g.get("id") == guest_id), None)
    if guest is None:
        return response(404, {
            "status": "not_found",
            "message": f"Guest {guest_id} not found for this wedding"
        })

    table = next((t for t in tables if t.get("id") == to_table_id), None)
    if table is None:
        return response(404, {
            "status": "not_found",
            "message": f"Table {to_table_id} not found for this wedding"
        })

    if plan is None:
        return response(409, {
            "status": "no_plan",
            "message": (
                "No valid seating plan exists for this wedding. "
                "Generate a successful allocation before reassigning."
            )
        })

    # Remember whether the guest already sits at the destination before
    # removing them everywhere below.
    already_at_destination = any(
        a.get("tableId") == to_table_id and guest_id in a.get("guestIds", [])
        for a in plan.get("assignments", [])
    )

    # --- Build the updated assignment lists -------------------------
    assignments = [
        {"tableId": a.get("tableId"), "guestIds": list(a.get("guestIds", []))}
        for a in plan.get("assignments", [])
    ]

    # Remove the guest from every table (also guards against duplicates).
    for assignment in assignments:
        assignment["guestIds"] = [
            gid for gid in assignment["guestIds"] if gid != guest_id
        ]
    assignments = [a for a in assignments if a["guestIds"]]

    unassigned = [
        gid for gid in plan.get("unassignedGuests", [])
        if gid != guest_id
    ]

    if already_at_destination:
        return response(400, {
            "status": "invalid_move",
            "message": f"Guest {guest_id} is already seated at {to_table_id}"
        })

    destination = next(
        (a for a in assignments if a["tableId"] == to_table_id), None
    )
    seated_at_destination = (
        destination["guestIds"] if destination is not None else []
    )

    # --- Hard constraint checks --------------------------------------
    guest_by_id = {g.get("id"): g for g in guests}
    seated_guests = [
        guest_by_id[gid] for gid in seated_at_destination
        if gid in guest_by_id
    ]

    if len(seated_at_destination) >= table.get("capacity", 0):
        return response(400, {
            "status": "invalid_move",
            "message": f"Table {to_table_id} has no remaining capacity"
        })

    if guest.get("wheelchairRequired"):
        wheelchair_count = sum(
            1 for g in seated_guests if g.get("wheelchairRequired")
        )
        if wheelchair_count >= table.get("wheelchairSpaces", 0):
            return response(400, {
                "status": "invalid_move",
                "message": (
                    f"Table {to_table_id} has no wheelchair spaces left"
                )
            })

    if guest.get("avoidDraft") and table.get("zone") == "drafty":
        return response(400, {
            "status": "invalid_move",
            "message": (
                f"Guest {guest_id} must avoid drafty tables"
            )
        })

    guest_separations = set(guest.get("mustSeparateFrom") or [])
    conflicts = []
    for other in seated_guests:
        other_separations = set(other.get("mustSeparateFrom") or [])
        if (
            other.get("id") in guest_separations
            or guest_id in other_separations
        ):
            conflicts.append(other.get("id"))

    if conflicts:
        return response(400, {
            "status": "invalid_move",
            "message": (
                f"Guest {guest_id} cannot share table {to_table_id} "
                f"with {', '.join(conflicts)}"
            )
        })

    # --- Apply the move ------------------------------------------------
    new_assignment = {
        "tableId": to_table_id,
        "guestIds": seated_at_destination + [guest_id],
    }
    if destination is None:
        assignments.append(new_assignment)
    else:
        destination["guestIds"] = new_assignment["guestIds"]

    new_plan = {
        "status": "success",
        "assignments": assignments,
        "unassignedGuests": unassigned,
        # Carry forward any violations already present on the source
        # plan instead of silently clearing them.
        "constraintViolations": plan.get("constraintViolations") or [],
    }

    plan_id = repository.save_seating_plan(
        wedding_id,
        new_plan,
        preferences=plan.get("preferences"),
    )

    return response(200, {
        "status": "success",
        "weddingId": wedding_id,
        "planId": plan_id,
        "result": new_plan,
    })


def normalize_table(data):
    """Validate one table payload. Returns (table_dict, error)."""
    if not isinstance(data, dict):
        return None, "Each table must be a JSON object"

    table_id = data.get("id")
    if not isinstance(table_id, str) or not table_id.strip():
        return None, "Table 'id' must be a non-empty string"

    capacity = data.get("capacity")
    if type(capacity) is not int or capacity <= 0:
        return None, f"Table {table_id} has invalid capacity"

    zone = data.get("zone")
    if zone not in VALID_ZONES:
        return None, f"Table {table_id} has invalid zone '{zone}'"

    ws = data.get("wheelchairSpaces")
    if type(ws) is not int or ws < 0:
        return None, f"Table {table_id} has invalid wheelchairSpaces"
    if ws > capacity:
        return None, (
            f"Table {table_id} wheelchair spaces exceed capacity"
        )

    return {
        "id": table_id.strip(),
        "capacity": capacity,
        "zone": zone,
        "wheelchairSpaces": ws,
    }, None


def replace_tables(wedding_id, body):
    """Replace all tables for a wedding (used by table configuration)."""
    tables = body.get("tables")

    if not isinstance(tables, list):
        return response(400, {"message": "'tables' must be a list"})

    normalized = []
    seen_ids = set()

    for item in tables:
        table, error = normalize_table(item)
        if error:
            return response(400, {"message": error})
        if table["id"] in seen_ids:
            return response(400, {
                "message": f"Duplicate table ID: {table['id']}"
            })
        seen_ids.add(table["id"])
        normalized.append(table)

    repository.create_wedding(wedding_id)
    count = repository.replace_tables(wedding_id, normalized)

    return response(200, {
        "status": "success",
        "weddingId": wedding_id,
        "count": count,
    })


# ---------------------------------------------------------------------------
# Allocation workflow (existing behaviour, unchanged contract)
# ---------------------------------------------------------------------------

def start_allocation(event):
    try:
        if not STATE_MACHINE_ARN:
            return response(500, {
                "message": "Allocation workflow is not configured"
            })

        if stepfunctions is None:
            return response(500, {
                "message": "Allocation workflow is not available"
            })

        body = parse_body(event)

        if not isinstance(body, dict):
            return response(400, {"message": "Request body must be a JSON object"})

        if not isinstance(body.get("guests"), list):
            return response(400, {"message": "Guests must be a list"})

        if not isinstance(body.get("tables"), list):
            return response(400, {"message": "Tables must be a list"})

        result = stepfunctions.start_execution(
            stateMachineArn=STATE_MACHINE_ARN,
            name=f"seating-{uuid.uuid4().hex}",
            input=json.dumps(body)
        )

        return response(202, {
            "status": "pending",
            "executionArn": result["executionArn"],
            "message": "Seating allocation started"
        })

    except json.JSONDecodeError:
        return response(400, {"message": "Invalid JSON request body"})

    except Exception as exc:
        logger.error(
            "Could not start seating allocation: %s: %s",
            type(exc).__name__,
            exc,
        )
        return response(500, {"message": "Could not start seating allocation"})


def get_allocation_status(event):
    try:
        query = event.get("queryStringParameters") or {}
        execution_arn = query.get("executionArn")

        if not execution_arn:
            return response(400, {
                "message": "executionArn query parameter is required"
            })

        result = stepfunctions.describe_execution(
            executionArn=execution_arn
        )

        status = result["status"]

        if status == "RUNNING":
            return response(202, {"status": "pending"})

        if status != "SUCCEEDED":
            # Do not forward the Step Functions cause to clients: it can
            # contain internal error details.
            logger.warning(
                "Allocation execution %s ended with status %s",
                execution_arn,
                status,
            )
            return response(200, {
                "status": status.lower(),
                "message": "The seating allocation could not be completed. Please try again."
            })

        output = json.loads(result["output"])

        # The existing allocator returns an API-style response.
        # Unwrap its body so React receives the allocation JSON directly.
        if isinstance(output, dict) and "body" in output:
            allocation = output["body"]
            if isinstance(allocation, str):
                allocation = json.loads(allocation)
        else:
            allocation = output

        return response(200, {
            "status": "completed",
            "result": allocation
        })

    except Exception as exc:
        logger.error(
            "Failed to retrieve allocation status: %s: %s",
            type(exc).__name__,
            exc,
        )
        return response(500, {"message": "Could not retrieve allocation result"})

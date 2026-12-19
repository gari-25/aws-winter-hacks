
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
    if len(segments) <= index + 2:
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

        if resource == "guests":
            return upsert_guest(wedding_id, body)

        if resource == "guests/delete":
            return delete_guest(wedding_id, body)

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

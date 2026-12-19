
import json
import logging

from backend.models.schemas import (
    Guest,
    Table,
    Preferences,
    AllocationRequest
)
from backend.allocator.algorithm import allocate_seating
from backend.database.repository import persist_allocation

logger = logging.getLogger(__name__)


def lambda_handler(event, context):
    try:
        # Read the incoming request body
        body = event.get("body", event)

        # Convert JSON string into dictionary if required
        if isinstance(body, str):
            body = json.loads(body)

        # Create Guest objects
        guests = [
            Guest(**guest)
            for guest in body["guests"]
        ]

        # Create Table objects
        tables = [
            Table(**table)
            for table in body["tables"]
        ]

        # Create Preferences object
        preferences = Preferences(
            **body.get("preferences", {})
        )

        # Create allocation request
        request = AllocationRequest(
            guests=guests,
            tables=tables,
            preferences=preferences
        )

        # Run seating allocation
        result = allocate_seating(request)

        # Persist the allocation snapshot (wedding, guests, tables,
        # seating plan). Persistence failures must never break the
        # allocation response.
        wedding_id = None
        try:
            wedding_id = persist_allocation(
                request,
                result,
                wedding_id=body.get("weddingId"),
                wedding_details=body.get("wedding"),
            )
        except Exception as exc:
            # Persistence must never break the allocation response.
            # Log only the exception type/message; never the
            # connection string or credentials.
            logger.error(
                "Failed to persist allocation result: %s: %s",
                type(exc).__name__,
                exc,
            )

        payload = result.to_dict()
        if wedding_id:
            payload["weddingId"] = wedding_id

        # Return JSON response
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps(payload)
        }

    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "status": "invalid_input",
                "assignments": [],
                "unassignedGuests": [],
                "constraintViolations": [
                    str(error)
                ]
            })
        }

    except Exception:
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "status": "error",
                "message": "An internal server error occurred"
            })
        }

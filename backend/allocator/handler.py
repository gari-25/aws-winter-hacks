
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
logger.setLevel(logging.INFO)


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

        # Persist allocation snapshot in MongoDB
        wedding_id = persist_allocation(
            request,
            result,
            wedding_id=body.get("weddingId"),
            wedding_details=body.get("wedding"),
        )

        # Prepare allocation response
        payload = result.to_dict()

        if wedding_id:
            payload["weddingId"] = wedding_id

        # Return successful response
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps(payload)
        }

    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        logger.warning(
            "Invalid allocation request: %s",
            type(error).__name__
        )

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

    except Exception as error:
        # Log the error without exposing sensitive information
        logger.error(
            "Allocation or persistence failed: %s",
            type(error).__name__
        )

        # Re-raise so AWS Lambda and Step Functions detect failure
        raise

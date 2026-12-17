
import json

from backend.models.schemas import (
    Guest,
    Table,
    Preferences,
    AllocationRequest
)
from backend.allocator.algorithm import allocate_seating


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

        # Return JSON response
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps(result.to_dict())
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

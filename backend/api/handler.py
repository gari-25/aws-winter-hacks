
import json
import os
import uuid
import boto3

stepfunctions = boto3.client("stepfunctions")

STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]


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


def lambda_handler(event, context):
    method = event.get("requestContext", {}).get(
        "http", {}
    ).get("method", event.get("httpMethod", ""))

    if method == "OPTIONS":
        return response(200, {"message": "CORS preflight successful"})

    if method == "POST":
        return start_allocation(event)

    if method == "GET":
        return get_allocation_status(event)

    return response(405, {"message": "Method not allowed"})


def start_allocation(event):
    try:
        raw_body = event.get("body") or "{}"

        if event.get("isBase64Encoded"):
            import base64
            raw_body = base64.b64decode(raw_body).decode("utf-8")

        body = json.loads(raw_body) if isinstance(raw_body, str) else raw_body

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

    except Exception:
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
            return response(200, {
                "status": status.lower(),
                "message": result.get("cause", "Allocation workflow did not succeed")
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

    except Exception:
        return response(500, {"message": "Could not retrieve allocation result"})


# Backend Integration Guide

## 1. Overview

The backend is responsible for allocating wedding guests to tables while
respecting seating constraints and preferences.

The main components are:

- models/schemas.py: Defines Guest, Table, Preferences and allocation results.
- validators/constraints.py: Validates input and seating assignments.
- allocator/algorithm.py: Implements the seating allocation algorithm.
- allocator/handler.py: Provides the AWS Lambda entry point.

## 2. Lambda Entry Point

Function:

backend.allocator.handler.lambda_handler

The handler accepts an event containing the allocation request.

It supports:
- Direct Python dictionary input for local testing.
- API Gateway-style events containing a JSON string in the body.

## 3. Request Format

The request contains:

- guests: List of guest objects.
- tables: List of table objects.
- preferences: Seating preferences.

Refer to tests/sample-data/allocation-request.json.

## 4. Response Format

A successful allocation returns:

- status: success
- assignments: Guest IDs grouped by table.
- unassignedGuests: Empty list when everyone is assigned.
- constraintViolations: Empty list when no hard constraint is violated.

An infeasible allocation returns:

- status: infeasible
- assignments: Valid assignments found.
- unassignedGuests: Guests who could not be seated.
- constraintViolations: Explanation of the allocation failure.

Invalid input returns status: invalid_input.

## 5. Hard Constraints

The allocator checks:

1. Table capacity.
2. Wheelchair-accessible spaces.
3. Guest separation requirements.
4. Avoid-draft restrictions.
5. Each guest is assigned at most once.

## 6. Soft Preferences

The allocator considers:

1. Keeping family members together.
2. Giving elderly guests preference for quiet tables.

Soft preferences are optimised through a scoring-based greedy algorithm.

## 7. Running Backend Tests

From the project root:

python -m unittest discover -s backend/tests -v

## 8. Integration Notes

- Keep request and response field names consistent with docs/api-contract.md.
- The Lambda handler invokes allocate_seating().
- The frontend should send the agreed request JSON.
- The API integration should preserve the allocation result structure.
- An infeasible result means the current allocator could not find a valid
  arrangement; it does not prove that no possible arrangement exists.

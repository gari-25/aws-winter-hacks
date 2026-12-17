
# API Contract - Shaadi Seating Solver

## Endpoint

POST /allocate

## Guest Object

{
  "id": "G001",
  "name": "Aarav Sharma",
  "familyId": "F001",
  "isElderly": true,
  "wheelchairRequired": false,
  "avoidDraft": true,
  "mustSeparateFrom": ["G015"]
}

## Table Object

{
  "id": "T01",
  "capacity": 8,
  "zone": "quiet",
  "wheelchairSpaces": 1
}

## Request Body

{
  "guests": [],
  "tables": [],
  "preferences": {
    "keepFamiliesTogether": true
  }
}

## Successful Response

{
  "status": "success",
  "assignments": [
    {
      "tableId": "T01",
      "guestIds": ["G001", "G002"]
    }
  ],
  "unassignedGuests": [],
  "constraintViolations": []
}

## Infeasible Response

{
  "status": "infeasible",
  "assignments": [],
  "unassignedGuests": ["G001"],
  "constraintViolations": [
    "No valid accessible seating available"
  ]
}

## Important Rules

1. Guest IDs must be unique.
2. Table IDs must be unique.
3. Table capacity must never be exceeded.
4. Guests marked as requiring wheelchair access
   must receive suitable seating.
5. Guests listed in mustSeparateFrom must not
   share a table.
6. Guests who must avoid draughts should not
   be assigned to drafty tables.
7. Family grouping is a preference, not an
   absolute requirement.
8. Infeasible hard constraints must be reported.

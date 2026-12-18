
from backend.models.schemas import AllocationRequest


VALID_ZONES = ["quiet", "normal", "drafty"]


def validate_input(request: AllocationRequest):
    errors = []

    guests = request.guests
    tables = request.tables

    # 1. Check whether guest IDs are unique
    guest_ids = [guest.id for guest in guests]

    if len(guest_ids) != len(set(guest_ids)):
        errors.append("Duplicate guest IDs found")

    # 2. Check whether table IDs are unique
    table_ids = [table.id for table in tables]

    if len(table_ids) != len(set(table_ids)):
        errors.append("Duplicate table IDs found")

    # 3. Validate guest information
    for guest in guests:

        if not isinstance(guest.id, str) or not guest.id.strip():
            errors.append("Guest ID cannot be empty")

        if not isinstance(guest.name, str) or not guest.name.strip():
            errors.append(f"Invalid name for guest {guest.id}")

        if not isinstance(guest.familyId, str):
            errors.append(f"Invalid familyId for guest {guest.id}")

        if not isinstance(guest.isElderly, bool):
            errors.append(f"Invalid isElderly for guest {guest.id}")

        if not isinstance(guest.wheelchairRequired, bool):
            errors.append(
                f"Invalid wheelchairRequired for guest {guest.id}"
            )

        if not isinstance(guest.avoidDraft, bool):
            errors.append(f"Invalid avoidDraft for guest {guest.id}")

        if not isinstance(guest.mustSeparateFrom, list):
            errors.append(
                f"Invalid mustSeparateFrom for guest {guest.id}"
            )

    # 4. Validate table information
    for table in tables:

        if not isinstance(table.id, str) or not table.id.strip():
            errors.append("Table ID cannot be empty")

        if type(table.capacity) is not int or table.capacity <= 0:
            errors.append(f"Invalid capacity for table {table.id}")

        if table.zone not in VALID_ZONES:
            errors.append(f"Invalid zone for table {table.id}")

        if (
            type(table.wheelchairSpaces) is not int
            or table.wheelchairSpaces < 0
        ):
            errors.append(
                f"Invalid wheelchairSpaces for table {table.id}"
            )
        elif (
            type(table.capacity) is int
            and table.wheelchairSpaces > table.capacity
        ):
            errors.append(
                f"Wheelchair spaces exceed capacity for table {table.id}"
            )

    # 5. Check guest separation references
    guest_id_set = set(guest_ids)

    for guest in guests:

        if not isinstance(guest.mustSeparateFrom, list):
            continue

        for other_id in guest.mustSeparateFrom:

            if other_id not in guest_id_set:
                errors.append(
                    f"Unknown guest {other_id} in separation list "
                    f"of {guest.id}"
                )

            if other_id == guest.id:
                errors.append(
                    f"Guest {guest.id} cannot be separated from themselves"
                )

    # 6. Validate preferences
    if not isinstance(request.preferences.keepFamiliesTogether, bool):
        errors.append("Invalid keepFamiliesTogether preference")

    return errors


def validate_assignments(request, result):

    violations = []

    guest_map = {guest.id: guest for guest in request.guests}
    table_map = {table.id: table for table in request.tables}

    assigned_guests = []

    # Check every table assignment
    for assignment in result.assignments:

        table_id = assignment.tableId

        # Check whether the assigned table exists
        if table_id not in table_map:
            violations.append(f"Unknown table: {table_id}")
            continue

        table = table_map[table_id]
        guest_ids = assignment.guestIds

        # Check table capacity
        if len(guest_ids) > table.capacity:
            violations.append(
                f"Table {table_id} exceeds its capacity"
            )

        wheelchair_count = 0

        for guest_id in guest_ids:

            # Check whether the guest exists
            if guest_id not in guest_map:
                violations.append(f"Unknown guest: {guest_id}")
                continue

            guest = guest_map[guest_id]

            assigned_guests.append(guest_id)

            # Check wheelchair requirements
            if guest.wheelchairRequired:
                wheelchair_count += 1

            # Check draught restriction
            if guest.avoidDraft and table.zone == "drafty":
                violations.append(
                    f"Guest {guest_id} assigned to a drafty table"
                )

        # Check available wheelchair spaces
        if wheelchair_count > table.wheelchairSpaces:
            violations.append(
                f"Insufficient wheelchair spaces at table {table_id}"
            )

        # Check separation constraints
        for guest_id in guest_ids:

            if guest_id not in guest_map:
                continue

            guest = guest_map[guest_id]

            for other_id in guest.mustSeparateFrom:

                if other_id in guest_ids:
                    violations.append(
                        f"Guests {guest_id} and {other_id} "
                        f"cannot share table {table_id}"
                    )

    # Check whether a guest has been assigned more than once
    if len(assigned_guests) != len(set(assigned_guests)):
        violations.append("A guest has been assigned more than once")

    # Check whether any guest is missing
    assigned_set = set(assigned_guests)

    for guest_id in guest_map:

        if guest_id not in assigned_set:
            violations.append(
                f"Guest {guest_id} has not been assigned"
            )

    return violations

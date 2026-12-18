
from backend.models.schemas import AllocationResult, Assignment
from backend.validators.constraints import (
    validate_input,
    validate_assignments
)


def get_guest_priority(guest, guests):
    """
    Higher priority means the guest should be assigned earlier.
    """

    priority = 0

    if guest.wheelchairRequired:
        priority += 100

    if guest.avoidDraft:
        priority += 30

    if guest.isElderly:
        priority += 20

    # Guests with more separation restrictions are harder to place.
    priority += 10 * len(guest.mustSeparateFrom)

    # Prefer assigning members of a family close together.
    if guest.familyId:
        family_size = sum(
            1 for g in guests
            if g.familyId == guest.familyId
        )
        priority += family_size

    return priority


def get_suitable_tables(guest, tables, assignments,
                        guests_by_id, table_map):
    """
    Return tables where the guest can be assigned
    without violating hard constraints.
    """

    suitable = []

    for table in tables:

        table_id = table.id
        current_guests = assignments[table_id]

        # Check table capacity
        if len(current_guests) >= table.capacity:
            continue

        # Check wheelchair spaces
        wheelchair_count = sum(
            1 for guest_id in current_guests
            if guests_by_id[guest_id].wheelchairRequired
        )

        if guest.wheelchairRequired:
            if wheelchair_count >= table.wheelchairSpaces:
                continue

        # Check draught restriction
        if guest.avoidDraft and table.zone == "drafty":
            continue

        # Check guest separation restrictions in both directions
        conflict = False

        for other_id in current_guests:

            other_guest = guests_by_id[other_id]

            if (
                other_id in guest.mustSeparateFrom
                or guest.id in other_guest.mustSeparateFrom
            ):
                conflict = True
                break

        if conflict:
            continue

        suitable.append(table)

    return suitable


def calculate_table_score(guest, table, assignments,
                           guests_by_id, preferences):
    """
    Higher score means a table is more preferable.
    """

    score = 0

    current_guests = assignments[table.id]

    # Prefer quiet tables for elderly guests
    if guest.isElderly and table.zone == "quiet":
        score += 50

    # Prefer quiet or normal tables for guests avoiding drafts
    if guest.avoidDraft and table.zone == "quiet":
        score += 20

    # Prefer sitting with family members
    if preferences.keepFamiliesTogether and guest.familyId:

        for guest_id in current_guests:

            other_guest = guests_by_id[guest_id]

            if other_guest.familyId == guest.familyId:
                score += 40

    # Slightly prefer tables that already have guests
    # This helps avoid unnecessarily spreading families.
    if current_guests:
        score += 5

    # Use fewer tables when possible, without overriding
    # hard constraints.
    return score


def allocate_seating(request):
    """
    Generate a seating arrangement using a greedy
    constraint-based allocation approach.
    """

    # Step 1: Validate input
    errors = validate_input(request)

    if errors:
        return AllocationResult(
            status="invalid_input",
            constraintViolations=errors
        )

    guests = request.guests
    tables = request.tables
    preferences = request.preferences

    # Step 2: Create lookup dictionaries
    guests_by_id = {
        guest.id: guest for guest in guests
    }

    table_map = {
        table.id: table for table in tables
    }

    # Step 3: Initialize empty assignments
    assignments = {
        table.id: [] for table in tables
    }

    # Step 4: Sort guests by priority
    sorted_guests = sorted(
        guests,
        key=lambda guest: get_guest_priority(guest, guests),
        reverse=True
    )

    unassigned = []

    # Step 5: Assign guests one by one
    for guest in sorted_guests:

        suitable_tables = get_suitable_tables(
            guest,
            tables,
            assignments,
            guests_by_id,
            table_map
        )

        # No suitable table found
        if not suitable_tables:
            unassigned.append(guest.id)
            continue

        # Step 6: Select the best table
        best_table = max(
            suitable_tables,
            key=lambda table: calculate_table_score(
                guest,
                table,
                assignments,
                guests_by_id,
                preferences
            )
        )

        # Step 7: Assign the guest
        assignments[best_table.id].append(guest.id)

    # Step 8: Convert assignments to result objects
    final_assignments = [
        Assignment(
            tableId=table_id,
            guestIds=guest_ids
        )
        for table_id, guest_ids in assignments.items()
        if guest_ids
    ]

    result = AllocationResult(
        status="success",
        assignments=final_assignments,
        unassignedGuests=unassigned,
        constraintViolations=[]
    )

    # Step 9: Validate the generated arrangement
    violations = validate_assignments(request, result)

    if violations:
        result.status = "infeasible"
        result.constraintViolations = violations

    elif unassigned:
        result.status = "infeasible"
        result.constraintViolations = [
            "Some guests could not be assigned to suitable tables"
        ]

    return result

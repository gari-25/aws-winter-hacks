
import unittest

from backend.models.schemas import (
    Guest,
    Table,
    Preferences,
    AllocationRequest
)

from backend.allocator.algorithm import allocate_seating


class TestSeatingAlgorithm(unittest.TestCase):

    def setUp(self):

        self.guests = [
            Guest(
                id="G001",
                name="Aarav",
                familyId="F001",
                isElderly=True,
                wheelchairRequired=False,
                avoidDraft=True,
                mustSeparateFrom=["G003"]
            ),

            Guest(
                id="G002",
                name="Riya",
                familyId="F001",
                isElderly=False,
                wheelchairRequired=True,
                avoidDraft=False,
                mustSeparateFrom=[]
            ),

            Guest(
                id="G003",
                name="Kabir",
                familyId="F002",
                isElderly=False,
                wheelchairRequired=False,
                avoidDraft=False,
                mustSeparateFrom=[]
            )
        ]

        self.tables = [
            Table(
                id="T01",
                capacity=2,
                zone="quiet",
                wheelchairSpaces=1
            ),

            Table(
                id="T02",
                capacity=2,
                zone="normal",
                wheelchairSpaces=0
            )
        ]

        self.request = AllocationRequest(
            guests=self.guests,
            tables=self.tables,
            preferences=Preferences(
                keepFamiliesTogether=True
            )
        )

    def test_all_guests_are_assigned(self):

        result = allocate_seating(self.request)

        self.assertEqual(result.status, "success")
        self.assertEqual(result.unassignedGuests, [])

    def test_table_capacity_is_not_exceeded(self):

        result = allocate_seating(self.request)

        table_map = {
            table.id: table for table in self.tables
        }

        for assignment in result.assignments:

            self.assertLessEqual(
                len(assignment.guestIds),
                table_map[assignment.tableId].capacity
            )

    def test_separated_guests_are_not_together(self):

        result = allocate_seating(self.request)

        for assignment in result.assignments:

            self.assertFalse(
                "G001" in assignment.guestIds
                and "G003" in assignment.guestIds
            )

    def test_wheelchair_guest_gets_accessible_space(self):

        result = allocate_seating(self.request)

        for assignment in result.assignments:

            if "G002" in assignment.guestIds:

                table = next(
                    t for t in self.tables
                    if t.id == assignment.tableId
                )

                self.assertGreaterEqual(
                    table.wheelchairSpaces, 1
                )

    def test_elderly_guest_prefers_quiet_table(self):

        result = allocate_seating(self.request)

        assigned_table = None

        for assignment in result.assignments:

            if "G001" in assignment.guestIds:

                assigned_table = next(
                    t for t in self.tables
                    if t.id == assignment.tableId
                )

        self.assertIsNotNone(assigned_table)
        self.assertEqual(assigned_table.zone, "quiet")

    def test_insufficient_capacity(self):

        request = AllocationRequest(
            guests=self.guests,
            tables=[
                Table(
                    id="T01",
                    capacity=1,
                    zone="quiet",
                    wheelchairSpaces=1
                )
            ]
        )

        result = allocate_seating(request)

        self.assertEqual(result.status, "infeasible")
        self.assertGreater(len(result.unassignedGuests), 0)

    def test_draft_restriction(self):

        request = AllocationRequest(
            guests=self.guests,
            tables=[
                Table(
                    id="T01",
                    capacity=3,
                    zone="drafty",
                    wheelchairSpaces=1
                )
            ]
        )

        result = allocate_seating(request)

        self.assertEqual(result.status, "infeasible")
        self.assertIn("G001", result.unassignedGuests)


if __name__ == "__main__":
    unittest.main()


import unittest

from backend.models.schemas import (
    Guest,
    Table,
    Preferences,
    AllocationRequest,
    Assignment,
    AllocationResult
)


class TestSchemas(unittest.TestCase):

    def test_guest_creation(self):
        guest = Guest(
            id="G001",
            name="Aarav Sharma",
            familyId="F001",
            isElderly=True,
            wheelchairRequired=False,
            avoidDraft=True,
            mustSeparateFrom=["G015"]
        )

        self.assertEqual(guest.id, "G001")
        self.assertEqual(guest.familyId, "F001")
        self.assertTrue(guest.isElderly)

    def test_table_creation(self):
        table = Table(
            id="T01",
            capacity=8,
            zone="quiet",
            wheelchairSpaces=1
        )

        self.assertEqual(table.capacity, 8)
        self.assertEqual(table.wheelchairSpaces, 1)

    def test_allocation_result(self):
        result = AllocationResult(
            status="success",
            assignments=[
                Assignment(
                    tableId="T01",
                    guestIds=["G001", "G002"]
                )
            ]
        )

        response = result.to_dict()

        self.assertEqual(response["status"], "success")
        self.assertEqual(
            response["assignments"][0]["tableId"],
            "T01"
        )
        self.assertEqual(response["unassignedGuests"], [])
        self.assertEqual(response["constraintViolations"], [])


if __name__ == "__main__":
    unittest.main()

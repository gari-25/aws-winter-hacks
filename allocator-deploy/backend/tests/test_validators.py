
import unittest

from backend.models.schemas import (
    Guest,
    Table,
    Preferences,
    AllocationRequest,
    Assignment,
    AllocationResult
)

from backend.validators.constraints import (
    validate_input,
    validate_assignments
)


class TestValidators(unittest.TestCase):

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

    def test_valid_input(self):

        errors = validate_input(self.request)

        self.assertEqual(errors, [])

    def test_duplicate_guest_ids(self):

        duplicate_guest = Guest(
            id="G001",
            name="Duplicate",
            familyId="F003",
            isElderly=False,
            wheelchairRequired=False,
            avoidDraft=False,
            mustSeparateFrom=[]
        )

        request = AllocationRequest(
            guests=self.guests + [duplicate_guest],
            tables=self.tables
        )

        errors = validate_input(request)

        self.assertTrue(
            any("Duplicate guest IDs" in e for e in errors)
        )

    def test_invalid_table_capacity(self):

        invalid_table = Table(
            id="T03",
            capacity=-5,
            zone="quiet",
            wheelchairSpaces=0
        )

        request = AllocationRequest(
            guests=self.guests,
            tables=self.tables + [invalid_table]
        )

        errors = validate_input(request)

        self.assertTrue(
            any("Invalid capacity" in e for e in errors)
        )

    def test_valid_assignments(self):

        result = AllocationResult(
            status="success",
            assignments=[
                Assignment("T01", ["G001", "G002"]),
                Assignment("T02", ["G003"])
            ]
        )

        violations = validate_assignments(
            self.request,
            result
        )

        self.assertEqual(violations, [])

    def test_separation_violation(self):

        result = AllocationResult(
            status="success",
            assignments=[
                Assignment("T01", ["G001", "G003"]),
                Assignment("T02", ["G002"])
            ]
        )

        violations = validate_assignments(
            self.request,
            result
        )

        self.assertTrue(
            any("cannot share table" in v for v in violations)
        )

    def test_wheelchair_space_violation(self):

        result = AllocationResult(
            status="success",
            assignments=[
                Assignment("T02", ["G001", "G002"]),
                Assignment("T01", ["G003"])
            ]
        )

        violations = validate_assignments(
            self.request,
            result
        )

        self.assertTrue(
            any("Insufficient wheelchair spaces" in v
                for v in violations)
        )

    def test_draft_violation(self):

        drafty_table = Table(
            id="T03",
            capacity=3,
            zone="drafty",
            wheelchairSpaces=0
        )

        request = AllocationRequest(
            guests=self.guests,
            tables=self.tables + [drafty_table]
        )

        result = AllocationResult(
            status="success",
            assignments=[
                Assignment("T03", ["G001"]),
                Assignment("T01", ["G002", "G003"])
            ]
        )

        violations = validate_assignments(request, result)

        self.assertTrue(
            any("drafty table" in v for v in violations)
        )


if __name__ == "__main__":
    unittest.main()

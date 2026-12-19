import unittest
from unittest.mock import MagicMock

from backend.database import repository
from backend.database.repository import (
    RepositoryError,
    COLLECTION_WEDDINGS,
    COLLECTION_GUESTS,
    COLLECTION_TABLES,
    COLLECTION_PLANS,
    create_wedding,
    get_wedding,
    update_wedding,
    delete_wedding,
    add_guests,
    replace_guests,
    get_guests,
    get_guest,
    update_guest,
    delete_guest,
    add_tables,
    replace_tables,
    get_tables,
    get_table,
    update_table,
    delete_table,
    save_seating_plan,
    get_seating_plan,
    list_seating_plans,
    get_latest_seating_plan,
    get_latest_valid_seating_plan,
    delete_seating_plan,
    ensure_indexes,
    persist_allocation,
)
from backend.models.schemas import (
    Guest,
    Table,
    Preferences,
    AllocationRequest,
    Assignment,
    AllocationResult,
)


class FakeDB(dict):
    """Dict-like stand-in for a pymongo database.

    Each collection name maps to its own MagicMock so that
    db["guests"] and db["tables"] are distinct mocks.
    """

    def __missing__(self, key):
        collection = MagicMock(name=f"collection:{key}")
        self[key] = collection
        return collection


def make_db():
    """Return a fake database whose collections are MagicMocks."""
    return FakeDB()


def make_request():
    guests = [
        Guest(
            id="G001",
            name="Aarav Sharma",
            familyId="F001",
            isElderly=True,
            wheelchairRequired=False,
            avoidDraft=True,
            mustSeparateFrom=[],
        ),
        Guest(
            id="G002",
            name="Diya Patel",
            familyId="F001",
            isElderly=False,
            wheelchairRequired=True,
            avoidDraft=False,
            mustSeparateFrom=["G003"],
        ),
    ]
    tables = [
        Table(id="T01", capacity=4, zone="quiet", wheelchairSpaces=1),
        Table(id="T02", capacity=6, zone="normal", wheelchairSpaces=0),
    ]
    return AllocationRequest(
        guests=guests,
        tables=tables,
        preferences=Preferences(keepFamiliesTogether=True),
    )


def make_result(status="success"):
    return AllocationResult(
        status=status,
        assignments=[Assignment(tableId="T01", guestIds=["G001", "G002"])],
        unassignedGuests=["G003"] if status == "infeasible" else [],
        constraintViolations=["some violation"] if status == "infeasible" else [],
    )


class TestIndexes(unittest.TestCase):

    def test_ensure_indexes(self):
        db = make_db()
        ensure_indexes(db)

        weddings = db[COLLECTION_WEDDINGS]
        guests = db[COLLECTION_GUESTS]
        tables = db[COLLECTION_TABLES]
        plans = db[COLLECTION_PLANS]

        weddings.create_index.assert_called_once_with("weddingId", unique=True)

        guests.create_index.assert_called_once_with(
            [("weddingId", 1), ("id", 1)], unique=True
        )
        tables.create_index.assert_called_once_with(
            [("weddingId", 1), ("id", 1)], unique=True
        )
        plans.create_index.assert_called_once_with(
            [("weddingId", 1), ("createdAt", -1)]
        )


class TestWeddings(unittest.TestCase):

    def test_create_wedding_generates_id(self):
        db = make_db()
        wid = create_wedding(details={"name": "Sharma Wedding"}, db=db)

        self.assertTrue(wid)
        weddings = db[COLLECTION_WEDDINGS]
        weddings.update_one.assert_called_once()
        args, kwargs = weddings.update_one.call_args
        self.assertEqual(args[0], {"weddingId": wid})
        self.assertTrue(kwargs["upsert"])
        self.assertEqual(args[1]["$set"]["details"], {"name": "Sharma Wedding"})

    def test_create_wedding_uses_given_id(self):
        db = make_db()
        wid = create_wedding(wedding_id="W123", db=db)
        self.assertEqual(wid, "W123")

    def test_get_wedding_returns_none_when_missing(self):
        db = make_db()
        db[COLLECTION_WEDDINGS].find_one.return_value = None
        self.assertIsNone(get_wedding("W123", db=db))
        db[COLLECTION_WEDDINGS].find_one.assert_called_once_with(
            {"weddingId": "W123"}
        )

    def test_get_wedding_serializes_doc(self):
        db = make_db()
        db[COLLECTION_WEDDINGS].find_one.return_value = {
            "weddingId": "W123",
            "details": {"name": "Sharma"},
        }
        doc = get_wedding("W123", db=db)
        self.assertEqual(doc["weddingId"], "W123")
        self.assertEqual(doc["details"]["name"], "Sharma")

    def test_update_wedding_merges_details(self):
        db = make_db()
        db[COLLECTION_WEDDINGS].update_one.return_value.matched_count = 1
        updated = update_wedding("W123", details={"venue": "Hall A"}, db=db)
        self.assertTrue(updated)
        args, kwargs = db[COLLECTION_WEDDINGS].update_one.call_args
        self.assertEqual(args[0], {"weddingId": "W123"})
        self.assertEqual(args[1]["$set"]["details.venue"], "Hall A")

    def test_delete_wedding_cascades(self):
        db = make_db()
        db[COLLECTION_WEDDINGS].delete_one.return_value.deleted_count = 1
        deleted = delete_wedding("W123", db=db)

        self.assertTrue(deleted)
        for collection in (
            COLLECTION_GUESTS,
            COLLECTION_TABLES,
            COLLECTION_PLANS,
        ):
            db[collection].delete_many.assert_called_once_with(
                {"weddingId": "W123"}
            )
        db[COLLECTION_WEDDINGS].delete_one.assert_called_once_with(
            {"weddingId": "W123"}
        )


class TestGuests(unittest.TestCase):

    def test_add_guests_preserves_fields_and_adds_wedding_id(self):
        db = make_db()
        guests = make_request().guests
        add_guests("W123", guests, db=db)

        docs = db[COLLECTION_GUESTS].insert_many.call_args[0][0]
        self.assertEqual(len(docs), 2)

        g1 = docs[0]
        self.assertEqual(g1["weddingId"], "W123")
        self.assertEqual(g1["id"], "G001")
        self.assertEqual(g1["name"], "Aarav Sharma")
        self.assertEqual(g1["familyId"], "F001")
        self.assertIs(g1["isElderly"], True)
        self.assertIs(g1["wheelchairRequired"], False)
        self.assertIs(g1["avoidDraft"], True)
        self.assertEqual(g1["mustSeparateFrom"], [])

        g2 = docs[1]
        self.assertIs(g2["wheelchairRequired"], True)
        self.assertEqual(g2["mustSeparateFrom"], ["G003"])

    def test_add_guests_empty_list(self):
        db = make_db()
        result = add_guests("W123", [], db=db)
        self.assertEqual(result, 0)
        db[COLLECTION_GUESTS].insert_many.assert_not_called()

    def test_replace_guests_deletes_then_inserts(self):
        db = make_db()
        guests = make_request().guests
        count = replace_guests("W123", guests, db=db)

        self.assertEqual(count, 2)
        db[COLLECTION_GUESTS].delete_many.assert_called_once_with(
            {"weddingId": "W123"}
        )
        docs = db[COLLECTION_GUESTS].insert_many.call_args[0][0]
        self.assertTrue(all(d["weddingId"] == "W123" for d in docs))

    def test_get_guests_scoped_by_wedding(self):
        db = make_db()
        db[COLLECTION_GUESTS].find.return_value = [
            {"weddingId": "W123", "id": "G001", "name": "Aarav"}
        ]
        guests = get_guests("W123", db=db)

        db[COLLECTION_GUESTS].find.assert_called_once_with(
            {"weddingId": "W123"}
        )
        self.assertEqual(len(guests), 1)
        self.assertEqual(guests[0]["id"], "G001")

    def test_get_guest(self):
        db = make_db()
        db[COLLECTION_GUESTS].find_one.return_value = {
            "weddingId": "W123",
            "id": "G001",
            "name": "Aarav",
        }
        guest = get_guest("W123", "G001", db=db)
        db[COLLECTION_GUESTS].find_one.assert_called_once_with(
            {"weddingId": "W123", "id": "G001"}
        )
        self.assertEqual(guest["name"], "Aarav")

    def test_get_guests_strips_internal_fields(self):
        """Regression: Mongo internals must never reach Guest(**data)."""
        db = make_db()
        dirty = {
            "_id": "665f1f77bcf86cd799439011",
            "weddingId": "W123",
            "id": "G001",
            "name": "Aarav",
            "familyId": "F001",
            "isElderly": True,
            "wheelchairRequired": False,
            "avoidDraft": True,
            "mustSeparateFrom": ["G002"],
            "createdAt": "2026-01-01T00:00:00+00:00",
            "updatedAt": "2026-01-02T00:00:00+00:00",
            "internalNote": "should not leak",
        }
        db[COLLECTION_GUESTS].find.return_value = [dirty]

        guests = get_guests("W123", db=db)

        self.assertEqual(len(guests), 1)
        guest = guests[0]
        for internal in ("_id", "weddingId", "createdAt", "updatedAt",
                         "internalNote"):
            self.assertNotIn(internal, guest)

        # The cleaned dict must be directly usable by the allocator.
        rebuilt = Guest(**guest)
        self.assertEqual(rebuilt.id, "G001")
        self.assertEqual(rebuilt.mustSeparateFrom, ["G002"])

    def test_update_guest(self):
        db = make_db()
        db[COLLECTION_GUESTS].update_one.return_value.matched_count = 1
        updated = update_guest(
            "W123", "G001", {"name": "Aarav Kumar"}, db=db
        )
        self.assertTrue(updated)
        args, kwargs = db[COLLECTION_GUESTS].update_one.call_args
        self.assertEqual(args[0], {"weddingId": "W123", "id": "G001"})
        self.assertEqual(args[1]["$set"]["name"], "Aarav Kumar")
        self.assertIn("updatedAt", args[1]["$set"])

    def test_delete_guest(self):
        db = make_db()
        db[COLLECTION_GUESTS].delete_one.return_value.deleted_count = 1
        self.assertTrue(delete_guest("W123", "G001", db=db))
        db[COLLECTION_GUESTS].delete_one.assert_called_once_with(
            {"weddingId": "W123", "id": "G001"}
        )


class TestTables(unittest.TestCase):

    def test_add_tables_preserves_fields_and_types(self):
        db = make_db()
        tables = make_request().tables
        add_tables("W123", tables, db=db)

        docs = db[COLLECTION_TABLES].insert_many.call_args[0][0]
        self.assertEqual(len(docs), 2)

        t1 = docs[0]
        self.assertEqual(t1["weddingId"], "W123")
        self.assertEqual(t1["id"], "T01")
        self.assertEqual(t1["capacity"], 4)
        self.assertIsInstance(t1["capacity"], int)
        self.assertEqual(t1["zone"], "quiet")
        self.assertEqual(t1["wheelchairSpaces"], 1)

    def test_replace_tables(self):
        db = make_db()
        count = replace_tables("W123", make_request().tables, db=db)
        self.assertEqual(count, 2)
        db[COLLECTION_TABLES].delete_many.assert_called_once_with(
            {"weddingId": "W123"}
        )

    def test_get_tables_scoped_by_wedding(self):
        db = make_db()
        db[COLLECTION_TABLES].find.return_value = [
            {"weddingId": "W123", "id": "T01", "capacity": 4}
        ]
        tables = get_tables("W123", db=db)
        db[COLLECTION_TABLES].find.assert_called_once_with(
            {"weddingId": "W123"}
        )
        self.assertEqual(tables[0]["id"], "T01")

    def test_get_tables_strips_internal_fields(self):
        """Regression: Mongo internals must never reach Table(**data)."""
        db = make_db()
        dirty = {
            "_id": "665f1f77bcf86cd799439012",
            "weddingId": "W123",
            "id": "T01",
            "capacity": 8,
            "zone": "quiet",
            "wheelchairSpaces": 2,
            "createdAt": "2026-01-01T00:00:00+00:00",
        }
        db[COLLECTION_TABLES].find.return_value = [dirty]

        tables = get_tables("W123", db=db)

        table = tables[0]
        for internal in ("_id", "weddingId", "createdAt"):
            self.assertNotIn(internal, table)

        rebuilt = Table(**table)
        self.assertEqual(rebuilt.id, "T01")
        self.assertEqual(rebuilt.capacity, 8)

    def test_get_table(self):
        db = make_db()
        db[COLLECTION_TABLES].find_one.return_value = {
            "weddingId": "W123",
            "id": "T01",
            "zone": "quiet",
        }
        table = get_table("W123", "T01", db=db)
        self.assertEqual(table["zone"], "quiet")

    def test_update_table(self):
        db = make_db()
        db[COLLECTION_TABLES].update_one.return_value.matched_count = 1
        self.assertTrue(
            update_table("W123", "T01", {"capacity": 8}, db=db)
        )
        args, kwargs = db[COLLECTION_TABLES].update_one.call_args
        self.assertEqual(args[1]["$set"]["capacity"], 8)

    def test_delete_table(self):
        db = make_db()
        db[COLLECTION_TABLES].delete_one.return_value.deleted_count = 1
        self.assertTrue(delete_table("W123", "T01", db=db))


class TestSeatingPlans(unittest.TestCase):

    def test_save_seating_plan_success(self):
        db = make_db()
        db[COLLECTION_PLANS].insert_one.return_value.inserted_id = "abc123"

        plan_id = save_seating_plan(
            "W123",
            make_result("success"),
            preferences=Preferences(),
            db=db,
        )

        self.assertEqual(plan_id, "abc123")
        doc = db[COLLECTION_PLANS].insert_one.call_args[0][0]
        self.assertEqual(doc["weddingId"], "W123")
        self.assertEqual(doc["status"], "success")
        self.assertEqual(
            doc["assignments"],
            [{"tableId": "T01", "guestIds": ["G001", "G002"]}],
        )
        self.assertEqual(doc["unassignedGuests"], [])
        self.assertEqual(doc["constraintViolations"], [])
        self.assertIn("createdAt", doc)

    def test_save_seating_plan_infeasible_keeps_details(self):
        db = make_db()
        db[COLLECTION_PLANS].insert_one.return_value.inserted_id = "xyz"

        save_seating_plan("W123", make_result("infeasible"), db=db)
        doc = db[COLLECTION_PLANS].insert_one.call_args[0][0]

        self.assertEqual(doc["status"], "infeasible")
        self.assertEqual(doc["unassignedGuests"], ["G003"])
        self.assertEqual(doc["constraintViolations"], ["some violation"])

    def test_list_seating_plans_scoped_and_sorted(self):
        db = make_db()
        db[COLLECTION_PLANS].find.return_value.sort.return_value.limit.return_value = []
        plans = list_seating_plans("W123", db=db)

        db[COLLECTION_PLANS].find.assert_called_once_with(
            {"weddingId": "W123"}
        )
        chain = db[COLLECTION_PLANS].find.return_value
        chain.sort.assert_called_once_with("createdAt", -1)
        self.assertEqual(plans, [])

    def test_get_latest_seating_plan_empty(self):
        db = make_db()
        # Iterating an exhausted MagicMock cursor yields nothing.
        self.assertIsNone(get_latest_seating_plan("W123", db=db))

    def test_get_latest_valid_seating_plan_filters_success(self):
        db = make_db()
        db[COLLECTION_PLANS].find.return_value.sort.return_value.limit.return_value = iter(
            [{"weddingId": "W123", "status": "success"}]
        )
        plan = get_latest_valid_seating_plan("W123", db=db)

        db[COLLECTION_PLANS].find.assert_called_once_with(
            {"weddingId": "W123", "status": "success"}
        )
        self.assertEqual(plan["status"], "success")

    def test_get_latest_valid_seating_plan_empty(self):
        db = make_db()
        self.assertIsNone(get_latest_valid_seating_plan("W123", db=db))

    def test_delete_seating_plan_invalid_id(self):
        db = make_db()
        db[COLLECTION_PLANS].delete_one.return_value.deleted_count = 0
        # bson may be unavailable; either way an invalid id must not raise
        result = delete_seating_plan("not-an-object-id", db=db)
        self.assertFalse(result)

    def test_delete_seating_plan_success(self):
        db = make_db()
        db[COLLECTION_PLANS].delete_one.return_value.deleted_count = 1
        self.assertTrue(delete_seating_plan("507f1f77bcf86cd799439011", db=db))


class TestPersistAllocation(unittest.TestCase):

    def test_persist_allocation_success(self):
        db = make_db()
        request = make_request()
        result = make_result("success")

        wid = persist_allocation(
            request,
            result,
            wedding_id="W123",
            wedding_details={"name": "Sharma Wedding"},
            db=db,
        )

        self.assertEqual(wid, "W123")

        # Wedding upserted with counts
        weddings = db[COLLECTION_WEDDINGS]
        weddings.update_one.assert_called_once()
        set_fields = weddings.update_one.call_args[0][1]["$set"]
        self.assertEqual(set_fields["guestCount"], 2)
        self.assertEqual(set_fields["tableCount"], 2)
        self.assertEqual(set_fields["details"], {"name": "Sharma Wedding"})

        # Guests and tables replaced under the wedding
        guest_docs = db[COLLECTION_GUESTS].insert_many.call_args[0][0]
        self.assertEqual(len(guest_docs), 2)
        self.assertTrue(all(d["weddingId"] == "W123" for d in guest_docs))
        db[COLLECTION_GUESTS].delete_many.assert_called_once_with(
            {"weddingId": "W123"}
        )

        table_docs = db[COLLECTION_TABLES].insert_many.call_args[0][0]
        self.assertEqual(len(table_docs), 2)
        self.assertTrue(all(d["weddingId"] == "W123" for d in table_docs))

        # Seating plan appended with full result
        plan = db[COLLECTION_PLANS].insert_one.call_args[0][0]
        self.assertEqual(plan["weddingId"], "W123")
        self.assertEqual(plan["status"], "success")
        self.assertEqual(plan["preferences"]["keepFamiliesTogether"], True)

    def test_persist_allocation_generates_wedding_id(self):
        db = make_db()
        wid = persist_allocation(make_request(), make_result(), db=db)
        self.assertTrue(wid)
        self.assertEqual(
            db[COLLECTION_WEDDINGS].update_one.call_args[0][0],
            {"weddingId": wid},
        )

    def test_persist_allocation_invalid_input_preserves_data(self):
        """Invalid requests must not wipe stored guests/tables; only the
        failed plan attempt is recorded."""
        db = make_db()
        request = make_request()
        # Duplicate guest ID -> invalid input
        request.guests.append(request.guests[0])
        result = AllocationResult(
            status="invalid_input",
            constraintViolations=["Duplicate guest IDs found"],
        )

        wid = persist_allocation(request, result, wedding_id="W1", db=db)

        self.assertEqual(wid, "W1")
        db[COLLECTION_WEDDINGS].update_one.assert_not_called()
        db[COLLECTION_GUESTS].delete_many.assert_not_called()
        db[COLLECTION_GUESTS].insert_many.assert_not_called()
        db[COLLECTION_TABLES].delete_many.assert_not_called()
        db[COLLECTION_TABLES].insert_many.assert_not_called()

        plan = db[COLLECTION_PLANS].insert_one.call_args[0][0]
        self.assertEqual(plan["status"], "invalid_input")
        self.assertEqual(plan["constraintViolations"],
                         ["Duplicate guest IDs found"])

    def test_persist_allocation_infeasible(self):
        db = make_db()
        persist_allocation(
            make_request(), make_result("infeasible"), db=db
        )
        plan = db[COLLECTION_PLANS].insert_one.call_args[0][0]
        self.assertEqual(plan["status"], "infeasible")
        self.assertEqual(plan["unassignedGuests"], ["G003"])
        self.assertEqual(plan["constraintViolations"], ["some violation"])


class TestErrorHandling(unittest.TestCase):

    def test_pyMongo_error_wrapped_without_details(self):
        db = make_db()
        db[COLLECTION_GUESTS].find.side_effect = repository.PyMongoError(
            "connection failed"
        )

        with self.assertRaises(RepositoryError) as ctx:
            get_guests("W123", db=db)

        self.assertNotIn("connection failed", str(ctx.exception))
        self.assertNotIn("mongodb://", str(ctx.exception))

    def test_db_failure_raises_repository_error(self):
        db = make_db()
        db[COLLECTION_WEDDINGS].update_one.side_effect = (
            repository.PyMongoError("boom")
        )

        with self.assertRaises(RepositoryError):
            create_wedding(db=db)

    def test_db_access_failure_raises_repository_error(self):
        class BadDB:
            def __getitem__(self, name):
                raise repository.PyMongoError("no db")

        with self.assertRaises(RepositoryError):
            get_wedding("W1", db=BadDB())


if __name__ == "__main__":
    unittest.main()

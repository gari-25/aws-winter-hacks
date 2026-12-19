"""Repository layer for MongoDB persistence.

All database access goes through the shared connection in
backend.database.mogodb.get_database(). No credentials or connection
URIs are stored or exposed here.
"""

import uuid
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone

try:
    from bson import ObjectId
except ImportError:  # pragma: no cover - pymongo is a runtime dependency
    ObjectId = None

try:
    from pymongo.errors import PyMongoError
except ImportError:  # pragma: no cover - allows mock-based unit tests
    PyMongoError = Exception


COLLECTION_WEDDINGS = "weddings"
COLLECTION_GUESTS = "guests"
COLLECTION_TABLES = "tables"
COLLECTION_PLANS = "seating_plans"

DEFAULT_DATABASE = "Shaadi_seating_solver"


class RepositoryError(Exception):
    """Raised when a database operation fails.

    Messages intentionally exclude connection strings, credentials
    and other sensitive details.
    """


def _utcnow():
    return datetime.now(timezone.utc)


def _resolve_db(db):
    if db is not None:
        return db
    try:
        from backend.database.mogodb import get_database
        return get_database()
    except Exception as exc:
        raise RepositoryError(
            "Database connection is not available"
        ) from exc


def _serialize(value):
    if ObjectId is not None and isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _serialize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize(item) for item in value]
    return value


def _serialize_doc(doc):
    if doc is None:
        return None
    return {key: _serialize(value) for key, value in doc.items()}


# Fields exposed by the public API contract. MongoDB internals
# (_id, weddingId, createdAt, updatedAt, ...) are stripped so stored
# documents can be fed back into Guest(**data) / Table(**data).
GUEST_PUBLIC_FIELDS = (
    "id",
    "name",
    "familyId",
    "isElderly",
    "wheelchairRequired",
    "avoidDraft",
    "mustSeparateFrom",
)

TABLE_PUBLIC_FIELDS = (
    "id",
    "capacity",
    "zone",
    "wheelchairSpaces",
)


def _public_doc(doc, fields):
    if doc is None:
        return None
    return {key: doc[key] for key in fields if key in doc}


def _to_document(obj):
    if is_dataclass(obj):
        return asdict(obj)
    if isinstance(obj, dict):
        return dict(obj)
    raise RepositoryError("Unsupported document type")


def _wrap_errors(action, fn):
    try:
        return fn()
    except RepositoryError:
        raise
    except PyMongoError as exc:
        raise RepositoryError(f"Failed to {action}") from exc


def ensure_indexes(db=None):
    """Create indexes for all collections. Safe to call repeatedly."""

    def _create(database):
        database[COLLECTION_WEDDINGS].create_index(
            "weddingId", unique=True
        )
        database[COLLECTION_GUESTS].create_index(
            [("weddingId", 1), ("id", 1)], unique=True
        )
        database[COLLECTION_TABLES].create_index(
            [("weddingId", 1), ("id", 1)], unique=True
        )
        database[COLLECTION_PLANS].create_index(
            [("weddingId", 1), ("createdAt", -1)]
        )

    return _wrap_errors("create database indexes", lambda: _create(_resolve_db(db)))


# ---------------------------------------------------------------------------
# Weddings
# ---------------------------------------------------------------------------

def create_wedding(wedding_id=None, details=None, db=None):
    """Create or update a wedding record. Returns the weddingId."""
    wid = wedding_id or str(uuid.uuid4())
    now = _utcnow()

    def _upsert(database):
        database[COLLECTION_WEDDINGS].update_one(
            {"weddingId": wid},
            {
                "$set": {
                    "weddingId": wid,
                    "details": details or {},
                    "updatedAt": now,
                },
                "$setOnInsert": {"createdAt": now},
            },
            upsert=True,
        )
        return wid

    return _wrap_errors("save wedding", lambda: _upsert(_resolve_db(db)))


def get_wedding(wedding_id, db=None):
    def _find(database):
        return _serialize_doc(
            database[COLLECTION_WEDDINGS].find_one(
                {"weddingId": wedding_id}
            )
        )

    return _wrap_errors("retrieve wedding", lambda: _find(_resolve_db(db)))


def update_wedding(wedding_id, details=None, db=None):
    """Merge new detail fields into an existing wedding."""
    now = _utcnow()

    def _update(database):
        fields = {"updatedAt": now}
        if details:
            for key, value in details.items():
                fields[f"details.{key}"] = value
        result = database[COLLECTION_WEDDINGS].update_one(
            {"weddingId": wedding_id},
            {"$set": fields},
        )
        return result.matched_count > 0

    return _wrap_errors("update wedding", lambda: _update(_resolve_db(db)))


def delete_wedding(wedding_id, db=None):
    """Delete a wedding and all of its guests, tables and plans."""

    def _delete(database):
        database[COLLECTION_GUESTS].delete_many({"weddingId": wedding_id})
        database[COLLECTION_TABLES].delete_many({"weddingId": wedding_id})
        database[COLLECTION_PLANS].delete_many({"weddingId": wedding_id})
        result = database[COLLECTION_WEDDINGS].delete_one(
            {"weddingId": wedding_id}
        )
        return result.deleted_count > 0

    return _wrap_errors("delete wedding", lambda: _delete(_resolve_db(db)))


# ---------------------------------------------------------------------------
# Guests
# ---------------------------------------------------------------------------

def _guest_document(wedding_id, guest):
    doc = _to_document(guest)
    doc["weddingId"] = wedding_id
    return doc


def add_guests(wedding_id, guests, db=None):
    """Insert guests for a wedding. Returns the number inserted."""
    docs = [_guest_document(wedding_id, g) for g in guests]
    if not docs:
        return 0

    def _insert(database):
        return database[COLLECTION_GUESTS].insert_many(docs).inserted_ids

    return _wrap_errors("save guests", lambda: _insert(_resolve_db(db)))


def replace_guests(wedding_id, guests, db=None):
    """Replace all guests belonging to a wedding."""

    def _replace(database):
        database[COLLECTION_GUESTS].delete_many({"weddingId": wedding_id})
        docs = [_guest_document(wedding_id, g) for g in guests]
        if docs:
            database[COLLECTION_GUESTS].insert_many(docs)
        return len(docs)

    return _wrap_errors("replace guests", lambda: _replace(_resolve_db(db)))


def get_guests(wedding_id, db=None):
    def _find(database):
        cursor = database[COLLECTION_GUESTS].find(
            {"weddingId": wedding_id}
        )
        return [
            _public_doc(_serialize_doc(doc), GUEST_PUBLIC_FIELDS)
            for doc in cursor
        ]

    return _wrap_errors("retrieve guests", lambda: _find(_resolve_db(db)))


def get_guest(wedding_id, guest_id, db=None):
    def _find(database):
        doc = _serialize_doc(
            database[COLLECTION_GUESTS].find_one(
                {"weddingId": wedding_id, "id": guest_id}
            )
        )
        return _public_doc(doc, GUEST_PUBLIC_FIELDS)

    return _wrap_errors("retrieve guest", lambda: _find(_resolve_db(db)))


def update_guest(wedding_id, guest_id, fields, db=None):
    """Update fields on a single guest. Returns True if found."""
    fields = dict(fields)
    fields["updatedAt"] = _utcnow()

    def _update(database):
        result = database[COLLECTION_GUESTS].update_one(
            {"weddingId": wedding_id, "id": guest_id},
            {"$set": fields},
        )
        return result.matched_count > 0

    return _wrap_errors("update guest", lambda: _update(_resolve_db(db)))


def delete_guest(wedding_id, guest_id, db=None):
    def _delete(database):
        result = database[COLLECTION_GUESTS].delete_one(
            {"weddingId": wedding_id, "id": guest_id}
        )
        return result.deleted_count > 0

    return _wrap_errors("delete guest", lambda: _delete(_resolve_db(db)))


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------

def _table_document(wedding_id, table):
    doc = _to_document(table)
    doc["weddingId"] = wedding_id
    return doc


def add_tables(wedding_id, tables, db=None):
    """Insert tables for a wedding. Returns the inserted ids."""
    docs = [_table_document(wedding_id, t) for t in tables]
    if not docs:
        return []

    def _insert(database):
        return database[COLLECTION_TABLES].insert_many(docs).inserted_ids

    return _wrap_errors("save tables", lambda: _insert(_resolve_db(db)))


def replace_tables(wedding_id, tables, db=None):
    """Replace all tables belonging to a wedding."""

    def _replace(database):
        database[COLLECTION_TABLES].delete_many({"weddingId": wedding_id})
        docs = [_table_document(wedding_id, t) for t in tables]
        if docs:
            database[COLLECTION_TABLES].insert_many(docs)
        return len(docs)

    return _wrap_errors("replace tables", lambda: _replace(_resolve_db(db)))


def get_tables(wedding_id, db=None):
    def _find(database):
        cursor = database[COLLECTION_TABLES].find(
            {"weddingId": wedding_id}
        )
        return [
            _public_doc(_serialize_doc(doc), TABLE_PUBLIC_FIELDS)
            for doc in cursor
        ]

    return _wrap_errors("retrieve tables", lambda: _find(_resolve_db(db)))


def get_table(wedding_id, table_id, db=None):
    def _find(database):
        doc = _serialize_doc(
            database[COLLECTION_TABLES].find_one(
                {"weddingId": wedding_id, "id": table_id}
            )
        )
        return _public_doc(doc, TABLE_PUBLIC_FIELDS)

    return _wrap_errors("retrieve table", lambda: _find(_resolve_db(db)))


def update_table(wedding_id, table_id, fields, db=None):
    """Update fields on a single table. Returns True if found."""
    fields = dict(fields)
    fields["updatedAt"] = _utcnow()

    def _update(database):
        result = database[COLLECTION_TABLES].update_one(
            {"weddingId": wedding_id, "id": table_id},
            {"$set": fields},
        )
        return result.matched_count > 0

    return _wrap_errors("update table", lambda: _update(_resolve_db(db)))


def delete_table(wedding_id, table_id, db=None):
    def _delete(database):
        result = database[COLLECTION_TABLES].delete_one(
            {"weddingId": wedding_id, "id": table_id}
        )
        return result.deleted_count > 0

    return _wrap_errors("delete table", lambda: _delete(_resolve_db(db)))


# ---------------------------------------------------------------------------
# Seating plans
# ---------------------------------------------------------------------------

def save_seating_plan(wedding_id, result, preferences=None, db=None):
    """Persist an allocation result (success, infeasible or invalid).

    Returns the string form of the inserted document id.
    """
    doc = _to_document(result)
    doc["weddingId"] = wedding_id
    doc["preferences"] = _to_document(preferences) if preferences else {}
    doc["createdAt"] = _utcnow()

    def _insert(database):
        inserted_id = database[COLLECTION_PLANS].insert_one(doc).inserted_id
        return str(inserted_id)

    return _wrap_errors("save seating plan", lambda: _insert(_resolve_db(db)))


def get_seating_plan(plan_id, db=None):
    def _find(database):
        if ObjectId is not None:
            try:
                query = {"_id": ObjectId(plan_id)}
            except Exception:
                return None
        else:
            query = {"_id": plan_id}
        return _serialize_doc(
            database[COLLECTION_PLANS].find_one(query)
        )

    return _wrap_errors("retrieve seating plan", lambda: _find(_resolve_db(db)))


def list_seating_plans(wedding_id, limit=50, db=None):
    def _find(database):
        cursor = (
            database[COLLECTION_PLANS]
            .find({"weddingId": wedding_id})
            .sort("createdAt", -1)
            .limit(limit)
        )
        return [_serialize_doc(doc) for doc in cursor]

    return _wrap_errors(
        "list seating plans", lambda: _find(_resolve_db(db))
    )


def get_latest_seating_plan(wedding_id, db=None):
    def _find(database):
        doc = (
            database[COLLECTION_PLANS]
            .find({"weddingId": wedding_id})
            .sort("createdAt", -1)
            .limit(1)
        )
        for item in doc:
            return _serialize_doc(item)
        return None

    return _wrap_errors(
        "retrieve seating plan", lambda: _find(_resolve_db(db))
    )


def get_latest_valid_seating_plan(wedding_id, db=None):
    """Return the most recent successful seating plan for a wedding.

    Failed or infeasible attempts are kept in history but never
    replace the last valid plan returned by this function.
    """
    def _find(database):
        doc = (
            database[COLLECTION_PLANS]
            .find({"weddingId": wedding_id, "status": "success"})
            .sort("createdAt", -1)
            .limit(1)
        )
        for item in doc:
            return _serialize_doc(item)
        return None

    return _wrap_errors(
        "retrieve seating plan", lambda: _find(_resolve_db(db))
    )


def delete_seating_plan(plan_id, db=None):
    def _delete(database):
        if ObjectId is not None:
            try:
                query = {"_id": ObjectId(plan_id)}
            except Exception:
                return False
        else:
            query = {"_id": plan_id}
        result = database[COLLECTION_PLANS].delete_one(query)
        return result.deleted_count > 0

    return _wrap_errors("delete seating plan", lambda: _delete(_resolve_db(db)))


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def persist_allocation(request, result, wedding_id=None,
                       wedding_details=None, db=None):
    """Store a full allocation snapshot for a wedding.

    Creates/updates the wedding record, replaces its guests and tables,
    and appends a seating plan document containing the allocation
    result (including unassigned guests and constraint violations for
    infeasible outcomes).

    Returns the weddingId.
    """
    database = _resolve_db(db)
    wid = wedding_id or str(uuid.uuid4())

    def _persist():
        ensure_indexes(database)
        now = _utcnow()

        # Never replace stored guests/tables when the request itself is
        # invalid (for example duplicate IDs): a failed insert could
        # otherwise leave the wedding's data wiped. Only the plan
        # attempt is recorded in that case.
        if result.status != "invalid_input":
            database[COLLECTION_WEDDINGS].update_one(
                {"weddingId": wid},
                {
                    "$set": {
                        "weddingId": wid,
                        "details": wedding_details or {},
                        "guestCount": len(request.guests),
                        "tableCount": len(request.tables),
                        "preferences": asdict(request.preferences),
                        "updatedAt": now,
                    },
                    "$setOnInsert": {"createdAt": now},
                },
                upsert=True,
            )

            database[COLLECTION_GUESTS].delete_many({"weddingId": wid})
            guest_docs = [
                {**asdict(guest), "weddingId": wid}
                for guest in request.guests
            ]
            if guest_docs:
                database[COLLECTION_GUESTS].insert_many(guest_docs)

            database[COLLECTION_TABLES].delete_many({"weddingId": wid})
            table_docs = [
                {**asdict(table), "weddingId": wid}
                for table in request.tables
            ]
            if table_docs:
                database[COLLECTION_TABLES].insert_many(table_docs)

        plan_doc = asdict(result)
        plan_doc["weddingId"] = wid
        plan_doc["preferences"] = asdict(request.preferences)
        plan_doc["createdAt"] = now
        database[COLLECTION_PLANS].insert_one(plan_doc)

        return wid

    return _wrap_errors("persist allocation", _persist)

"""MongoDB Atlas connectivity check.

This is an integration test: it is skipped during ordinary unit-test
runs unless pymongo, python-dotenv and MONGODB_URI are available.
Run it explicitly with:

    python -m unittest backend.tests.test_mongodb -v
"""

import os
import unittest

try:
    from dotenv import load_dotenv
    from pymongo import MongoClient

    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
    _DEPS_AVAILABLE = True
except ImportError:
    _DEPS_AVAILABLE = False

_MONGODB_URI = os.environ.get("MONGODB_URI")
_MONGODB_DATABASE = os.environ.get(
    "MONGODB_DATABASE", "Shaadi_seating_solver"
)


@unittest.skipUnless(
    _DEPS_AVAILABLE and _MONGODB_URI,
    "MongoDB integration test skipped: pymongo/python-dotenv or "
    "MONGODB_URI is not available",
)
class TestMongoDBConnection(unittest.TestCase):

    def test_mongodb_connection(self):
        client = MongoClient(
            _MONGODB_URI,
            serverSelectionTimeoutMS=5000
        )

        try:
            client.admin.command("ping")
            db = client[_MONGODB_DATABASE]

            print("MongoDB connected successfully!")
            print("Database:", db.name)

        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()

import os
from pymongo import MongoClient

_client = None

def get_database():
    global _client

    if _client is None:
        uri = os.environ["MONGODB_URI"]
        _client = MongoClient(
            uri,
            serverSelectionTimeoutMS=5000
        )

    database_name = os.environ.get(
        "MONGODB_DATABASE",
        "Shaadi_seating_solver"
    )

    return _client[database_name]
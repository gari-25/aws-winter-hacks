import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

def test_mongodb_connection():
    uri = os.environ.get("MONGODB_URI")
    database_name = os.environ.get(
        "MONGODB_DATABASE",
        "Shaadi_seating_solver"
    )

    if not uri:
        raise ValueError("MONGODB_URI is not configured")

    client = MongoClient(
        uri,
        serverSelectionTimeoutMS=5000
    )

    try:
        client.admin.command("ping")
        db = client[database_name]

        print("MongoDB connected successfully!")
        print("Database:", db.name)

    finally:
        client.close()


if __name__ == "__main__":
    test_mongodb_connection()

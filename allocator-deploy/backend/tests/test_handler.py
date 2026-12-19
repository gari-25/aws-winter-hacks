
import json
import unittest

from backend.allocator.handler import lambda_handler


class TestLambdaHandler(unittest.TestCase):

    def setUp(self):
        self.payload = {
            "guests": [
                {
                    "id": "G001",
                    "name": "Aarav",
                    "familyId": "F001",
                    "isElderly": True,
                    "wheelchairRequired": False,
                    "avoidDraft": True,
                    "mustSeparateFrom": []
                }
            ],
            "tables": [
                {
                    "id": "T01",
                    "capacity": 4,
                    "zone": "quiet",
                    "wheelchairSpaces": 1
                }
            ],
            "preferences": {
                "keepFamiliesTogether": True
            }
        }

    def test_direct_request(self):
        response = lambda_handler(self.payload, None)

        self.assertEqual(response["statusCode"], 200)

        result = json.loads(response["body"])

        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["assignments"]), 1)

    def test_api_gateway_request(self):
        event = {
            "body": json.dumps(self.payload)
        }

        response = lambda_handler(event, None)

        self.assertEqual(response["statusCode"], 200)

    def test_invalid_request(self):
        response = lambda_handler({"guests": []}, None)

        self.assertEqual(response["statusCode"], 400)

    def test_invalid_json(self):
        response = lambda_handler(
            {"body": "{invalid json"},
            None
        )

        self.assertEqual(response["statusCode"], 400)


if __name__ == "__main__":
    unittest.main()

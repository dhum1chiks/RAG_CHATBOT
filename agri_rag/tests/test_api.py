import os
os.environ["AGRI_RAG_API_KEY"] = "test-key"  # Set for tests

from fastapi.testclient import TestClient
from rag_api import app
import unittest

class TestAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.headers = {"Authorization": "Bearer test-key"}

    def test_health_check(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("status", data)

    def test_chat_endpoint(self):
        response = self.client.post("/api/chat", json={"text": "How to plant corn?"}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("content", data)

    def test_invalid_api_key(self):
        response = self.client.post("/api/chat", json={"text": "test"}, headers={"Authorization": "Bearer wrong"})
        self.assertEqual(response.status_code, 401)

if __name__ == "__main__":
    unittest.main()
import unittest
from fastapi.testclient import TestClient
from api import app
from semantic import semantic_retrieve

class AppTests(unittest.TestCase):
    def test_health(self):
        self.assertEqual(TestClient(app).get("/health").json(), {"status":"ok"})

    def test_rules(self):
        response = TestClient(app).post("/analyze", json={"log":"USB disconnect"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["baseline"]["findings"][0]["subsystem"], "usb")

    def test_bad_mode(self):
        self.assertEqual(TestClient(app).post("/analyze", json={"log":"x","mode":"bad"}).status_code,422)

    def test_limit(self):
        self.assertEqual(TestClient(app).post("/analyze", json={"log":"x"*24001}).status_code,422)

    def test_vector_search(self):
        def fake_embed(texts):
            return [[1.0,0.0] if "USB" in t else [0.0,1.0] for t in texts]
        self.assertEqual(semantic_retrieve("USB",1,fake_embed)[0]["id"],"usb-01")

"""Exercise the HTTP contract against a fresh scratch database."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import local
from app import app


class WebTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory(dir=local.BASE))
        self.enterContext(patch.object(local, "DB", Path(tmp) / "test.db"))
        self.client = self.enterContext(TestClient(app))

    def test_home(self):
        self.assertIn(app.title, self.client.get("/").text)
        self.assertEqual(self.client.get("/web/app.js").status_code, 200)

    def test_image_round_trip_and_cold_start(self):
        c = self.client
        for image in (1,2):
            self.assertEqual(c.get(f"/api/2/images/{image}").status_code, 404)
        raw = c.get("/api/1/images/1").content
        res = c.post("/api/1/images", data=dict(name="Cover",family="test"),
                     files={"file": ("cover.png",raw)})
        key = res.json()["id"]
        self.assertEqual(c.get(f"/api/1/images/{key}").content, raw)
        trial = c.post("/api/1/pairs",json=[key,1]).json()
        self.assertNotIn("forecast", trial)
        c.post(f"/api/1/pairs/{trial['id']}",json=dict(choice="A", teach=True))
        state = c.get("/api/1/gallery").json()
        self.assertEqual(state["reviews"][0]["forecast"], "warming up")
        c.delete(f"/api/1/images/{key}")
        self.assertEqual(c.get("/api/1/gallery").json()["lessons"], 0)

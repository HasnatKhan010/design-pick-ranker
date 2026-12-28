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

    def sheet(self):
        c = self.client
        for ids in ([1,2], [2,3], [1,3]):
            pair = c.post("/api/1/pairs",json=ids).json()
            c.post(f"/api/1/pairs/{pair['id']}",json=dict(choice="A",teach=True)).raise_for_status()
        sheet = c.post("/api/1/assessments").json()
        self.assertEqual({e["image"] for e in sheet},set(range(4,9)))
        return {e["image"]:e["code"] for e in sheet}

    def test_review_is_blind_scoped_and_separate(self):
        codes = self.sheet()
        c = self.client
        before = c.get("/api/1/gallery").json()
        order = [codes[r["id"]] for r in before["images"] if r["id"] in codes]
        path = "/api/1/assessments/return"
        for bad in (order[:-1],order[:-1]+order[:1],["z"*12]+order[1:]):
            self.assertEqual(c.post(path,json=bad).status_code,422)
        self.assertEqual(c.post(path.replace("/1/","/2/"),json=order).status_code,422)
        self.assertFalse(c.post(path,json=order[::-1]).json()["hit"])
        self.assertEqual(c.post(path,json=order).status_code,422)
        self.assertEqual(before,c.get("/api/1/gallery").json())
        self.assertEqual(len(c.get("/api/1/assessments").json()["results"]),1)

    def test_changed_membership_rejected_and_family_exposure_retained(self):
        codes = self.sheet()
        c = self.client
        raw = c.get("/api/1/images/1").content
        c.post("/api/1/images", data=dict(name="Sibling",family="00"),
               files={"file":("cover.png",raw)}).raise_for_status()
        for i in range(1,4):
            c.delete(f"/api/1/lessons/{i}").raise_for_status()
        self.assertEqual(c.get("/api/1/assessments").json()["available"],5)
        c.delete("/api/1/images/5").raise_for_status()
        self.assertEqual(c.post("/api/1/assessments/return",json=list(codes.values())).status_code,409)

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

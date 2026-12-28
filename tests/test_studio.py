import unittest
import random
import numpy as np
from fastapi import HTTPException

import studio
from vision import direction, compare, VERSION
from local import connect


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)
        studio.initialize(self.db)

    def test_side_order_is_logged_and_reversible(self):
        sides = []
        for i in range(12):
            pair = studio.present(self.db, 1, (1,2), random.Random(i))
            sides.append(pair["a"])
            choice = "A" if pair["a"] == 1 else "B"
            studio.choose(self.db, 1, pair["id"], choice, True)
        self.assertEqual(set(sides), {1,2})
        vectors = studio.vectors(self.db, 1)
        d = direction([vectors[1]-vectors[2]])
        self.assertEqual(compare(vectors[1], vectors[2], d), "A")
        self.assertEqual(compare(vectors[2], vectors[1], d), "B")
        self.assertEqual(compare(vectors[1], vectors[1], d), "defer")
        self.assertEqual(studio.gallery(self.db, 1)["lessons"], 12)

    def test_skip_tie_and_no_consent(self):
        for choice in ("skip","tie","A"):
            p = studio.present(self.db, 1)
            if choice != "A":
                with self.assertRaises(HTTPException):
                    studio.choose(self.db, 1, p["id"], choice, True)
            studio.choose(self.db, 1, p["id"], choice, False)
            with self.assertRaises(HTTPException):
                studio.choose(self.db, 1, p["id"], "A", True)
        self.assertEqual(studio.gallery(self.db, 1)["lessons"], 0)

    def test_removal_cascades_and_version_refreshes(self):
        p = studio.present(self.db, 1, (1,2))
        studio.choose(self.db, 1, p["id"], "A", True)
        self.db.execute("UPDATE feature SET version='legacy' WHERE asset=1")
        studio.vectors(self.db, 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM feature WHERE asset=1").fetchone()[0], 2)
        studio.remove(self.db, 1, 1)
        self.assertFalse(self.db.execute("SELECT * FROM feature WHERE asset=1").fetchone())
        self.assertEqual(studio.gallery(self.db, 1)["lessons"], 0)

    def test_withdrawal_is_scoped(self):
        second = studio.gallery(self.db, 2)
        before = studio.gallery(self.db, 1)["images"]
        pair = studio.present(self.db, 1)
        studio.choose(self.db, 1, pair["id"], "B", True)
        self.assertNotEqual(before, studio.gallery(self.db, 1)["images"])
        studio.withdraw(self.db, 1, pair["id"])
        self.assertEqual(before, studio.gallery(self.db, 1)["images"])
        self.assertEqual(second, studio.gallery(self.db, 2))

    def test_frozen_encoder_cache_and_switch(self):
        import layout
        before = studio.gallery(self.db, 2)
        r = studio.present(self.db, 1, (1,2))
        studio.choose(self.db, 1, r["id"], "A", True)
        original = studio.gallery(self.db, 1)
        state = studio.switch(self.db, 1, layout.VERSION)
        self.assertEqual(state["encoder"], layout.VERSION)
        self.assertEqual(state["margin"], .16)
        self.assertEqual(state["reviews"], original["reviews"])
        self.assertEqual(studio.gallery(self.db, 2), before)
        vectors = studio.vectors(self.db, 1)
        self.assertEqual(vectors[1].shape, (35,))
        self.assertTrue(np.isfinite(vectors[1]).all())
        self.assertEqual(studio.switch(self.db, 1, VERSION), original)
        self.assertEqual(self.db.execute("SELECT count(*) FROM feature WHERE asset=1").fetchone()[0],2)
        studio.remove(self.db, 1, 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM feature WHERE asset=1").fetchone()[0],0)
        with self.assertRaises(HTTPException):
            studio.switch(self.db, 1, "unknown")

    def test_invalid_inputs(self):
        with self.assertRaises(HTTPException):
            studio.present(self.db, 1, (1,10))
        with self.assertRaises(HTTPException):
            studio.add(self.db, 1, "Not an image", "Test", b"bad")

    def test_pending_close_pair_tie_leaves_scores_unchanged(self):
        raw = (studio.BASE / "samples" / "00-Forma.png").read_bytes()
        clone_a = studio.add(self.db, 1, "Forma Copy A", "00", raw)
        clone_b = studio.add(self.db, 1, "Forma Copy B", "00", raw)
        ids = [r["id"] for r in studio.gallery(self.db, 1)["images"] if r["id"] not in (clone_a, clone_b)]
        for i in range(3):
            pair = studio.present(self.db, 1, (ids[i], ids[i + 1]), random.Random(i))
            studio.choose(self.db, 1, pair["id"], "A", True)
        before = studio.gallery(self.db, 1)
        scores_before = {r["id"]: r["score"] for r in before["images"]}
        pending = [p for p in before["pending_pairs"] if {p["a"], p["b"]} == {clone_a, clone_b}]
        self.assertTrue(pending)
        tie_pair = studio.present(self.db, 1, (clone_a, clone_b))
        studio.choose(self.db, 1, tie_pair["id"], "tie", False)
        after = studio.gallery(self.db, 1)
        self.assertEqual(scores_before, {r["id"]: r["score"] for r in after["images"]})
        self.assertFalse([p for p in after["pending_pairs"] if {p["a"], p["b"]} == {clone_a, clone_b}])

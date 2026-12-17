"""Boundary cases for Timestamp review."""
import unittest
import portal


class DecisionTests(unittest.TestCase):
    def test_empty_snapshot(self):
        self.assertEqual(list(portal.decision_rows([])), [])

    def test_boundary_and_render(self):
        rows = [dict(delivery="A", event_id=i, event_time=t) for i,t in enumerate(["bad","2026-12-14T12:00:00Z","2026-12-15T13:00:00Z","2026-12-14T11:59:59Z"])]
        result = list(portal.decision_rows(rows))
        self.assertEqual([r["state"] for r in result], ["Invalid","Fresh","Future","Stale"])
        app = portal.project("Test", "", "#000", "fixture", {
            "deliveries": portal.page("Source", "", rows=rows)})
        portal.add_analysis(app)
        self.assertIn("Timestamp review", portal.render(app, {"page":"analysis"}))


if __name__ == "__main__":
    unittest.main()

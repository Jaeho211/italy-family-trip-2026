import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from trip_app import build_data
from render_documents import build_documents

class BuildDataTest(unittest.TestCase):
    def test_trip(self):
        data = build_data(ROOT)
        self.assertEqual(len(data["days"]), 11)
        self.assertEqual(data["days"][0]["date"], "2026-12-23")
        self.assertEqual(data["days"][-1]["date"], "2027-01-02")
        ids = {p["properties"]["sort"] for p in data["places"]}
        for day in data["days"]:
            self.assertTrue(day["steps"])
            for step in day["steps"]:
                self.assertTrue(set(step["places"]) <= ids)

    def test_arrival_day_map(self):
        data = build_data(ROOT)
        day = next(d for d in data["days"] if d["date"] == "2026-12-23")
        self.assertEqual(day["places"], [3, 4])
        self.assertEqual([pid for step in day["steps"] for pid in step["places"]], [3, 4, 5])
        self.assertEqual(day["lodging"], 5)

    def test_documents(self):
        docs = build_documents(ROOT)
        self.assertIn('id="day-1225"', docs["itinerary"]["html"])
        self.assertIn('href="#/docs/itinerary/day-1225"', docs["itinerary"]["html"])
        self.assertIn("☑", docs["checklist"]["html"])
        self.assertIn("☐", docs["checklist"]["html"])
        self.assertNotIn("research", docs)
        self.assertTrue(all(d["html"] for d in docs.values()))

    def test_generated_data(self):
        public = ROOT / "web/public/data"
        if not (public / "trip-data.json").exists():
            self.skipTest("Run prepare_preview.py first")
        self.assertEqual(json.loads((public / "trip-data.json").read_text(encoding="utf-8")), build_data(ROOT))
        self.assertEqual(json.loads((public / "documents.json").read_text(encoding="utf-8")), build_documents(ROOT))

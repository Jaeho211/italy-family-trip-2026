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

    def test_place_introductions(self):
        data = build_data(ROOT)
        places = {p['properties']['sort']: p['properties'] for p in data['places']}
        for place in places.values():
            intro = place.get('description', '').strip()
            self.assertTrue(intro, place['name'])
            self.assertLessEqual(len(intro), 120, place['name'])
        for day in data['days']:
            for step in day['steps']:
                for pid in step['places']:
                    self.assertTrue(places[pid]['description'])
        self.assertIn('쇼핑 아케이드', places[150]['description'])

    def test_day_reminders(self):
        days = build_data(ROOT)["days"]
        self.assertEqual(sum(len(day["reminders"]) for day in days), 15)
        self.assertEqual(next(day for day in days if day["date"] == "2026-12-26")["reminders"], [])
        self.assertTrue(all(len(day["reminders"]) <= 3 for day in days))

    def test_meal_recommendations(self):
        data = build_data(ROOT)
        meals = {m['id']: m for m in data['meals']}
        refs = [(s['mealId'], d['date']) for d in data['days'] for s in d['steps'] if 'mealId' in s]
        self.assertEqual(len(meals), 13)
        self.assertEqual(len(refs), len(meals))
        self.assertEqual({mid for mid, _ in refs}, set(meals))
        for mid, date in refs:
            self.assertEqual(meals[mid]['date'], date)
            self.assertNotEqual(date, '2026-12-25')
            self.assertTrue(2 <= len(meals[mid]['candidates']) <= 5)
        self.assertEqual(meals['1224-lunch']['city'], 'rome')
        self.assertEqual(meals['1224-lunch']['anchor'], 4)
        self.assertEqual(meals['1224-lunch']['candidates'][0]['id'], 'mercato')
        self.assertEqual(len(meals['1230-lunch']['candidates']), 2)
        self.assertIn('예약 없음', meals['1231-dinner']['context'])

    def test_meal_photo_registry(self):
        data = build_data(ROOT)
        registry = json.loads((ROOT / 'web/src/meal-photos.json').read_text(encoding='utf-8'))
        photos, assignments = registry['photos'], registry['restaurants']
        ids = {r['id'] for m in data['meals'] for r in m['candidates']}
        self.assertTrue(set(assignments) <= ids)
        self.assertTrue(set(registry.get('galleries', {})) <= ids)
        self.assertTrue(all(url.startswith('https://') for url in registry.get('galleries', {}).values()))
        self.assertEqual(set(assignments.values()), set(photos))
        public = registry.get('publicPhotos', {})
        self.assertTrue(set(public) <= ids)
        self.assertFalse(set(public) & set(assignments))
        self.assertEqual(set(public) | set(assignments), ids)
        self.assertEqual(len(public) + len(assignments), 30)
        self.assertEqual(len({p['imageUrl'] for p in public.values()}), len(public))
        for photo in public.values():
            self.assertEqual(photo['rights'], 'unverified')
            self.assertTrue(photo['imageUrl'].startswith('https://'))
            self.assertTrue(photo['source'].startswith('https://'))
            self.assertTrue(photo['caption'] and photo['publisher'])
        for photo in photos.values():
            self.assertEqual(photo['kind'], 'restaurant')
            self.assertTrue(photo['author'] and photo['license'] and photo['caption'])
            self.assertTrue(photo['source'].startswith('https://commons.wikimedia.org/wiki/File:'))
        for key, photo in photos.items():
            if photo['kind'] == 'restaurant':
                self.assertEqual(list(assignments.values()).count(key), 1)
        self.assertEqual(photos[assignments['sorbillo']]['kind'], 'restaurant')
        self.assertEqual(photos[assignments['michele']]['kind'], 'restaurant')

    def test_arrival_guide(self):
        day = build_data(ROOT)["days"][0]
        html = day["details"]
        for fragment in ('arrival-guide', 'arrival-metrics', 'arrival-sign',
                         'arrival-phrase', 'arrival-ticket', 'arrival-board',
                         'arrival-times', 'arrival-fallback', '€28', 'Roma Termini'):
            self.assertIn(fragment, html)
        self.assertEqual(html.count('class="arrival-step"'), 5)
        for fragment in ('매표소가 닫혔다면', '자동발매기', '22:12', 'arrival-form', '디지털 승차권'):
            self.assertNotIn(fragment, html)
        self.assertIn('open=', html)
        self.assertIn('arrival-guide', build_documents(ROOT)["itinerary"]["html"])

    def test_rome_morning_walk(self):
        data = build_data(ROOT)
        day = next(d for d in data["days"] if d["date"] == "2026-12-24")
        self.assertEqual(day["steps"][0]["places"], [8, 9])
        self.assertEqual(day["steps"][1]["places"], [11])
        self.assertTrue(all(s["priority"] == "optional" for s in day["steps"][:2]))
        self.assertTrue({8, 9, 11} <= set(day["places"]))
        self.assertEqual(day["steps"][2]["mealId"], "1224-lunch")
        self.assertIn("11:00", day["steps"][2]["text"])
        self.assertIn("14:00 Frecciarossa 9527", day["steps"][4]["text"])
        self.assertIn("긴 코스 도보 길찾기", day["details"])
        self.assertEqual({w["properties"]["id"] for w in data["walks"] if w["properties"]["date"] == day["date"]}, {"A", "A-gallery", "B", "C"})

    def test_naples_metro_plan(self):
        days = {d['date']: d for d in build_data(ROOT)['days']}
        for date in ('2026-12-25', '2026-12-26', '2026-12-27'):
            self.assertIn('Linea 2', ' '.join(s['text'] for s in days[date]['steps']))
            self.assertNotIn('택시', ' '.join(s['text'] for s in days[date]['steps']))
        self.assertIn('Piazza Amedeo', days['2026-12-25']['steps'][0]['text'])
        self.assertIn('08:00 Noleggiare', days['2026-12-25']['steps'][2]['text'])
        self.assertIn('07:18', days['2026-12-25']['steps'][0]['text'])
        self.assertIn('07:35', days['2026-12-25']['steps'][0]['text'])
        self.assertNotIn('recheck', [s['kind'] for s in days['2026-12-25']['statuses']])
        self.assertIn('Napoli Garibaldi', days['2026-12-27']['steps'][1]['text'])
        self.assertIn('Linea 2', days['2026-12-28']['steps'][0]['text'])
        self.assertNotIn('택시', days['2026-12-28']['steps'][0]['text'])

    def test_amalfi_navigation(self):
        day = next(d for d in build_data(ROOT)['days'] if d['date'] == '2026-12-25')
        nav = {step['places'][0]: step['nav'] for step in day['steps'] if 'nav' in step and step['places']}
        order = [pid for step in day['steps'] for pid in step['places'] if pid in (180, 190, 200, 205)]
        self.assertEqual(order, [180, 200, 190, 205])
        self.assertEqual(day['placePriorities']['205'], 'optional')
        self.assertEqual(day['placePriorities']['200'], 'main')
        self.assertEqual([n['label'] for n in nav[180]], ['내비: Parcheggio Mandara', '대안: Parcheggio Russo', '도로 통제 시: Vietri 경유 아말피'])
        self.assertIn('Parcheggio+Luna+Rossa+Amalfi&travelmode', nav[190][0]['url'])
        self.assertIn('Achille+Lauro', nav[205][0]['url'])
        returns = [n['url'] for step in day['steps'] if not step['places'] for n in step.get('nav', [])]
        self.assertIn('waypoints=Vietri+sul+Mare', returns[0])
        self.assertNotIn('waypoints', returns[1])
        for step in day['steps']:
            self.assertNotIn('내비:', step['text'])
        self.assertIn('Binario Calmo', day['steps'][1]['text'])
        self.assertIn('렌터카 사무실 찾기·내비 목적지', day['details'])
        self.assertIn('class="step-nav"', build_documents(ROOT)['itinerary']['html'])

    def test_pompeii_day_cover(self):
        data = build_data(ROOT)
        day = next(d for d in data["days"] if d["date"] == "2026-12-27")
        covers = json.loads((ROOT / 'web/src/day-photos.json').read_text(encoding='utf-8'))
        places = json.loads((ROOT / 'web/src/place-photos.json').read_text(encoding='utf-8'))
        self.assertEqual(set(covers), {d['date'] for d in data['days']})
        cover = covers[day['date']]
        self.assertEqual(cover['placeId'], 110)
        self.assertEqual(cover['file'], 'pompeii-forum')
        self.assertTrue(any(110 in step['places'] for step in day['steps']))
        self.assertEqual(places['110']['file'], 'pompeii')
        self.assertNotEqual(cover['file'], places['110']['file'])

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
        self.assertNotIn("☑", docs["checklist"]["html"])
        self.assertEqual(docs["checklist"]["html"].count("☐"), 12)
        self.assertNotIn("research", docs)
        self.assertTrue(all(d["html"] for d in docs.values()))

    def test_generated_data(self):
        public = ROOT / "web/public/data"
        if not (public / "trip-data.json").exists():
            self.skipTest("Run prepare_preview.py first")
        self.assertEqual(json.loads((public / "trip-data.json").read_text(encoding="utf-8")), build_data(ROOT))
        self.assertEqual(json.loads((public / "documents.json").read_text(encoding="utf-8")), build_documents(ROOT))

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
        self.assertEqual(sum(len(day["reminders"]) for day in days), 6)
        self.assertTrue(all(len(day["reminders"]) <= 3 for day in days))

    def test_meal_recommendations(self):
        data = build_data(ROOT)
        meals = {m['id']: m for m in data['meals']}
        refs = [(s['mealId'], d['date']) for d in data['days'] for s in d['steps'] if 'mealId' in s]
        self.assertEqual(len(meals), 4)
        self.assertEqual(len(refs), len(meals))
        self.assertEqual({mid for mid, _ in refs}, set(meals))
        for mid, date in refs:
            self.assertEqual(meals[mid]['date'], date)
            self.assertNotIn(date, {d['date'] for d in data['days'] if d['done']})
            self.assertTrue(2 <= len(meals[mid]['candidates']) <= 5)
        self.assertNotIn('1230-lunch', meals)
        self.assertIn('예약 없음', meals['1231-dinner']['context'])

    def test_independent_restaurant_catalog(self):
        data = build_data(ROOT)
        source = json.loads((ROOT / 'docs/assets/journey/meals.json').read_text(encoding='utf-8'))
        rows = data['restaurantRecommendations']
        ids = {r['id'] for r in rows}
        self.assertEqual(len(rows), len(ids))
        self.assertEqual(ids, set(source['restaurants']) | set(source['additionalRestaurants']))
        self.assertEqual({r['city'] for r in rows}, {'rome', 'naples', 'civita', 'pompeii'})
        self.assertTrue(all(r['area'] and r['categories'] and r['source'].startswith('https://') for r in rows))
        by_id = {r['id']: r for r in rows}
        self.assertEqual(by_id['sorbillo']['checked'], source['checked'])
        self.assertEqual(by_id['igio-trastevere']['checked'], '2026-12-28')
        self.assertIn('한식', by_id['igio-trastevere']['categories'])
        self.assertIn('햄버거', by_id['camillo-navona']['categories'])
        active_ids = {r['id'] for meal in data['meals'] for r in meal['candidates']}
        self.assertFalse(active_ids & set(source['additionalRestaurants']))
        self.assertIn('sorbillo', ids - active_ids)  # Completed-day candidates stay independently searchable.

    def test_meal_photo_registry(self):
        registry = json.loads((ROOT / 'web/src/meal-photos.json').read_text(encoding='utf-8'))
        photos, assignments = registry['photos'], registry['restaurants']
        ids = set(json.loads((ROOT / 'docs/assets/journey/meals.json').read_text(encoding='utf-8'))['restaurants'])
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

    def test_visited_days(self):
        """Visited days hold a record only: no reminders, suggestions or navigation."""
        data = build_data(ROOT)
        states = [d['done'] for d in data['days']]
        self.assertEqual(states, sorted(states, reverse=True))  # Recorded in order, never ahead of the trip.
        self.assertEqual(states, [True] * 7 + [False] * 4)
        done = [d for d in data['days'] if d['done']]
        dates = {d['date'] for d in done}
        self.assertFalse([w for w in data['walks'] if w['properties']['date'] in dates])
        for day in done:
            self.assertEqual([s['kind'] for s in day['statuses']], ['done'])
            self.assertEqual(day['reminders'], [])
            for step in day['steps']:
                self.assertEqual(step['priority'], 'main')
                self.assertNotIn('nav', step)
                self.assertNotIn('mealId', step)
                self.assertRegex(step['text'], r'^\d{2}:\d0')  # Times are rounded to ten minutes.
            visited = {pid for step in day['steps'] for pid in step['places']}
            self.assertEqual(set(day['places']) - visited, set())
            self.assertNotIn('optional', day['placePriorities'].values())

    def test_visited_places(self):
        days = {d['date']: d for d in build_data(ROOT)['days']}
        visited = lambda date: [pid for step in days[date]['steps'] for pid in step['places']]
        order = [pid for pid in visited('2026-12-25') if pid in (180, 185, 190, 191, 200, 205, 206)]
        self.assertEqual(order, [180, 185, 190, 191, 206, 205])
        self.assertIn(175, visited('2026-12-26'))
        self.assertFalse({130, 170} & set(visited('2026-12-26')))
        text = {date: ' '.join(s['text'] for s in day['steps']) for date, day in days.items()}
        self.assertIn('Eataly', text['2026-12-24'])
        self.assertIn('Gran Caffè', text['2026-12-25'])
        self.assertIn('Fauno Bar', text['2026-12-25'])
        self.assertIn('Gino Sorbillo', text['2026-12-26'])
        self.assertIn('Café Bistrot Mandara', text['2026-12-26'])
        self.assertIn('Antica Osteria Da Tonino dal 1880', text['2026-12-26'])

    def test_rome_arrival_visited_day(self):
        day = next(d for d in build_data(ROOT)['days'] if d['date'] == '2026-12-28')
        text = ' '.join(s['text'] for s in day['steps'])
        self.assertTrue(day['done'])
        for phrase in ('09:40', '10:10~10:20 지하철 2호선(Linea 2)', '10:40~12:00 고속열차',
                       '12:10~12:30 택시', 'Tora Sushi', '산티냐치오 성당', '판테온', 'Il Corallo', '18:40 숙소'):
            self.assertIn(phrase, text)
        self.assertTrue({4, 28, 29, 30, 32, 90, 92} == set(day['places']))
        self.assertNotIn(31, day['places'])
        self.assertNotIn(40, day['places'])

    def test_vatican_visited_day(self):
        data = build_data(ROOT)
        day = next(d for d in data["days"] if d["date"] == "2026-12-29")
        text = ' '.join(s['text'] for s in day['steps'])
        self.assertTrue(day['done'])
        for phrase in ('08:30~08:40 택시', '09:00 바티칸 투어', '09:10~16:20', '시스티나 성당',
                       '쿠폴라', '16:20~17:20 Osteria Faruso', '산탄젤로성(성천사성) 옆',
                       '17:50', '20:00 엄마와 딸', '아빠와 아들은 숙소에서 쉬었어요'):
            self.assertIn(phrase, text)
        self.assertEqual(set(day['places']), {10, 13, 20, 21, 24, 25})
        self.assertFalse(any(s.get('nav') or s.get('mealId') for s in day['steps']))
        place = next(p for p in data["places"] if p["properties"]["sort"] == 13)
        self.assertIn("12/29 08:40", place["properties"]["dates"][0])

    def test_civita_parking_and_entry(self):
        day = next(d for d in build_data(ROOT)['days'] if d['date'] == '2026-12-30')
        self.assertFalse(day['done'])
        self.assertEqual(set(day['places']), {67, 68, 69, 70, 75, 79, 80})
        steps = {pid: step for step in day['steps'] for pid in step['places']}
        self.assertIn('Alberto Ricci', steps[67]['text'])
        self.assertIn('Battaglini', steps[68]['text'])
        self.assertEqual(steps[68]['priority'], 'optional')
        self.assertIn('Mercatello', steps[69]['text'])
        self.assertTrue(all(steps[pid].get('nav') for pid in (67, 68, 69)))
        self.assertEqual(steps[80]['places'], [80])
        self.assertTrue(any('점심 식사 완료' in s['text'] for s in day['steps']))
        self.assertFalse(any(s.get('mealId') == '1230-lunch' for s in day['steps']))
        self.assertIn('Largo Fratelli Mariottini', steps[75]['text'])
        self.assertIn('볼세나 호수', steps[75]['text'])
        self.assertIn('Parcheggio+Largo+Fratelli+Mariottini+Bolsena', steps[75]['nav'][0]['url'])
        self.assertLess(day['steps'].index(steps[75]), day['steps'].index(steps[79]))
        self.assertIn('Campo della Fiera', steps[79]['text'])
        self.assertIn('Parcheggio+Campo+della+Fiera+Orvieto', steps[79]['nav'][0]['url'])
        text = ' '.join(s['text'] for s in day['steps'])
        for phrase in ('엘리베이터는 교체 공사로 중단', 'Piazza Ranieri', 'Via della Segheria', '02:00', '19:00 폐관', '16:30 로마로 출발'):
            self.assertIn(phrase, text)

    def test_pompeii_visited_day(self):
        day = next(d for d in build_data(ROOT)['days'] if d['date'] == '2026-12-27')
        text = ' '.join(s['text'] for s in day['steps'])
        self.assertTrue(day['done'])
        for phrase in ('08:40 가이드 차량', '09:10~11:40', '11:40~13:20 가이드 차량', '13:20~15:00 Scicchitano', '산카를로 극장', '카스텔 델로보', 'NAPOLI 사인', '19:30 전후 Pizza 3.0 Ciro Cascella'):
            self.assertIn(phrase, text)
        self.assertEqual(set(day['places']), {110, 149, 152, 170})
        self.assertFalse(any(s.get('nav') for s in day['steps']))
        self.assertFalse({90, 92, 172} & set(day['places']))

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
        checklist = (ROOT / 'docs/checklist.md').read_text(encoding='utf-8')
        self.assertEqual(docs["checklist"]["html"].count("☐"), checklist.count('- [ ] '))
        self.assertNotIn("research", docs)
        self.assertTrue(all(d["html"] for d in docs.values()))

    def test_generated_data(self):
        public = ROOT / "web/public/data"
        if not (public / "trip-data.json").exists():
            self.skipTest("Run prepare_preview.py first")
        self.assertEqual(json.loads((public / "trip-data.json").read_text(encoding="utf-8")), build_data(ROOT))
        self.assertEqual(json.loads((public / "documents.json").read_text(encoding="utf-8")), build_documents(ROOT))

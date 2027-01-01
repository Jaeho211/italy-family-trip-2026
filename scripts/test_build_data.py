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

    def test_final_rome_plan(self):
        days = {d['date']: d for d in build_data(ROOT)['days']}
        eve, newyear, departure = [days[d] for d in ('2026-12-31', '2027-01-01', '2027-01-02')]
        self.assertIn('판테온에서 카운트다운', ' '.join(eve['items']))
        self.assertNotIn('예정', ' '.join(eve['items']))
        self.assertEqual(eve['steps'][-1]['places'], [30])
        self.assertNotIn(40, eve['places'])
        self.assertEqual({41, 42, 44, 46, 47, 48, 210, 220, 240, 250, 251, 252}, set(newyear['places']))
        self.assertFalse({42, 44, 46, 62, 64} & set(eve['places']))
        self.assertFalse({60, 62, 64} & set(newyear['places']))
        self.assertTrue({50, 51, 60, 61, 65} <= set(eve['places']))
        trevi = next(i for i, step in enumerate(eve['steps']) if 50 in step['places'])
        church = next(i for i, step in enumerate(eve['steps']) if 51 in step['places'])
        self.assertEqual(church, trevi + 1)
        self.assertIn('내부를 관람', eve['steps'][church]['text'])
        spanish_steps = next(i for i, step in enumerate(eve['steps']) if 60 in step['places'])
        monti = next(i for i, step in enumerate(eve['steps']) if 61 in step['places'])
        self.assertEqual(monti, spanish_steps + 1)
        self.assertIn('내부를 관람', eve['steps'][monti]['text'])
        self.assertTrue(eve['done'])
        for phrase in ("Molly's Garden", 'Legami', '보르게세 공원', '자전거 반납', 'Trentaquattro Roma'):
            self.assertIn(phrase, ' '.join(eve['items']))
        self.assertFalse(any('mealId' in step for step in eve['steps']))
        self.assertTrue(newyear['done'])
        self.assertNotIn(230, {pid for step in newyear['steps'] for pid in step['places']})
        self.assertEqual(newyear['placePriorities']['220'], 'main')
        self.assertFalse(any('mealId' in step for step in newyear['steps']))
        self.assertIn((250, 'bus'), [(s['place'], s['move']) for s in newyear['track']])
        for phrase in ('캄포 데 피오리', '산타 마리아 성당', 'Tonnarello', '파올라 분수', '산 판크라치오', '자니콜로 전망대', '캄피돌리오', '비토리아노', '포로 로마노', '트라야누스 시장', '포리 임페리알리', '콜로세움 외부', 'Pizza Forum'):
            self.assertIn(phrase, ' '.join(newyear['items']))
        self.assertNotIn(260, departure['places'])
        self.assertNotIn('박물관', departure['subtitle'])
        for phrase in ('16:00~17:00', 'FAO Schwarz', 'Borri Books', 'Terrazza Termini'):
            self.assertIn(phrase, ' '.join(departure['items']))
        self.assertFalse(any('DONTS' in step['text'] for step in newyear['steps']))
        self.assertEqual([n['url'] for step in newyear['steps'] for n in step.get('nav', [])], ['https://maps.app.goo.gl/m9jtpeidD7rxZk8v8?g_st=ac', 'https://maps.app.goo.gl/L8BnNxw846Kj8iJr6'])
        concert = next(step for step in newyear['steps'] if 41 in step['places'])
        self.assertIn('19:00', concert['text'])
        self.assertNotIn('한국어로 읽기', concert['text'])  # Shown as a button instead.
        self.assertEqual(concert['doc'], {'label': '음악회 해설 한국어로 읽기', 'slug': 'concert-0101'})
        # The ruins are now the planned morning visit, weather permitting.
        ruins = next(step for step in departure['steps'] if {220, 230} <= set(step['places']))
        self.assertEqual(ruins['priority'], 'main')
        self.assertIn('11:40~13:00', ruins['text'])
        self.assertIn('Arco di Tito', ruins['text'])
        self.assertIn('Clivus Palatinus', ruins['text'])
        self.assertIn('재입장할 수 없어요', ruins['text'])
        guide = json.loads((ROOT / 'web/src/forum-guide.json').read_text(encoding='utf-8'))
        self.assertEqual([stop['file'] for stop in guide], ['titus-east', 'palatine-stadium', 'forum-palatine-view', 'forum-arch'])
        self.assertTrue(all(stop['author'] and stop['licenseUrl'].startswith('https://creativecommons.org/') for stop in guide))
        self.assertEqual(ruins['nav'][0]['url'], 'https://www.google.com/maps/search/?api=1&query=Ingresso+Foro+Romano+Arco+di+Tito+Roma')
        self.assertTrue(any('Laurentina' in step['text'] for step in departure['steps']))
        colosseum = next(step for step in departure['steps'] if 210 in step['places'])
        self.assertIn('Sperone Valadier', colosseum['text'])
        self.assertEqual(colosseum['nav'][0]['url'], 'https://www.google.com/maps/search/?api=1&query=Ingresso+Colosseo+Sperone+Valadier+Roma')
        self.assertEqual({departure['placePriorities'][pid] for pid in ('220', '230')}, {'main'})
        self.assertIn(210, departure['places'])
        self.assertTrue(any('14:15' in step['text'] and 210 in step['places']
                            for step in departure['steps']))
        self.assertIn('운영·예약 및 비 예보', departure['details'])
        self.assertTrue(any('KiPoint 짐보관 예약 완료' in status['text'] and status['kind'] == 'confirmed' for status in departure['statuses']))
        for phrase in ('11:00 역 안 KiPoint', '저녁 식사', '18:30까지 짐 수령', '18:50 전후', '19:22 전후'):
            self.assertIn(phrase, ' '.join(departure['items']))
        self.assertTrue({3, 4} <= set(departure['places']))
        self.assertTrue(any('Leonardo Express' in step['text'] and {3, 4} <= set(step['places'])
                            for step in departure['steps']))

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
        self.assertEqual(sum(len(day["reminders"]) for day in days), 3)
        self.assertTrue(all(len(day["reminders"]) <= 3 for day in days))

    def test_meal_recommendations(self):
        data = build_data(ROOT)
        meals = {m['id']: m for m in data['meals']}
        refs = [(s['mealId'], d['date']) for d in data['days'] for s in d['steps'] if 'mealId' in s]
        self.assertEqual(len(meals), 1)
        self.assertEqual(len(refs), len(meals))
        self.assertEqual({mid for mid, _ in refs}, set(meals))
        for mid, date in refs:
            self.assertEqual(meals[mid]['date'], date)
            self.assertNotIn(date, {d['date'] for d in data['days'] if d['done']})
            self.assertTrue(2 <= len(meals[mid]['candidates']) <= 5)
        self.assertNotIn('1230-lunch', meals)
        self.assertFalse({'1231-lunch', '1231-dinner'} & set(meals))
        self.assertEqual(meals['0102-lunch']['time'], '13:00~13:35')
        self.assertEqual([r['id'] for r in meals['0102-lunch']['candidates']], ['fuorinorma', 'la-fraschetta-der-panino'])
        self.assertNotIn('0101-dinner', meals)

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
        self.assertIn('햄버거', by_id['donts-trastevere']['categories'])
        self.assertEqual(by_id['donts-trastevere']['checked'], '2026-12-31')
        active_ids = {r['id'] for meal in data['meals'] for r in meal['candidates']}
        self.assertEqual(active_ids & set(source['additionalRestaurants']), {'fuorinorma', 'la-fraschetta-der-panino'})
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
        """Visited days hold a record only; incomplete days can remain unconfirmed."""
        data = build_data(ROOT)
        states = [d['done'] for d in data['days']]
        self.assertEqual(states, [True] * 10 + [False])
        done = [d for d in data['days'] if d['done']]
        dates = {d['date'] for d in done}
        self.assertFalse([w for w in data['walks'] if w['properties']['date'] in dates])
        for day in done:
            self.assertEqual(day['details'], '')  # No comparison with the previous plan.
            self.assertEqual([s['kind'] for s in day['statuses']], ['done'])
            self.assertEqual(day['reminders'], [])
            for step in day['steps']:
                self.assertEqual(step['priority'], 'main')
                self.assertNotIn('mealId', step)
                if day['date'] in ('2026-12-31', '2027-01-01'):
                    # Confirmed restaurant map links are part of the record, not navigation plans.
                    for link in step.get('nav', []):
                        self.assertIn(link['url'], ('https://maps.app.goo.gl/m9jtpeidD7rxZk8v8?g_st=ac', 'https://maps.app.goo.gl/L8BnNxw846Kj8iJr6',
                                                    'https://www.google.com/maps/search/?api=1&query=Trentaquattro+Roma+Navona+Via+della+Pace+26'))
                else:
                    self.assertNotIn('nav', step)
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

    def test_visited_track(self):
        """Recorded days join their stops in order; planned days have no route."""
        days = {d['date']: d for d in build_data(ROOT)['days']}
        for day in days.values():
            self.assertEqual(bool(day['track']), day['done'])
            for before, stop in zip(day['track'], day['track'][1:]):
                self.assertNotEqual(before['place'], stop['place'])
                self.assertTrue(stop['move'])
        route = lambda date: [(s['place'], s['move']) for s in days[date]['track']]
        self.assertEqual(route('2026-12-23'), [(3, None), (4, 'train'), (5, 'walk')])
        # Starts at the previous night's lodging and returns to that night's.
        self.assertEqual(route('2026-12-25')[:4], [(6, None), (90, 'walk'), (92, 'metro'), (180, 'car')])
        self.assertEqual(route('2026-12-26')[-1], (6, 'walk'))
        self.assertIn((146, 'funicular'), route('2026-12-26'))
        self.assertIn((4, 'train'), route('2026-12-28'))
        self.assertIn((79, 'bus'), route('2026-12-30'))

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

    def test_civita_orvieto_visited_day(self):
        data = build_data(ROOT)
        day = next(d for d in data['days'] if d['date'] == '2026-12-30')
        self.assertTrue(day['done'])
        self.assertEqual(set(day['places']), {4, 33, 40, 67, 70, 75, 79, 80, 81})
        text = ' '.join(s['text'] for s in day['steps'])
        for phrase in ('07:50~08:50', '09:20~11:00', '알베르토 리치', 'Il Pozzo dei Desideri',
                       '볼세나 호수', 'Campo della Fiera', '오르비에토 두오모', '성 패트릭 우물',
                       'A번 시내버스', '렌터카를 정상 반납', '19:40~20:30 한식당 가인(Gainn)', '나보나 광장', '폼피(Pompi)에서 젤라또', '21:30쯤 숙소'):
            self.assertIn(phrase, text)
        self.assertFalse(any(s.get('nav') or s.get('mealId') for s in day['steps']))
        steps = {pid: step for step in day['steps'] for pid in step['places']}
        self.assertLess(day['steps'].index(steps[70]), day['steps'].index(steps[75]))
        self.assertLess(day['steps'].index(steps[75]), day['steps'].index(steps[81]))
        self.assertEqual(steps[81]['places'], [80, 81])
        places = {p['properties']['sort']: p['properties'] for p in data['places']}
        self.assertIn('내부 관람 완료', places[81]['dates'][0])
        self.assertNotIn(68, places)
        self.assertNotIn(69, places)
        self.assertIn('실제 정차 장소', places[75]['note'])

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
        self.assertNotIn('계획과 달라진 점', docs["itinerary"]["html"])
        self.assertNotIn('건너뛴 곳과 바뀐 점', docs["itinerary"]["html"])
        self.assertIn('href="#/docs/concert-0101"', docs["itinerary"]["html"])
        concert = docs["concert-0101"]["html"]
        for anchor in ('brahms', 'saint-saens', 'mozart', 'bach', 'conductor', 'ponchielli'):
            self.assertIn(f'id="{anchor}"', concert)
            self.assertIn(f'href="#/docs/concert-0101/{anchor}"', concert)
        self.assertIn('href="#/docs/itinerary/day-0101"', concert)
        self.assertIn('AI로 번역', concert)
        self.assertEqual(concert.count('class="listen-button"'), 5)
        self.assertEqual(concert.count('href="https://www.youtube.com/watch?v='), 5)
        self.assertEqual(concert.count('youtube.com'), concert.count('유튜브에서 듣기'))
        # Every public document must be reachable through the React hash route.
        app = (ROOT / 'web/src/App.tsx').read_text(encoding='utf-8')
        self.assertIn(r'/^#\/docs\/([a-z0-9-]+)(?:', app)
        for slug in docs:
            self.assertRegex(slug, r'^[a-z0-9-]+$')
        self.assertTrue(all(d["html"] for d in docs.values()))

    def test_generated_data(self):
        public = ROOT / "web/public/data"
        if not (public / "trip-data.json").exists():
            self.skipTest("Run prepare_preview.py first")
        self.assertEqual(json.loads((public / "trip-data.json").read_text(encoding="utf-8")), build_data(ROOT))
        self.assertEqual(json.loads((public / "documents.json").read_text(encoding="utf-8")), build_documents(ROOT))

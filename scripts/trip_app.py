"""Build the traveller UI from the authoritative itinerary and place data."""
import json
import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path

from render_documents import DOCUMENTS


class Element:
    def __init__(self, tag='', attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    def text(self):
        return ''.join(c.text() if isinstance(c, Element) else c for c in self.children).strip()

    def find(self, tag=None, cls=None):
        result = []
        for child in self.children:
            if isinstance(child, Element):
                if (tag is None or child.tag == tag) and (cls is None or cls in child.attrs.get('class', '').split()):
                    result.append(child)
                result.extend(child.find(tag, cls))
        return result

    def html(self):
        attrs = ''.join(f' {k}="{escape(v or "", quote=True)}"' for k, v in self.attrs.items())
        content = ''.join(c.html() if isinstance(c, Element) else escape(c) for c in self.children)
        return f'<{self.tag}{attrs}>{content}</{self.tag}>'


class Tree(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.root = Element()
        self.stack = [self.root]
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        el = Element(tag, attrs)
        self.stack[-1].children.append(el)
        if tag not in {'br', 'hr', 'img', 'input', 'meta', 'link'}:
            self.stack.append(el)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, text):
        self.stack[-1].children.append(text)


# Presentation metadata only. Times, statuses and instructions come from itinerary.md.
CONTEXT = {
    '1223': ('rome', 5, '로마 도착', '로마에 도착해 테르미니역 근처 숙소에서 쉬었어요.'),
    '1224': ('naples', 6, '나폴리', '아침에 로마의 성당을 둘러보고, 나폴리에서 크리스마스이브 저녁 산책을 했어요.'),
    '1225': ('amalfi', 6, '아말피 해안', '포지타노, 푸로레 협곡, 아말피, 소렌토를 차로 다녀왔어요.'),
    '1226': ('naples', 6, '나폴리', '구시가지와 톨레도역을 걷고, 산텔모 성을 둘러본 뒤 푸니쿨라로 내려왔어요.'),
    '1227': ('pompeii', 6, '폼페이', '폼페이를 한국어 가이드와 둘러보고, 나폴리 시내와 해안을 걸으며 사진을 찍었어요.'),
    '1228': ('rome', 7, '로마', '나폴리에서 로마로 돌아와 산티냐치오 성당과 판테온을 둘러봤어요.'),
    '1229': ('rome', 7, '로마', '바티칸과 쿠폴라를 둘러보고, 저녁에는 발레와 휴식으로 각자의 시간을 보냈어요.'),
    '1230': ('civita', 7, '치비타 · 볼세나 · 오르비에토', '치비타의 절벽 마을, 볼세나 호수와 오르비에토 두오모·성 패트릭 우물을 둘러봤어요.'),
    '1231': ('rome', 7, '로마', '브런치, 트레비 분수와 인근 산티 빈첸초 에 아나스타시오 성당, 스페인 광장과 트리니타 데이 몬티 성당, Legami 쇼핑과 보르게세 공원 자전거를 즐겼어요. 자정에는 판테온에서 카운트다운을 보며 새해를 맞이했어요.'),
    '0101': ('rome', 7, '로마', '트라스테베레와 자니콜로 언덕, 조국의 제단과 고대 로마 유적 외부를 둘러보고 Teatro Valle에서 해설 음악회를 봤어요.'),
    '0102': ('rome', 7, '로마 · 귀국', '테르미니역에 짐을 맡기고 포로 로마노·팔라티노·콜로세움을 관람한 뒤 역내 쇼핑과 이른 저녁을 즐기고 공항으로 이동해요.'),
}


def step_text(li):
    """Step wording without its navigation links, which the UI shows as buttons."""
    return ''.join(c.text() if isinstance(c, Element) else c for c in li.children
                   if not (isinstance(c, Element) and {'step-nav', 'step-doc'} & set(c.attrs.get('class', '').split()))).strip()


# How the family reached a stop. Unstated short hops stay 'walk' (shown as 도보·근처 이동).
MOVES = {'walk', 'metro', 'bus', 'funicular', 'taxi', 'car', 'train'}


def build_track(key, steps, start, end):
    """Visited stops in order, joined on the map. Schematic: never a GPS trace."""
    stops = [dict(place=start, move=None)] if start else []
    for step in steps:
        for pid in step['places']:
            if not stops or stops[-1]['place'] != pid:
                stops.append(dict(place=pid, move=step['moves'].get(pid, 'walk') if stops else None))
            elif pid in step['moves']:
                raise ValueError(f'Move without a change of place in {key}: {pid}')
    if end and stops and stops[-1]['place'] != end:
        stops.append(dict(place=end, move='walk'))
    return stops


def build_data(root):
    places = json.loads((root / 'docs/assets/map/places.geojson').read_text(encoding="utf-8"))['features']
    guides = json.loads((root / 'docs/assets/journey/guides.json').read_text(encoding="utf-8"))
    for place in places:
        place['properties']['guide'] = guides.get(str(place['properties']['sort']))
    days = []
    done_dates = set()  # Days rewritten as a record of what actually happened.
    tree = Tree((root / 'docs/itinerary.md').read_text(encoding="utf-8"))
    cards = tree.root.find('div', 'day-card')
    for card in cards:
        key = card.attrs['id'].removeprefix('day-')
        region, lodging, city, subtitle = CONTEXT[key]
        month, day = int(key[:2]), int(key[2:])
        date = f'{2026 if month == 12 else 2027}-{month:02}-{day:02}'
        done = card.attrs.get('data-state') == 'done'
        if done:
            done_dates.add(date)
        marker = re.compile(rf'(?<!\d){month}/{day}(?!\d)')
        selected = [p['properties']['sort'] for p in places if p['properties']['group'] != 'lodging' and any(marker.search(d) for d in p['properties']['dates'])]
        title = card.find('h3')[0].text().split(' · ', 1)[-1]
        steps = []
        step_moves = []
        for ul in [c for c in card.children if isinstance(c, Element) and c.tag == 'ul' and 'day-reminders' not in c.attrs.get('class', '').split()]:
            for c in ul.children:
                if isinstance(c, Element) and c.tag == 'li':
                    place_ids = [int(value) for value in c.attrs.get('data-place-ids', '').split(',') if value]
                    if not set(place_ids) <= {p['properties']['sort'] for p in places}:
                        raise ValueError(f'Unknown place reference in {key}: {place_ids}')
                    step = dict(text=step_text(c), places=place_ids, priority=c.attrs.get('data-priority', 'main'))
                    moves = {int(pid): move for pid, _, move in
                             (value.partition(':') for value in c.attrs.get('data-move', '').split(',') if value)}
                    if not set(moves) <= set(place_ids) or not set(moves.values()) <= MOVES:
                        raise ValueError(f'Invalid move in {key}: {moves}')
                    step_moves.append(dict(places=place_ids, moves=moves))
                    nav = [dict(label=a.text(), url=a.attrs.get('href', '')) for a in c.find('a', 'step-nav')]
                    if any(not n['label'] or not n['url'].startswith('https://') for n in nav):
                        raise ValueError(f'Invalid navigation link in {key}: {nav}')
                    if nav:
                        step['nav'] = nav
                    for a in c.find('a', 'step-doc'):  # One of this site's own public documents.
                        slug = a.attrs.get('href', '').removesuffix('.md')
                        if slug not in DOCUMENTS or not a.text():
                            raise ValueError(f'Invalid document link in {key}: {slug}')
                        step['doc'] = dict(label=a.text(), slug=slug)
                    if c.attrs.get('data-meal-id'):
                        step['mealId'] = c.attrs['data-meal-id']
                    steps.append(step)
        # In the source, the car booking summary precedes the morning transfer.
        # Present those existing instructions in their execution order.
        items = [step['text'] for step in steps]
        place_priorities = {}
        for place in places:
            pid = place['properties']['sort']
            if pid in selected:
                annotations = ' '.join(d for d in place['properties']['dates'] if marker.search(d))
                place_priorities[str(pid)] = 'optional' if ('선택' in annotations or '조건부' in annotations) else 'main'
        if key == '1231':
            place_priorities['60'] = 'main'
        # Only recorded days get a route; it starts and ends at that night's lodging.
        track = build_track(key, step_moves, days[-1]['lodging'] if days else None,
                            lodging if card is not cards[-1] else None) if done else []
        details = [] if done else card.find('details')
        direct_notes = [c.text() for c in card.children if isinstance(c, Element) and c.tag == 'p' and not c.attrs.get('class')]
        days.append(dict(id=key, date=date, title=title, subtitle=subtitle, city=city, region=region, lodging=lodging,
                         done=done, track=track, meta=card.find('p', 'day-card__meta')[0].text(), places=selected, items=items, steps=steps, placePriorities=place_priorities,
                         statuses=[dict(kind=s.attrs['class'].split()[-1], text=s.text()) for s in card.find('span', 'status')],
                         reminders=[li.text() for group in card.find('ul', 'day-reminders') for li in group.find('li')],
                         details=''.join(d.html() for d in details), notes=direct_notes,
                         route=' '.join(p.text() for p in card.find('p', 'route'))))
    # Optional evening/day walking-route candidates (public streets only).
    walks_path = root / 'docs/assets/map/walks.geojson'
    walks = json.loads(walks_path.read_text(encoding="utf-8"))['features'] if walks_path.exists() else []
    dates = {day['date'] for day in days}
    for walk in walks:
        if walk['properties']['date'] not in dates:
            raise ValueError(f"Walk route {walk['properties']['id']} has unknown date")
    walks = [walk for walk in walks if walk['properties']['date'] not in done_dates]
    meal_source = json.loads((root / 'docs/assets/journey/meals.json').read_text(encoding='utf-8'))
    catalog = meal_source['restaurants']
    # Independent recommendations include candidates from completed days and
    # newly researched options, which can also be selected for a scheduled meal.
    additional = meal_source.get('additionalRestaurants', {})
    if set(catalog) & set(additional):
        raise ValueError('Duplicate restaurant ID in independent catalog')
    all_restaurants = {**catalog, **additional}
    restaurant_recommendations = []
    for rid, restaurant in all_restaurants.items():
        required = ('name', 'address', 'city', 'area', 'categories', 'menu', 'reason', 'source', 'sourceType')
        if not all(restaurant.get(k) for k in required) or not restaurant['source'].startswith('https://'):
            raise ValueError(f'Incomplete restaurant: {rid}')
        if restaurant['city'] not in {'rome', 'naples', 'pompeii', 'civita'}:
            raise ValueError(f'Invalid restaurant city: {rid}')
        if restaurant['sourceType'] not in {'official', 'secondary', 'candidate'}:
            raise ValueError(f'Invalid restaurant source type: {rid}')
        checked = restaurant.get('checked') or meal_source['checked']
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', checked):
            raise ValueError(f'Invalid restaurant checked date: {rid}')
        restaurant_recommendations.append(dict(restaurant, id=rid, checked=checked))
    place_lookup = {p['properties']['sort']: p for p in places}
    refs = [(step['mealId'], day['date']) for day in days for step in day['steps'] if 'mealId' in step]
    meals = []
    seen = set()
    for slot in meal_source['meals']:
        mid = slot['id']
        if slot['date'] in done_dates:
            continue  # Restaurant suggestions end once the day is over.
        if mid in seen or refs.count((mid, slot['date'])) != 1:
            raise ValueError(f'Invalid meal reference: {mid}')
        seen.add(mid)
        ids = slot['candidates']
        if not 2 <= len(ids) <= 5 or len(ids) != len(set(ids)) or any(rid not in all_restaurants for rid in ids):
            raise ValueError(f'Invalid restaurant candidates: {mid}')
        anchor = place_lookup[slot['anchor']]
        if slot['city'] not in {'rome', 'naples', 'pompeii', 'civita'} or anchor['properties']['region'] != slot['city']:
            raise ValueError(f'Invalid meal anchor: {mid}')
        for rid in ids:
            restaurant = all_restaurants[rid]
            if restaurant['city'] != slot['city']:
                raise ValueError(f'Restaurant city differs from meal: {mid}/{rid}')
        meals.append(dict(slot, coordinates=anchor['geometry']['coordinates'], candidates=[dict(all_restaurants[rid], id=rid) for rid in ids], checked=slot.get('checked', meal_source['checked'])))
    if len(refs) != len(seen) or {mid for mid, _ in refs} != seen:
        raise ValueError('Meal data and itinerary references differ')
    return dict(days=days, places=places, walks=walks, meals=meals, restaurantRecommendations=restaurant_recommendations)



import { useState } from 'react';
import Icon from './Icon';
import { cityLabels, mapSearch, RestaurantCard } from './MealPage';
import type { Candidate, Meal } from './MealPage';

export type RestaurantRecommendation = Candidate & { city: string; area: string; checked: string };
const cities = ['rome', 'naples', 'civita', 'pompeii'];
const kinds = ['파스타', '피자', '한식', '햄버거', '간편식', '식사'];
const all = '전체';
const normalize = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();

export default function RestaurantRecommendationsPage({
  recommendations, meals, today, region
}: {
  recommendations: RestaurantRecommendation[]; meals: Meal[]; today: string; region?: string;
}) {
  const [city, setCity] = useState(region && cities.includes(region) ? region : 'rome');
  const [area, setArea] = useState(all);
  const [kind, setKind] = useState(all);
  const [query, setQuery] = useState('');
  const todayMeals = meals.filter(meal => meal.date === today);
  const currentIds = new Set(todayMeals.flatMap(meal => meal.candidates.map(item => item.id)));
  const cityMatches = recommendations.filter(r => city === all || r.city === city);
  const availableAreas = [...new Set(cityMatches.map(r => r.area))];
  const cityKinds = [...new Set(cityMatches.flatMap(r => r.categories))];
  const availableKinds = [...kinds.filter(k => cityKinds.includes(k)), ...cityKinds.filter(k => !kinds.includes(k))];
  const visible = cityMatches.filter(r =>
    (area === all || r.area === area) && (kind === all || r.categories.includes(kind)) &&
    normalize([r.name, r.address, r.area, r.menu, r.categories.join(' ')].join(' ')).includes(normalize(query))
  );
  const grouped = new Map<string, RestaurantRecommendation[]>();
  visible.forEach(r => {
    const key = r.city + ':' + r.area;
    grouped.set(key, [...(grouped.get(key) || []), r]);
  });
  const priority = (items: RestaurantRecommendation[]) => items.some(r => currentIds.has(r.id)) ? 0 : 1;
  const groups = [...grouped.values()].sort((a, b) => priority(a) - priority(b));
  const map = city === 'pompeii' ? mapSearch('restaurants near Pompei Scavi, Pompei, Italy')
    : '#/restaurants' + (city === all ? '' : '?city=' + city);
  const selectCity = (value: string) => {
    setCity(value);
    setArea(all);
    setKind(all);
  };
  return <main className="wrap restaurant-recommendations">
    <header className="meal-head">
      <h1>식당 추천</h1>
      <p className="meal-context">가족여행 중 들를 만한 식당을 지역과 음식으로 찾아보세요.</p>
    </header>
    {todayMeals.length > 0 && <section className="restaurant-today" aria-labelledby="restaurant-today">
      <h2 id="restaurant-today">오늘 일정의 식사 후보</h2>
      <div className="restaurant-today-links">
        {todayMeals.map(meal => <a key={meal.id} href={'#/meal/' + meal.id}>
          <Icon name="food" size={20} />
          <span><strong>{meal.meal} · {meal.area}</strong><small>{meal.time} · {meal.candidates.length}곳</small></span>
          <Icon name="arrow" size={18} />
        </a>)}
      </div>
    </section>}
    <section className="restaurant-controls" aria-label="식당 필터">
      <div className="meal-filter restaurant-city-filter" role="group" aria-label="도시">
        {[all, ...cities].map(c => <button key={c} type="button" aria-pressed={city === c} onClick={() => selectCity(c)}>{cityLabels[c] || c}</button>)}
      </div>
      <div className="restaurant-search-row">
        <label><span>지역</span><select value={area} onChange={event => setArea(event.target.value)}>
          <option value={all}>모든 지역</option>
          {availableAreas.map(a => <option key={a} value={a}>{a}</option>)}
        </select></label>
        <label><span>식당·메뉴 검색</span><input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="식당명 또는 메뉴" /></label>
      </div>
      <div className="meal-filter" role="group" aria-label="음식 종류">
        {[all, ...availableKinds].map(k => <button key={k} type="button" aria-pressed={kind === k} onClick={() => setKind(k)}>{k}</button>)}
      </div>
    </section>
    <div className="meal-toolbar restaurant-results-toolbar">
      <strong role="status">추천 후보 {visible.length}곳</strong>
      <a href={map} {...(map.startsWith('https:') ? {target:'_blank', rel:'noopener noreferrer'} : {})}><Icon name="map" size={18} />지도에서 더 찾기</a>
    </div>
    {!groups.length && <div className="restaurant-empty">
      <p>{recommendations.length ? '조건에 맞는 식당이 없어요.' : '추천 데이터를 불러오지 못했어요. 연결 상태와 앱 업데이트를 확인하세요.'}</p>
      <button type="button" onClick={() => {setArea(all); setKind(all); setQuery('');}}>필터 초기화</button>
    </div>}
    {groups.map(items => <section key={items[0].city + ':' + items[0].area} className="restaurant-area">
      <h2>{city === all ? cityLabels[items[0].city] + ' · ' : ''}{items[0].area} <small>{items.length}곳</small></h2>
      <div className="meal-list restaurant-grid">
        {items.map(r => <RestaurantCard key={r.id} restaurant={r} checked={r.checked} showChecked heading="h3" />)}
      </div>
    </section>)}
    <p className="meal-footnote">예약 확정 목록이 아닌 추천 후보예요. 확인일 이후 영업시간·메뉴·가격과 연말 특별 영업은 바뀔 수 있으니 방문 전에 공식 안내나 Google Maps에서 확인하세요. 기존 식당 지도에는 미검증 후보도 포함돼요.</p>
  </main>;
}

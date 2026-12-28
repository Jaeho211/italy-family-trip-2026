import { useState } from 'react';
import Icon from './Icon';
import photoRegistry from './meal-photos.json';

type MealPhoto = { filename: string; author: string; license: string; licenseUrl: string; source: string; caption: string; kind: string };
const mealPhotos = photoRegistry.photos as Record<string, MealPhoto>;
const restaurantPhotos = photoRegistry.restaurants as Record<string, string>;
const restaurantGalleries = photoRegistry.galleries as Record<string, string>;
type PublicPhoto = { imageUrl: string; source: string; caption: string; publisher: string; rights: string };
const publicPhotos = photoRegistry.publicPhotos as Record<string, PublicPhoto>;

function RestaurantPhoto({ restaurant }: {restaurant: Candidate}) {
  const [failed, setFailed] = useState(false);
  const key = restaurantPhotos[restaurant.id];
  const photo = mealPhotos[key];
  if (failed) return null;
  const publicPhoto = publicPhotos[restaurant.id];
  if (!photo && publicPhoto) return <figure className="meal-photo">
    <a className="meal-photo-image" href={publicPhoto.source} target="_blank" rel="noopener noreferrer" aria-label={restaurant.name + ' 사진 출처'}>
      <img src={import.meta.env.BASE_URL + 'photos/sm/meal-public-' + restaurant.id + '.jpg'} alt={restaurant.name + ' · ' + publicPhoto.caption} loading="lazy" decoding="async" onError={() => setFailed(true)} />
    </a>
    <figcaption><span>{publicPhoto.caption}</span><small>사진 출처 · <a href={publicPhoto.source} target="_blank" rel="noopener noreferrer">{publicPhoto.publisher}</a></small></figcaption>
  </figure>;
  if (!photo || photo.kind !== 'restaurant') return null;
  const label = '실제 식당 사진';
  return <figure className="meal-photo">
    <a className="meal-photo-image" href={photo.source} target="_blank" rel="noopener noreferrer" aria-label={photo.caption + ' 원본 사진'}>
      <img src={import.meta.env.BASE_URL + 'photos/sm/' + key + '.jpg'} alt={label + ' · ' + photo.caption} loading="lazy" decoding="async" onError={() => setFailed(true)} />
    </a>
    <figcaption><span>{label} · {photo.caption}</span><small><a href={photo.source} target="_blank" rel="noopener noreferrer">{photo.author}</a> · <a href={photo.licenseUrl} target="_blank" rel="noopener noreferrer">{photo.license}</a> · 축소·크롭</small></figcaption>
  </figure>;
}

export type Candidate = {
  id: string; name: string; address: string; categories: string[];
  menu: string; reason: string; source: string; sourceType: 'official' | 'secondary' | 'candidate'; price?: string; hours?: string;
};
export type Meal = {
  id: string; date: string; meal: string; area: string; time: string; context: string;
  city: string; anchor: number; coordinates: [number, number]; candidates: Candidate[]; checked: string;
};
const sourceLabels = { official: '공식 안내', secondary: '여행 정보', candidate: '기존 지도 후보' };
export const cityLabels: Record<string,string> = {rome:'로마',naples:'나폴리',civita:'오르비에토',pompeii:'폼페이'};
export const mapSearch = (query: string) => 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(query);
const directions = (r: Candidate) => 'https://www.google.com/maps/dir/?api=1&destination=' + encodeURIComponent(r.name + ', ' + r.address) + '&travelmode=walking';
function nearbyMap(meal: Meal) {
  if (meal.city === 'pompeii') return mapSearch('restaurants near Pompei Scavi Villa dei Misteri, Pompei, Italy');
  return '#/restaurants?' + new URLSearchParams({city:meal.city, near:meal.coordinates.join(','), label:meal.area}).toString();
}

export function RestaurantCard({ restaurant: r, checked, showChecked = false, heading: Heading = 'h2' }: {
  restaurant: Candidate; checked: string; showChecked?: boolean; heading?: 'h2' | 'h3';
}) {
  return <article className="meal-restaurant">
        <RestaurantPhoto restaurant={r} />
        <div className="meal-kicker"><Icon name="food" size={15} />{r.categories.join(' · ')}<span>· {sourceLabels[r.sourceType]}</span></div>
        <Heading>{r.name}</Heading>
        <p className="meal-address"><Icon name="pin" size={14} />{r.address}</p>
        <p>{r.reason}</p>
        <p className="meal-menu">{r.menu}</p>
        {r.price && <p className="meal-price">{r.price} <small>({checked.slice(5)} 기준)</small></p>}
        {r.hours && <p className="meal-hours">{r.hours}</p>}
        {showChecked && <p className="meal-checked">확인 {checked} · 방문 전 영업 확인</p>}
        <div className="meal-actions">
          <a href={r.source} target="_blank" rel="noopener noreferrer">{r.sourceType === 'official' ? '메뉴·공식 안내' : '식당 정보'} <Icon name="external" size={14} /></a>
          <a href={publicPhotos[r.id]?.source || restaurantGalleries[r.id] || mapSearch(r.name + ', ' + r.address)} target="_blank" rel="noopener noreferrer">식당 사진 <Icon name="external" size={14} /></a>
          <a className="meal-directions" href={directions(r)} target="_blank" rel="noopener noreferrer"><Icon name="pin" size={16} />길찾기</a>
        </div>
      </article>;
}

export default function MealPage({ meal }: {meal: Meal}) {
  const [filter, setFilter] = useState('전체');
  const [copyStatus, setCopyStatus] = useState('');
  const filters = ['전체', ...['파스타','피자','식사','간편식'].filter(kind => meal.candidates.some(r => r.categories.includes(kind)))];
  const visible = meal.candidates.filter(r => filter === '전체' || r.categories.includes(filter));
  const date = meal.date.slice(5).split('-').map(Number).join('/');
  const prompt = meal.date + ' ' + cityLabels[meal.city] + ' ' + meal.area + '에서 가족 4명(성인 2명, 초등학생 2명)이 ' + meal.time + '에 ' + meal.meal + '을 먹으려고 해. 일정 조건: ' + meal.context + '. 예약을 전제로 하지 말고 실제 영업시간과 대표 메뉴, 가격, 이동 편의성을 확인해 식당 3곳을 추천해줘.';
  async function copyPrompt() {
    try {
      await navigator.clipboard.writeText(prompt);
      setCopyStatus('복사했어요. ChatGPT에 붙여넣으세요.');
    } catch {
      setCopyStatus('아래 문장을 직접 선택해 복사하세요.');
    }
  }
  const map = nearbyMap(meal);
  return <main className="wrap meal-page">
    <a className="back-link" href={'#/day/' + meal.date}><Icon name="back" size={16} />{date} 일정으로</a>
    <header className="meal-head">
      <p className="meal-kicker">{date} · {meal.meal} · {meal.time}</p>
      <h1>{meal.area}</h1>
      <p className="meal-context">{meal.context}</p>
    </header>
    <div className="meal-toolbar">
      <strong>식당 후보 {visible.length}곳</strong>
      <a href={map} {...(map.startsWith('https:') ? {target:'_blank',rel:'noopener noreferrer'} : {})}><Icon name="map" size={18} />주변 식당 지도</a>
    </div>
    <div className="meal-filter" role="group" aria-label="음식 종류">
      {filters.map(kind => <button type="button" key={kind} aria-pressed={filter === kind} onClick={() => setFilter(kind)}>{kind}</button>)}
    </div>
    <div className="meal-list">
      {visible.map(r => <RestaurantCard key={r.id} restaurant={r} checked={meal.checked} />)}
    </div>
    <p className="meal-footnote">조사일 {meal.checked} · 추천 후보이며 예약된 식당은 아니에요. 연말 영업과 메뉴는 방문 시 확인하세요. 주변 지도는 기존 전체 후보를 보여줘요.</p>
    <section className="meal-ai">
      <h2>ChatGPT에게 다른 식당 추천받기</h2>
      <p>일정과 식사 조건을 담은 문장을 복사해서 질문할 수 있어요.</p>
      <textarea readOnly aria-label="식당 추천 요청 문장" value={prompt} onFocus={event => event.currentTarget.select()} />
      <button type="button" onClick={copyPrompt}>추천 요청 복사</button>
      {copyStatus && <p role="status">{copyStatus}</p>}
      <a href="https://chatgpt.com/" target="_blank" rel="noopener noreferrer">ChatGPT 열기 <Icon name="external" size={16} /></a>
    </section>
  </main>;
}

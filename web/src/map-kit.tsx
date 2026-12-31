import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import './map-page.css';
import placePhotos from './place-photos.json';
import { arrowImage, moveStyles } from './track';
import type { MoveKind, TrackLeg } from './track';

export type Place = {
  properties: {
    sort: number;
    name: string;
    region: string;
    group: string;
    note?: string;
    description?: string;
    dates?: string[];
    googleQuery?: string;
  };
  geometry: { type: 'Point'; coordinates: [number, number] };
};

export const regions = [
  { id: 'all', name: '전체' },
  { id: 'rome', name: '로마' },
  { id: 'naples', name: '나폴리' },
  { id: 'amalfi', name: '아말피' },
  { id: 'pompeii', name: '폼페이' },
  { id: 'civita', name: '치비타·볼세나·오르비에토' }
];

const photoIndex = placePhotos as Record<string, {file: string; alt: string; heading?: string}>;
/** Locally stored thumbnail of a visited sight (lodging never has one). */
export function placePhoto(place: Place) {
  const photo = photoIndex[String(place.properties.sort)];
  return photo ? {src: import.meta.env.BASE_URL + 'photos/sm/' + photo.file + '.jpg', alt: photo.alt} : null;
}

export function mapsSearch(place: Place) {
  const query = place.properties.googleQuery || place.properties.name + ', Italy';
  return 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(query);
}

function makePopup(place: Place) {
  const content = document.createElement('div');
  content.className = 'travel-map-popup';
  const photo = placePhoto(place);
  if (photo) {
    // The image URL is only assigned when the popup opens (see marker setup),
    // so opening the map does not download every thumbnail at once.
    const img = document.createElement('img');
    img.className = 'travel-map-popup-photo';
    img.alt = photo.alt;
    img.dataset.src = photo.src;
    img.decoding = 'async';
    content.append(img);
  }
  const title = document.createElement('strong');
  title.textContent = place.properties.name;
  content.append(title);
  if (place.properties.description) {
    const description = document.createElement('p');
    description.textContent = place.properties.description;
    content.append(description);
  }
  const note = document.createElement('p');
  note.textContent = place.properties.note || (place.properties.dates || []).join(' · ');
  content.append(note);
  const link = document.createElement('a');
  link.textContent = 'Google Maps에서 열기 ↗';
  link.href = mapsSearch(place);
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  content.append(link);
  return content;
}

export function createMap(container: HTMLElement) {
  const map = new maplibregl.Map({
    container,
    style: 'https://tiles.openfreemap.org/styles/positron',
    center: [13.3, 41.1],
    zoom: 6,
    cooperativeGestures: true,
    dragRotate: false,
    pitchWithRotate: false,
    localIdeographFontFamily: 'system-ui, sans-serif'
  });
  map.addControl(new maplibregl.NavigationControl({showCompass: false}), 'top-right');
  const locate = new maplibregl.GeolocateControl({
    trackUserLocation: false,
    showUserLocation: true,
    positionOptions: {enableHighAccuracy: true, maximumAge: 0, timeout: 10000}
  });
  map.addControl(locate, 'top-right');
  return map;
}

/** Numbered pin with the place's popup. */
export function addPin(map: maplibregl.Map, place: Place, label: string) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'travel-map-pin' + (label === '숙소' ? ' is-lodging-label' : '');
  button.dataset.group = place.properties.group;
  button.textContent = label;
  button.title = place.properties.name;
  button.setAttribute('aria-label', place.properties.name);
  const content = makePopup(place);
  const popup = new maplibregl.Popup({offset: 15, maxWidth: '280px'}).setDOMContent(content);
  popup.on('open', () => {
    const img = content.querySelector<HTMLImageElement>('img[data-src]');
    if (img && !img.src) img.src = img.dataset.src!;
  });
  return new maplibregl.Marker({element: button, anchor: 'center'})
    .setLngLat(place.geometry.coordinates)
    .setPopup(popup)
    .addTo(map);
}

/** Visited route: arcs between the recorded stops, under the place pins. */
export function drawTrack(map: maplibregl.Map, legs: TrackLeg[], arrows: boolean) {
  const collection = {
    type: 'FeatureCollection' as const,
    features: legs.map(leg => ({
      type: 'Feature' as const,
      geometry: { type: 'LineString' as const, coordinates: leg.coordinates },
      properties: { kind: leg.kind, color: moveStyles[leg.kind].color, arrow: arrows },
    })),
  };
  const source = map.getSource('track') as maplibregl.GeoJSONSource | undefined;
  if (source) {
    source.setData(collection as GeoJSON.FeatureCollection);
    return;
  }
  map.addSource('track', { type: 'geojson', data: collection as GeoJSON.FeatureCollection });
  map.addLayer({ id: 'track-casing', type: 'line', source: 'track',
    layout: { 'line-join': 'round', 'line-cap': 'round' },
    paint: { 'line-color': '#ffffff', 'line-width': 7, 'line-opacity': .8 } });
  map.addLayer({ id: 'track-line', type: 'line', source: 'track',
    filter: ['!=', ['get', 'kind'], 'walk'],
    layout: { 'line-join': 'round', 'line-cap': 'round' },
    paint: { 'line-color': ['get', 'color'], 'line-width': 3.5 } });
  map.addLayer({ id: 'track-walk', type: 'line', source: 'track',
    filter: ['==', ['get', 'kind'], 'walk'],
    layout: { 'line-join': 'round', 'line-cap': 'round' },
    paint: { 'line-color': ['get', 'color'], 'line-width': 4.5, 'line-dasharray': [0, 1.8] } });
  map.addImage('track-arrow', arrowImage(), { pixelRatio: 2 });
  map.addLayer({ id: 'track-arrows', type: 'symbol', source: 'track',
    filter: ['==', ['get', 'arrow'], true],
    layout: { 'symbol-placement': 'line-center', 'icon-image': 'track-arrow',
      'icon-allow-overlap': true, 'icon-ignore-placement': true } });
}

export function TrackLegend({ legs }: {legs: TrackLeg[]}) {
  const kinds = (Object.keys(moveStyles) as MoveKind[]).filter(kind => legs.some(leg => leg.kind === kind));
  return <ul className="track-legend" aria-label="선 종류">
    {kinds.map(kind => <li key={kind} className={'track-key-' + kind}
      style={{'--move': moveStyles[kind].color} as React.CSSProperties}>{moveStyles[kind].label}</li>)}
  </ul>;
}

/** A day spanning two cities collapses each city into a dot, so offer both ends. */
export function CityZoom({ places, map }: {places: Place[]; map: maplibregl.Map | null}) {
  const cities = regions.filter(item => places.some(place => place.properties.region === item.id));
  if (cities.length < 2) return null;
  const zoomTo = (id: string) => {
    const bounds = new maplibregl.LngLatBounds();
    places.filter(place => id === 'all' || place.properties.region === id)
      .forEach(place => bounds.extend(place.geometry.coordinates));
    map?.fitBounds(bounds, { padding: {top: 65, right: 60, bottom: 65, left: 60}, maxZoom: 15, duration: 600 });
  };
  return <div className="travel-map-region-tabs track-zoom" role="group" aria-label="지도 확대">
    {[regions[0], ...cities].map(item => <button key={item.id} type="button" disabled={!map}
      onClick={() => zoomTo(item.id)}>{item.id === 'all' ? '전체 보기' : item.name + ' 확대'}</button>)}
  </div>;
}

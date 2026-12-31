import { useEffect, useMemo, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import Icon from './Icon';
import { addPin, CityZoom, createMap, drawTrack, TrackLegend } from './map-kit';
import type { Place } from './map-kit';
import { trackLegs } from './track';
import type { TrackStop } from './track';

type Day = { date: string; lodging?: number; steps: { places: number[] }[]; track?: TrackStop[] };

/** Route of a recorded day, shown in the day page itself. Pins carry the number
 * of the timeline entry below, so the map and the record read together. */
export default function DayTrack({ day, places }: {day: Day; places: Place[]}) {
  const element = useRef<HTMLDivElement | null>(null);
  const [map, setMap] = useState<maplibregl.Map | null>(null);
  const [error, setError] = useState('');

  const visited = useMemo(() => {
    const ids = new Set((day.track ?? []).map(stop => stop.place));
    return places.filter(place => ids.has(place.properties.sort));
  }, [day, places]);
  const legs = useMemo(() => {
    const points = new Map(visited.map(place => [place.properties.sort, place.geometry.coordinates]));
    return trackLegs([day], id => points.get(id));
  }, [day, visited]);

  useEffect(() => {
    if (!element.current) return;
    let created: maplibregl.Map | undefined;
    try {
      const target = createMap(element.current);
      created = target;
      const bounds = new maplibregl.LngLatBounds();
      visited.forEach(place => {
        const step = day.steps.findIndex(item => item.places.includes(place.properties.sort));
        addPin(target, place, place.properties.group === 'lodging' || step < 0 ? '숙소' : String(step + 1));
        bounds.extend(place.geometry.coordinates);
      });
      target.fitBounds(bounds, { padding: {top: 50, right: 45, bottom: 50, left: 45}, maxZoom: 15, duration: 0 });
      target.on('load', () => {
        drawTrack(target, legs, true);
        setError('');
        setMap(target);
      });
      target.on('error', () => {
        if (!target.isStyleLoaded()) setError('배경지도를 불러오지 못했습니다. 인터넷 연결을 확인해 주세요.');
      });
    } catch {
      setError('이 브라우저에서 지도를 열지 못했습니다. 아래 기록을 이용하세요.');
    }
    return () => {
      setMap(null);
      created?.remove();
    };
  }, [day, visited, legs]);

  return <section className="day-track" aria-labelledby="day-track-title">
    <div className="walks-card-head">
      <h2 id="day-track-title"><Icon name="map" size={20} />돌아다닌 경로</h2>
      <a href={'#/map/' + day.date}>크게 보기 <Icon name="arrow" size={15} /></a>
    </div>
    <CityZoom places={visited} map={map} />
    <div className="travel-map-canvas-shell">
      <div className="travel-map-canvas" ref={element} aria-label="이날 돌아다닌 경로 지도" />
      {error && <p className="travel-map-error" role="status">{error}</p>}
    </div>
    <TrackLegend legs={legs} />
    <p className="track-note">핀 번호는 아래 &lsquo;이날 한 일&rsquo;의 번호입니다. 선은 기록한 장소를 순서대로 이은 것으로, 실제로 지나간 길과는 다릅니다.</p>
  </section>;
}

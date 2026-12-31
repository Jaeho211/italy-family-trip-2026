/** Visited route: stops of a recorded day joined in order. The arcs are schematic,
 * because the itinerary records places and times, not the streets actually used. */
export type TrackStop = { place: number; move: string | null };
type TrackDay = { track?: TrackStop[] };
type Point = [number, number];
export type TrackLeg = { kind: MoveKind; coordinates: Point[] };

export const moveStyles = {
  walk: { label: '도보·근처 이동', color: '#b4532a' },
  transit: { label: '지하철·버스·푸니쿨라', color: '#22598a' },
  road: { label: '차량·택시', color: '#c48a16' },
  rail: { label: '열차', color: '#17222a' },
} as const;
export type MoveKind = keyof typeof moveStyles;

const moves: Record<string, { label: string; kind: MoveKind }> = {
  walk: { label: '도보·근처 이동', kind: 'walk' },
  metro: { label: '지하철', kind: 'transit' },
  bus: { label: '버스', kind: 'transit' },
  funicular: { label: '푸니쿨라', kind: 'transit' },
  taxi: { label: '택시', kind: 'road' },
  car: { label: '차량', kind: 'road' },
  train: { label: '열차', kind: 'rail' },
};
export function moveInfo(move: string | null) {
  return moves[move ?? 'walk'] ?? moves.walk;
}

/** Bow every leg to the right of travel so an out-and-back trip shows as two lines. */
function arc(from: Point, to: Point): Point[] {
  const scale = Math.cos((from[1] + to[1]) / 2 * Math.PI / 180);
  const dx = (to[0] - from[0]) * scale;
  const dy = to[1] - from[1];
  const control: Point = [(from[0] + to[0]) / 2 + dy * .2 / scale, (from[1] + to[1]) / 2 - dx * .2];
  return Array.from({ length: 25 }, (_, i) => {
    const t = i / 24;
    const mix = (axis: 0 | 1) => (1 - t) ** 2 * from[axis] + 2 * (1 - t) * t * control[axis] + t ** 2 * to[axis];
    return [mix(0), mix(1)] as Point;
  });
}

/** One line per move between two different stops of the given days. */
export function trackLegs(days: TrackDay[], locate: (place: number) => Point | undefined): TrackLeg[] {
  return days.flatMap(day => (day.track ?? []).slice(1).flatMap((stop, i) => {
    const from = locate(day.track![i].place);
    const to = locate(stop.place);
    return from && to ? [{ kind: moveInfo(stop.move).kind, coordinates: arc(from, to) }] : [];
  }));
}

/** Small white-edged arrowhead pointing along the line. */
export function arrowImage() {
  const size = 40;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const context = canvas.getContext('2d')!;
  context.beginPath();
  context.moveTo(9, 7);
  context.lineTo(34, 20);
  context.lineTo(9, 33);
  context.lineTo(15, 20);
  context.closePath();
  context.lineJoin = 'round';
  context.lineWidth = 7;
  context.strokeStyle = '#ffffff';
  context.stroke();
  context.fillStyle = '#17222a';
  context.fill();
  return context.getImageData(0, 0, size, size);
}

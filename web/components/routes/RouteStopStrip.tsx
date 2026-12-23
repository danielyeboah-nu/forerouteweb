import type { Route } from "@/lib/types";
import {
  formatArrivalTime,
  formatDistance,
  formatDepartureClock,
} from "@/lib/ui/distance";

interface RouteStopStripProps {
  route: Route;
  departureTime: string;
}

interface Stop {
  name: string;
  at: string;
  distanceLabel: string | null;
  isEnd: boolean;
}

function buildStops(route: Route, departureTime: string): Stop[] {
  const stops: Stop[] = [
    {
      name: route.start.name ?? "Start",
      at: formatDepartureClock(departureTime),
      distanceLabel: null,
      isEnd: false,
    },
  ];

  let elapsed = 0;
  const total = Math.max(1, route.totalDistance);
  for (let i = 0; i < route.segments.length; i++) {
    const seg = route.segments[i];
    elapsed += seg.distance;
    const share = seg.distance / total;
    const t = Math.round(route.estimatedDuration * share);
    const arriveAt = new Date(
      new Date(departureTime).getTime() +
        (elapsed / total) * route.estimatedDuration * 1000,
    ).toISOString();
    void t;
    const isLast = i === route.segments.length - 1;
    stops.push({
      name: isLast
        ? (route.end.name ?? "Destination")
        : (seg.end.name ?? `Stop ${i + 1}`),
      at: formatArrivalTime(departureTime, (elapsed / total) * route.estimatedDuration),
      distanceLabel: formatDistance(seg.distance),
      isEnd: isLast,
    });
    void arriveAt;
  }

  if (stops.length === 1) {
    stops.push({
      name: route.end.name ?? "Destination",
      at: formatArrivalTime(departureTime, route.estimatedDuration),
      distanceLabel: formatDistance(route.totalDistance),
      isEnd: true,
    });
  }

  return stops;
}

export function RouteStopStrip({ route, departureTime }: RouteStopStripProps) {
  const stops = buildStops(route, departureTime);
  const via = route.name.replace(/^via\s+/i, "").toUpperCase();

  return (
    <section className="fr-stop-strip" aria-label="On the way">
      <header className="fr-stop-strip__header">
        <span>VIA {via}</span>
        <span aria-hidden>·</span>
        <span>ON THE WAY</span>
      </header>
      <ol className="fr-stop-strip__list">
        {stops.map((s, i) => (
          <li key={`${s.name}-${i}`} className="fr-stop-strip__item">
            <div className="fr-stop-strip__rail" aria-hidden>
              <span className={s.isEnd ? "fr-stop-pin" : "fr-stop-dot"} />
              {i < stops.length - 1 ? <span className="fr-stop-line" /> : null}
            </div>
            <div className="fr-stop-strip__body">
              <div className="fr-stop-strip__name">{s.name}</div>
              <div className="fr-stop-strip__meta">
                <span className="tabular-nums">{s.at}</span>
                {s.distanceLabel ? (
                  <span className="tabular-nums">{s.distanceLabel}</span>
                ) : null}
              </div>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}

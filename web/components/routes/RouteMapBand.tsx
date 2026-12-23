"use client";

import { useEffect, useRef, useState } from "react";
import mapboxgl, { type Map as MapboxMap, type Marker } from "mapbox-gl";
import type { Route } from "@/lib/types";
import { COLOR } from "@/lib/ui/tokens";

function routeLineColor(): string {
  if (typeof window === "undefined") return COLOR.light["route.line"];
  const dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  return dark ? COLOR.dark["route.line"] : COLOR.light["route.line"];
}

interface RouteMapBandProps {
  route: Route;
  interactive?: boolean;
}

/** Non-interactive Mapbox band for the selected Drive Stack column. */
export function RouteMapBand({ route, interactive = false }: RouteMapBandProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapboxMap | null>(null);
  const markersRef = useRef<Marker[]>([]);
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const token = process.env.NEXT_PUBLIC_MAPBOX_TOKEN;
    if (!token) {
      setUnavailable(true);
      return;
    }

    try {
      mapboxgl.accessToken = token;
      const isDark =
        typeof window !== "undefined" &&
        window.matchMedia("(prefers-color-scheme: dark)").matches;

      mapRef.current = new mapboxgl.Map({
        container: containerRef.current,
        style: isDark
          ? "mapbox://styles/mapbox/dark-v11"
          : "mapbox://styles/mapbox/light-v11",
        center: route.geometry[0] ?? [-71.06, 42.36],
        zoom: 11,
        interactive,
        attributionControl: true,
      });
    } catch {
      setUnavailable(true);
    }

    return () => {
      for (const m of markersRef.current) m.remove();
      markersRef.current = [];
      mapRef.current?.remove();
      mapRef.current = null;
    };
    // Mount once; geometry updates below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || unavailable) return;

    const sourceId = "fr-band-route";
    const layerId = "fr-band-line";

    const paint = () => {
      try {
        if (map.getLayer(layerId)) map.removeLayer(layerId);
        if (map.getSource(sourceId)) map.removeSource(sourceId);
        for (const m of markersRef.current) m.remove();
        markersRef.current = [];

        if (route.geometry.length < 2) return;

        map.addSource(sourceId, {
          type: "geojson",
          data: {
            type: "Feature",
            properties: {},
            geometry: { type: "LineString", coordinates: route.geometry },
          },
        });
        map.addLayer({
          id: layerId,
          type: "line",
          source: sourceId,
          layout: { "line-join": "round", "line-cap": "round" },
          paint: {
            "line-color": routeLineColor(),
            "line-width": 4,
          },
        });

        const bounds = new mapboxgl.LngLatBounds();
        for (const c of route.geometry) bounds.extend(c as [number, number]);
        map.fitBounds(bounds, { padding: 28, duration: 0 });

        const end = route.geometry[route.geometry.length - 1];
        const start = route.geometry[0];
        if (start) {
          const startEl = document.createElement("div");
          startEl.className = "fr-map-start-ring";
          markersRef.current.push(
            new mapboxgl.Marker({ element: startEl }).setLngLat(start as [number, number]).addTo(map),
          );
        }
        if (end) {
          const pin = document.createElement("div");
          pin.className = "fr-map-dest-pin";
          markersRef.current.push(
            new mapboxgl.Marker({ element: pin, anchor: "bottom" })
              .setLngLat(end as [number, number])
              .addTo(map),
          );
        }
      } catch {
        setUnavailable(true);
      }
    };

    if (map.isStyleLoaded()) paint();
    else map.once("load", paint);
  }, [route, unavailable]);

  if (unavailable) {
    return (
      <div
        className="fr-map-band fr-map-band--placeholder"
        aria-hidden="true"
        style={{
          width: "100%",
          height: "100%",
          borderRadius: 12,
          display: "grid",
          placeItems: "center",
          background:
            "linear-gradient(160deg, var(--fr-surface-selected), var(--fr-skeleton))",
          color: "var(--fr-text-tertiary)",
          fontSize: 12,
        }}
      >
        Mapbox GL map · placeholder
      </div>
    );
  }

  return (
    <div
      className="fr-map-band"
      aria-hidden="true"
      ref={containerRef}
      style={{ width: "100%", height: "100%", borderRadius: 12, overflow: "hidden" }}
    />
  );
}

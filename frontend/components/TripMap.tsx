"use client";

import { useEffect } from "react";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

type MapItem = {
  name: string;
  latitude: number;
  longitude: number;
};

function FitMarkers({ items }: { items: MapItem[] }) {
  const map = useMap();

  useEffect(() => {
    const valid = items.filter((item) => item.latitude !== 0 || item.longitude !== 0);
    if (!valid.length) return;
    const bounds = L.latLngBounds(valid.map((item) => [item.latitude, item.longitude]));
    map.fitBounds(bounds, { padding: [30, 30], maxZoom: 12 });
  }, [items, map]);

  return null;
}

export default function TripMap({ items }: { items: MapItem[] }) {
  const valid = items.filter((item) => item.latitude !== 0 || item.longitude !== 0);
  const center: [number, number] = valid.length
    ? [valid[0].latitude, valid[0].longitude]
    : [20, 0];

  return (
    <MapContainer center={center} zoom={11} scrollWheelZoom={false} className="h-full w-full">
      <TileLayer
        attribution="&copy; OpenStreetMap contributors"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {valid.map((item, index) => (
        <Marker key={`${item.name}-${index}`} position={[item.latitude, item.longitude]}>
          <Popup>{item.name}</Popup>
        </Marker>
      ))}
      <FitMarkers items={items} />
    </MapContainer>
  );
}

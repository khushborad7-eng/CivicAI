import React from "react";
import { Circle, CircleMarker, MapContainer, Marker, Popup, TileLayer, useMapEvents } from "react-leaflet";
import L from "leaflet";
import { Link } from "react-router-dom";
import type { MapMarker } from "@/types";

// Fix default Leaflet marker icon paths in Vite bundles
const defaultIcon = L.icon({
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});
L.Marker.prototype.options.icon = defaultIcon;

function LocationPickerHandler({ onPick }: { onPick: (lat: number, lng: number) => void }) {
  useMapEvents({
    click(e) {
      onPick(Number(e.latlng.lat.toFixed(6)), Number(e.latlng.lng.toFixed(6)));
    },
  });
  return null;
}

const PRIORITY_COLORS: Record<string, string> = {
  CRITICAL: "#DC2626",
  HIGH: "#F59E0B",
  MEDIUM: "#2563EB",
  LOW: "#16A34A",
};

export function IssueMap({
  markers = [],
  hotspots = [],
  center = [23.0305, 72.536],
  zoom = 12,
  height = "420px",
  pickerMode = false,
  pickedLocation,
  onPickLocation,
  showHotspots = true,
}: {
  markers?: MapMarker[];
  hotspots?: any[];
  center?: [number, number];
  zoom?: number;
  height?: string;
  pickerMode?: boolean;
  pickedLocation?: { lat: number; lng: number } | null;
  onPickLocation?: (lat: number, lng: number) => void;
  showHotspots?: boolean;
}) {
  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm" style={{ height }}>
      <MapContainer center={center} zoom={zoom} style={{ height: "100%", width: "100%" }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {pickerMode && onPickLocation && <LocationPickerHandler onPick={onPickLocation} />}

        {pickedLocation && (
          <Marker position={[pickedLocation.lat, pickedLocation.lng]}>
            <Popup>Selected Report Coordinates</Popup>
          </Marker>
        )}

        {showHotspots &&
          hotspots.map((hs, idx) => (
            <Circle
              key={`hs-${idx}`}
              center={[hs.center_latitude, hs.center_longitude]}
              radius={450}
              pathOptions={{
                color: "#DC2626",
                fillColor: "#F59E0B",
                fillOpacity: 0.22,
                weight: 1.5,
              }}
            >
              <Popup>
                <div className="text-xs">
                  <p className="font-bold">Hotspot: {hs.ward_area}</p>
                  <p>{hs.issue_count} clustered reports ({hs.top_category})</p>
                </div>
              </Popup>
            </Circle>
          ))}

        {markers.map((m) => (
          <CircleMarker
            key={m.id}
            center={[m.latitude, m.longitude]}
            radius={8}
            pathOptions={{
              color: "#ffffff",
              weight: 2,
              fillColor: PRIORITY_COLORS[m.priority] || "#2563EB",
              fillOpacity: 0.9,
            }}
          >
            <Popup>
              <div className="min-w-44 space-y-1 text-xs">
                <p className="font-mono font-bold text-[#2563EB]">{m.reference_code}</p>
                <p className="font-semibold text-slate-900">{m.title}</p>
                <p className="text-slate-600">{m.category_name} • {m.priority}</p>
                <p className="text-slate-500">{m.confirmations_count} confirmations • {m.status.replace(/_/g, " ")}</p>
                <Link to={`/app/issues/${m.id}`} className="inline-block pt-1 font-semibold text-[#2563EB] hover:underline">
                  Open Details →
                </Link>
              </div>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}

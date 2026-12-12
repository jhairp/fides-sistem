import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { MapPin, Navigation, ExternalLink, Crosshair, RotateCcw } from 'lucide-react';

// Centro por defecto: La Paz, Bolivia
const DEFAULT_CENTER: [number, number] = [-16.5, -68.15];

// Teselas de OpenStreetMap: gratis, sin clave; la atribución es obligatoria por su licencia
const OSM_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
const OSM_ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';

const pinIcon = L.divIcon({
  className: '',
  html: `<div class="-translate-x-1/2 -translate-y-full flex flex-col items-center cursor-grab">
    <div class="w-8 h-8 rounded-full bg-blue-600 border-2 border-white shadow-lg flex items-center justify-center text-white">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
    </div>
    <div class="w-0 h-0 border-x-[6px] border-x-transparent border-t-8 border-t-blue-700 -mt-0.5"></div>
  </div>`,
  iconSize: [0, 0],
  iconAnchor: [0, 0],
});

/** Extrae lat,lng de "lat, lng" o de un enlace de Google Maps (@lat,lng / q=lat,lng / ll=lat,lng). */
export function parseCoordinates(coordStr?: string): [number, number] | null {
  if (!coordStr) return null;
  const m =
    coordStr.match(/@(-?\d+\.\d+),(-?\d+\.\d+)/) ||
    coordStr.match(/[?&]q=(-?\d+\.\d+),(-?\d+\.\d+)/) ||
    coordStr.match(/ll=(-?\d+\.\d+),(-?\d+\.\d+)/) ||
    coordStr.match(/^\s*(-?\d+(?:\.\d+)?)[\s,]+(-?\d+(?:\.\d+)?)\s*$/);
  if (!m) return null;
  const lat = parseFloat(m[1]);
  const lng = parseFloat(m[2]);
  return Math.abs(lat) <= 90 && Math.abs(lng) <= 180 ? [lat, lng] : null;
}

const fmt = (lat: number, lng: number) => `${lat.toFixed(6)}, ${lng.toFixed(6)}`;

interface Props {
  value?: string;
  onChange: (coords: string) => void;
  height?: string;
}

export const MapaPicker: React.FC<Props> = ({ value = '', onChange, height = 'h-64' }) => {
  const contRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markerRef = useRef<L.Marker | null>(null);
  const onChangeRef = useRef(onChange);
  const [localizando, setLocalizando] = useState(false);
  const [pegar, setPegar] = useState<string | null>(null);
  const coords = parseCoordinates(value);

  useEffect(() => {
    onChangeRef.current = onChange;
  }, [onChange]);

  // Crear el mapa una sola vez
  useEffect(() => {
    if (!contRef.current || mapRef.current) return;
    const inicial = parseCoordinates(value);
    const map = L.map(contRef.current, { center: inicial || DEFAULT_CENTER, zoom: inicial ? 16 : 14 });
    L.tileLayer(OSM_URL, { maxZoom: 19, attribution: OSM_ATTRIBUTION }).addTo(map);
    map.on('click', (e: L.LeafletMouseEvent) => onChangeRef.current(fmt(e.latlng.lat, e.latlng.lng)));
    mapRef.current = map;
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(contRef.current);
    return () => {
      observer.disconnect();
      map.remove();
      mapRef.current = null;
      markerRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Mantener el pin sincronizado con el valor
  const lat = coords?.[0];
  const lng = coords?.[1];
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (lat === undefined || lng === undefined) {
      markerRef.current?.remove();
      markerRef.current = null;
      return;
    }
    if (!markerRef.current) {
      const marker = L.marker([lat, lng], { icon: pinIcon, draggable: true }).addTo(map);
      marker.on('dragend', () => {
        const p = marker.getLatLng();
        onChangeRef.current(fmt(p.lat, p.lng));
      });
      markerRef.current = marker;
    } else {
      markerRef.current.setLatLng([lat, lng]);
    }
  }, [lat, lng]);

  const irA = (c: [number, number]) => {
    onChange(fmt(c[0], c[1]));
    mapRef.current?.setView(c, 17);
  };

  const miUbicacion = () => {
    if (!navigator.geolocation) return alert('Su navegador no permite obtener la ubicación.');
    setLocalizando(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => { irA([pos.coords.latitude, pos.coords.longitude]); setLocalizando(false); },
      () => { setLocalizando(false); alert('No se pudo obtener la ubicación. Revise los permisos del navegador.'); },
      { timeout: 10000, enableHighAccuracy: true }
    );
  };

  const aplicarPegado = () => {
    const c = parseCoordinates(pegar || '');
    if (!c) return alert('No se encontraron coordenadas válidas en el texto pegado.');
    irA(c);
    setPegar(null);
  };

  const btn = 'px-2 py-1 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 hover:bg-blue-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 text-[10px] font-bold uppercase flex items-center gap-1 cursor-pointer';

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-end gap-1.5 p-2 rounded-xl bg-slate-100 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700">
        <button type="button" onClick={miUbicacion} disabled={localizando} className={btn} title="Usar mi ubicación actual">
          <Navigation className={`w-3 h-3 text-blue-600 ${localizando ? 'animate-spin' : ''}`} /> Mi ubicación
        </button>
        <button type="button" onClick={() => mapRef.current?.setView(DEFAULT_CENTER, 14)} className={btn} title="Centrar en La Paz">
          <RotateCcw className="w-3 h-3 text-slate-500" /> La Paz
        </button>
        <button type="button" onClick={() => setPegar(pegar === null ? '' : null)} className={btn} title="Pegar enlace de Google Maps o coordenadas">
          <Crosshair className="w-3 h-3 text-blue-600" /> Pegar coordenadas
        </button>
        {coords && (
          <a href={`https://www.google.com/maps?q=${coords[0]},${coords[1]}`} target="_blank" rel="noopener noreferrer" className={btn} title="Abrir en Google Maps">
            <ExternalLink className="w-3 h-3 text-emerald-600" /> Google Maps
          </a>
        )}
      </div>

      {pegar !== null && (
        <div className="flex gap-2 p-2 rounded-xl bg-blue-50 dark:bg-slate-800 border border-blue-200 dark:border-slate-700">
          <input
            value={pegar}
            onChange={(e) => setPegar(e.target.value)}
            placeholder="https://maps.google.com/... o -16.5000, -68.1500"
            className="flex-1 p-2 rounded-lg bg-white dark:bg-slate-900 border border-blue-200 dark:border-slate-700 text-xs text-slate-900 dark:text-slate-100"
          />
          <button type="button" onClick={aplicarPegado} className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs uppercase cursor-pointer">Aplicar</button>
        </div>
      )}

      <div className="relative rounded-2xl overflow-hidden border border-blue-200 dark:border-slate-700">
        <div ref={contRef} className={`w-full ${height} z-0`} />
        <div className="absolute bottom-2 left-2 z-[400] pointer-events-none px-2.5 py-1 rounded-lg bg-slate-900/80 text-white text-[10px] font-semibold uppercase flex items-center gap-1.5">
          <MapPin className="w-3 h-3 text-blue-400" /> Haga clic o arrastre el pin para fijar la ubicación
        </div>
      </div>
    </div>
  );
};

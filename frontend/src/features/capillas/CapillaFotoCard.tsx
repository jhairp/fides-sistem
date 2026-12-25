import React from 'react';
import { AlertTriangle, MapPin } from 'lucide-react';
import type { Capilla } from '../../domain/types';
import { CarruselFotos } from '../../components/common/CarruselFotos';
import { EditButton } from '../../components/common/TableButtons';
import { btnIcono } from '../partidas/utils';

interface Props {
  capilla: Capilla;
  estado: React.ReactNode; // botón activa/inactiva (o solo el texto, según el rol)
  onEditar?: () => void;
}

/** Tarjeta de una capilla con fotos: carrusel, nombre, estado y mapa. Sin fotos se usa la tarjeta con todos los datos. */
export const CapillaFotoCard: React.FC<Props> = ({ capilla: c, estado, onEditar }) => {
  const gps = c.coordenadas_gps || c.coordenadas;
  const falta = c.faltantes_calendario?.length ? `No visible para los feligreses. Falta: ${c.faltantes_calendario.join(', ').toLowerCase()}` : '';
  return (
    <div className="rounded-2xl overflow-hidden bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-sm flex flex-col">
      <CarruselFotos fotos={c.fotos || []} nombre={c.nombre} className="flex-1 min-h-56" />
      <div className="p-4 space-y-2">
        <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 uppercase">{c.nombre}</h3>
        <div className="flex items-center justify-between gap-2">
          {estado}
          <div className="flex items-center">
            {falta && (
              <span role="img" aria-label={falta} title={falta} className="w-9 h-9 inline-flex items-center justify-center text-amber-600 dark:text-amber-400">
                <AlertTriangle className="w-4.5 h-4.5" />
              </span>
            )}
            {gps && (
              <a href={`https://www.google.com/maps?q=${encodeURIComponent(gps)}`} target="_blank" rel="noopener noreferrer"
                title="Ver en el mapa" aria-label={`Ver ${c.nombre} en el mapa`} className={btnIcono}>
                <MapPin />
              </a>
            )}
            {onEditar && <EditButton title="Editar capilla" onClick={onEditar} />}
          </div>
        </div>
      </div>
    </div>
  );
};

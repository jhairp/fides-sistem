import React from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { MapPin } from 'lucide-react';
import type { CapillaPublica } from '../../domain/types';
import { verPendiente } from '../../services/publico';
import { useAuth } from '../../hooks/useAuth';
import { CarruselFotos } from '../../components/common/CarruselFotos';
import { Logo } from '../../components/common/Logo';
import { nombrePropio } from '../../utils/texto';
import { useCapillasPublicas } from './useCapillasPublicas';
import { direccionLegible } from './textos';
import { Cargando } from '../../components/common/Cargando';

const Cuadro: React.FC<{ capilla: CapillaPublica }> = ({ capilla: c }) => {
  const navigate = useNavigate();
  const nombre = nombrePropio(c.nombre);
  const ruta = `/calendario/${c.id}`;
  return (
    <li className="relative flex flex-col rounded-2xl overflow-hidden bg-white dark:bg-slate-900 border border-linea dark:border-slate-800">
      {c.fotos.length ? (
        // Por encima del enlace del cuadro, para poder pasar las fotos sin salir
        <CarruselFotos fotos={c.fotos} nombre={nombre} onFoto={() => navigate(ruta)} className="z-10 aspect-[4/3]" />
      ) : (
        <div className="aspect-[4/3] grid place-items-center bg-azul"><Logo variante="simbolo" tono="blanco" alt="" className="w-1/4" /></div>
      )}
      <div className="flex-1 flex flex-col p-5">
        <h2 className="font-titulo text-2xl font-extrabold text-balance line-clamp-2">
          <Link to={ruta} className="after:absolute after:inset-0">{nombre}</Link>
        </h2>
        {c.direccion && (
          <p className="mt-1.5 flex items-start gap-1.5 text-base text-gris dark:text-slate-400">
            <MapPin className="w-4 h-4 mt-0.5 shrink-0" /><span className="line-clamp-2">{direccionLegible(c.direccion)}</span>
          </p>
        )}
        <span aria-hidden="true" className="mt-auto pt-4 text-base font-semibold text-azul dark:text-blue-300">Ver capilla y reservar</span>
      </div>
    </li>
  );
};

/** Entrada de los feligreses, con o sin cuenta: un cuadro del mismo tamaño por capilla. */
export const CapillasPublicasFeature: React.FC = () => {
  const { user } = useAuth();
  const { capillas, fallo } = useCapillasPublicas();

  // Al volver de iniciar sesión se retoma el horario que había elegido
  const pendiente = user?.role === 'FELIGRES' ? verPendiente() : null;
  if (pendiente) return <Navigate to={`/calendario/${pendiente.capilla}/reservar`} replace />;

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="font-titulo text-[32px] sm:text-[44px] leading-none font-extrabold tracking-tight text-balance">Reserva tu misa</h1>
        <p className="mt-2 text-lg text-gris dark:text-slate-400">Elige una capilla para ver sus fotos, sus horarios y reservar.</p>
      </div>
      {!capillas ? <Cargando texto="Cargando capillas…" />
        : fallo ? <p role="alert" className="text-base font-medium text-anulada dark:text-rose-300">No se pudieron cargar las capillas. Revisa tu conexión y recarga la página.</p>
          : !capillas.length ? <p className="text-base text-gris dark:text-slate-400">Todavía no hay capillas con reservas en línea.</p>
            : (
              <ul className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 auto-rows-fr gap-5">
                {capillas.map((c) => <Cuadro key={c.id} capilla={c} />)}
              </ul>
            )}
    </div>
  );
};

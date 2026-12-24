import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeftRight, Bell, Check, CheckCircle2 } from 'lucide-react';
import type { Intercambio } from '../domain/types';
import { useAuth } from '../hooks/useAuth';
import { useIntercambios } from '../hooks/useIntercambios';
import { getRouteRoles, type UserRole } from '../utils/navigationConfig';
import { nombrePropio, oracion } from '../utils/texto';
import { hora } from '../features/eventos/calendario';
import { diaEnPalabras } from '../features/eventosAsignados/fechas';

const PANTALLA = '/eventos-asignados';

/** Campana: por ahora, los pedidos de intercambio entre sacerdotes y sus respuestas. */
export const NotificationCenter: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const navigate = useNavigate();
  const { user } = useAuth();
  const { recibidos, respuestas, marcarVistas } = useIntercambios(getRouteRoles(PANTALLA).includes(user?.role as UserRole));
  const total = recibidos.length + respuestas.length;

  const aviso = (i: Intercambio, texto: string) => (
    <button key={i.id} type="button" onClick={() => { setIsOpen(false); navigate(PANTALLA); }}
      className="w-full p-3.5 flex items-start gap-3 text-left hover:bg-bruma dark:hover:bg-slate-800 cursor-pointer">
      <ArrowLeftRight className="w-4.5 h-4.5 mt-0.5 shrink-0 text-azul dark:text-blue-300" />
      <span className="min-w-0 text-sm">
        <span className="block font-semibold">{texto}</span>
        <span className="block text-gris dark:text-slate-300">
          {oracion(i.evento.titulo)}. {diaEnPalabras(i.evento.fecha_hora_inicio)}, {hora(i.evento.fecha_hora_inicio)}
        </span>
      </span>
    </button>
  );

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="relative w-11 h-11 lg:w-10 lg:h-10 grid place-items-center rounded-lg text-white hover:bg-white/15 transition-colors cursor-pointer"
        title="Notificaciones"
        aria-label={total ? `Notificaciones: ${total} pendientes` : 'Notificaciones'}
        aria-expanded={isOpen}
      >
        <Bell className="w-5 h-5" />
        {total > 0 && (
          <span className="absolute top-0 right-0 flex items-center justify-center min-w-5 h-5 px-1 text-sm font-semibold text-white bg-anulada ring-2 ring-azul rounded-full">
            {total}
          </span>
        )}
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-3 w-80 text-texto dark:text-slate-100 max-w-[calc(100vw-2rem)] rounded-xl bg-white dark:bg-slate-900 border border-linea dark:border-slate-800 shadow-xl z-50 overflow-hidden">
          <div className="p-4 border-b border-linea dark:border-slate-800 flex items-center justify-between gap-3">
            <h2 className="font-titulo text-xl font-extrabold">Notificaciones</h2>
            {respuestas.length > 0 && (
              <button
                onClick={marcarVistas}
                className="min-h-9 text-sm font-semibold text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 px-2 rounded-lg transition-colors cursor-pointer flex items-center gap-1"
              >
                <Check className="w-3 h-3" /> Marcar leídas
              </button>
            )}
          </div>
          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
            {total === 0 && (
              <div className="p-8 text-center text-gris dark:text-slate-400 text-base flex flex-col items-center justify-center gap-2">
                <CheckCircle2 className="w-7 h-7 text-azul" />
                <span>No tienes notificaciones pendientes</span>
              </div>
            )}
            {recibidos.map((i) => aviso(i, `${nombrePropio(i.solicitante_nombre)} le pide celebrar un evento. Toque para responder.`))}
            {respuestas.map((i) => aviso(i, `${nombrePropio(i.destino_nombre)} ${i.estado === 'ACEPTADO' ? 'aceptó el intercambio' : 'no puede hacer el intercambio'}.`))}
          </div>
        </div>
      )}
    </div>
  );
};

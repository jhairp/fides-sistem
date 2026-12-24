import React, { useState } from 'react';
import { ArrowLeftRight, Check, X } from 'lucide-react';
import type { Intercambio } from '../../domain/types';
import { nombrePropio, oracion } from '../../utils/texto';
import { hora } from '../eventos/calendario';
import { diaEnPalabras } from './fechas';

interface Props {
  recibidos: Intercambio[];
  respuestas: Intercambio[];
  onResponder: (i: Intercambio, aceptar: boolean) => Promise<void>;
  onEntendido: () => void;
}

/** Lo que espera una respuesta del sacerdote, antes que su agenda. */
export const AvisosIntercambio: React.FC<Props> = ({ recibidos, respuestas, onResponder, onEntendido }) => {
  const [ocupado, setOcupado] = useState(false);
  const responder = (i: Intercambio, aceptar: boolean) => {
    setOcupado(true);
    onResponder(i, aceptar).finally(() => setOcupado(false));
  };
  return (
    <>
      {recibidos.map((i) => {
        const intenciones = i.evento.intenciones.filter((x) => x.intencion);
        return (
          <section key={i.id} className="p-4 sm:p-5 rounded-xl bg-white dark:bg-slate-900 ring-2 ring-inset ring-azul dark:ring-blue-400 text-base text-texto dark:text-slate-200 space-y-3">
            <h2 className="flex items-center gap-2 font-titulo text-xl font-extrabold text-texto dark:text-slate-100">
              <ArrowLeftRight className="w-5 h-5 shrink-0 text-azul dark:text-blue-300" />
              {nombrePropio(i.solicitante_nombre)} le pide que celebre este evento
            </h2>
            <p>
              <b>{oracion(i.evento.titulo)}</b><br />
              {diaEnPalabras(i.evento.fecha_hora_inicio)}, de {hora(i.evento.fecha_hora_inicio)} a {hora(i.evento.fecha_hora_fin)}<br />
              {nombrePropio(i.evento.capilla_nombre)}
            </p>
            {i.mensaje && <p className="p-3 rounded-lg bg-bruma dark:bg-slate-800">«{oracion(i.mensaje)}»</p>}
            {intenciones.length > 0 && <p className="text-sm text-gris dark:text-slate-400">Intenciones: {intenciones.map((x) => oracion(x.intencion)).join('; ')}</p>}
            <div className="flex flex-wrap gap-2">
              <button type="button" disabled={ocupado} onClick={() => responder(i, true)}
                className="min-h-11 px-5 text-base font-semibold rounded-lg bg-azul hover:bg-azul-fuerte disabled:opacity-50 text-white inline-flex items-center gap-2 cursor-pointer">
                <Check className="w-5 h-5" /> Sí, yo la celebro
              </button>
              <button type="button" disabled={ocupado} onClick={() => responder(i, false)}
                className="min-h-11 px-5 text-base font-semibold rounded-lg border border-borde-campo dark:border-slate-600 text-texto dark:text-slate-200 hover:bg-cielo dark:hover:bg-slate-800 disabled:opacity-50 inline-flex items-center gap-2 cursor-pointer">
                <X className="w-5 h-5" /> No puedo
              </button>
            </div>
          </section>
        );
      })}
      {respuestas.length > 0 && (
        <section role="status" className="p-4 rounded-xl bg-cielo dark:bg-slate-800 text-base text-texto dark:text-slate-200 flex flex-wrap items-center justify-between gap-3">
          <ul className="min-w-0 space-y-1">
            {respuestas.map((i) => (
              <li key={i.id}>
                <b>{nombrePropio(i.destino_nombre)} {i.estado === 'ACEPTADO' ? 'aceptó' : 'no puede'}.</b>{' '}
                {oracion(i.evento.titulo)}, {diaEnPalabras(i.evento.fecha_hora_inicio).toLowerCase()} a las {hora(i.evento.fecha_hora_inicio)}:{' '}
                {i.estado === 'ACEPTADO' ? 'ya no le toca a usted.' : 'le sigue tocando a usted.'}
              </li>
            ))}
          </ul>
          <button type="button" onClick={onEntendido} className="min-h-11 px-4 text-base font-semibold rounded-lg text-azul dark:text-blue-300 hover:bg-azul-suave dark:hover:bg-slate-700 cursor-pointer">Entendido</button>
        </section>
      )}
    </>
  );
};

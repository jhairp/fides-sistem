import React, { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import type { EventoAsignado } from '../../domain/types';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { mensajeErrorApi } from '../../services/bautismos';
import { eventosService } from '../../services/eventos';
import { nombrePropio, oracion } from '../../utils/texto';
import { estiloTipo, hora, sumarDias, ymd } from './calendario';

const DIAS_PERIODO = 30;
const fechaCorta = (d: Date) => d.toLocaleDateString('es-BO', { day: 'numeric', month: 'long' });

/** Misas y eventos que celebra el sacerdote de la cuenta, en cualquier capilla. Solo lectura. */
export const EventosAsignadosFeature: React.FC = () => {
  const [desde, setDesde] = useState(() => new Date());
  const [datos, setDatos] = useState<{ clave: string; eventos: EventoAsignado[]; error: string } | null>(null);
  const hasta = sumarDias(desde, DIAS_PERIODO - 1);
  const clave = ymd(desde);

  useEffect(() => {
    let vigente = true;
    const [a, m, d] = clave.split('-').map(Number);
    eventosService.asignados(clave, ymd(new Date(a, m - 1, d + DIAS_PERIODO - 1)))
      .then((eventos) => { if (vigente) setDatos({ clave, eventos, error: '' }); })
      .catch((err) => { if (vigente) setDatos({ clave, eventos: [], error: mensajeErrorApi(err, 'No se pudieron cargar sus eventos.') }); });
    return () => { vigente = false; };
  }, [clave]);

  const cargando = datos?.clave !== clave;
  const dias = new Map<string, EventoAsignado[]>();
  for (const e of cargando ? [] : datos.eventos) {
    const k = ymd(new Date(e.fecha_hora_inicio));
    dias.set(k, [...(dias.get(k) || []), e]);
  }
  const mover = (n: number) => setDesde((d) => sumarDias(d, n * DIAS_PERIODO));
  const flecha = 'w-10 h-10 grid place-items-center rounded-lg text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 cursor-pointer';

  return (
    <div className="space-y-4">
      <FeatureHeader title="Eventos asignados" description="Las misas y eventos que le toca celebrar, con sus intenciones."
        action={(
          <>
            <button type="button" onClick={() => mover(-1)} aria-label="30 días anteriores" className={flecha}><ChevronLeft className="w-5 h-5" /></button>
            <span className="text-sm font-semibold text-texto dark:text-slate-200">{fechaCorta(desde)} al {fechaCorta(hasta)}</span>
            <button type="button" onClick={() => mover(1)} aria-label="30 días siguientes" className={flecha}><ChevronRight className="w-5 h-5" /></button>
            {clave !== ymd(new Date()) && (
              <button type="button" onClick={() => setDesde(new Date())} className="px-3 py-2 text-sm font-semibold rounded-lg text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 cursor-pointer">Desde hoy</button>
            )}
          </>
        )} />
      {cargando && <p role="status" className="text-sm text-gris dark:text-slate-400">Cargando sus eventos...</p>}
      {!cargando && datos.error && <p role="alert" className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-sm text-rose-700 dark:text-rose-300">{datos.error}</p>}
      {!cargando && !datos.error && dias.size === 0 && (
        <p className="p-8 text-center rounded-xl bg-white dark:bg-slate-900 text-gris dark:text-slate-400">No tiene misas ni eventos asignados en estos días.</p>
      )}
      {[...dias].map(([dia, eventos]) => (
        <section key={dia} className="p-4 sm:p-5 rounded-xl bg-white dark:bg-slate-900">
          <h2 className="font-titulo text-xl font-extrabold text-texto dark:text-slate-100">
            {nombrePropio(new Date(eventos[0].fecha_hora_inicio).toLocaleDateString('es-BO', { weekday: 'long' }))}{' '}
            {fechaCorta(new Date(eventos[0].fecha_hora_inicio))}{dia === ymd(new Date()) && ' (hoy)'}
          </h2>
          <ul className="divide-y divide-linea dark:divide-slate-800">
            {eventos.map((e) => (
              <li key={e.id} className="py-3 flex gap-4">
                <span className="w-14 shrink-0 font-titulo text-xl font-bold text-texto dark:text-slate-100">{hora(e.fecha_hora_inicio)}</span>
                <div className="min-w-0 space-y-1">
                  <p className="flex flex-wrap items-center gap-2 text-base font-semibold text-texto dark:text-slate-100">
                    <span className={`w-2.5 h-2.5 rounded-full ${estiloTipo(e.tipo_codigo).punto}`} aria-hidden />
                    {oracion(e.titulo)}
                    {e.por_confirmar && <span className="px-2 py-0.5 rounded-md text-xs ring-1 ring-inset ring-borde-campo dark:ring-slate-600 text-gris dark:text-slate-400">Por confirmar: aún sin pago</span>}
                    {e.estado === 'CELEBRADO' && <span className="px-2 py-0.5 rounded-md text-xs bg-cielo text-azul-fuerte dark:bg-blue-950 dark:text-blue-200">Celebrado</span>}
                  </p>
                  <p className="text-sm text-gris dark:text-slate-400">{nombrePropio(e.capilla_nombre)}, hasta las {hora(e.fecha_hora_fin)}</p>
                  {e.intenciones.some((i) => i.intencion) && (
                    <ul className="text-sm text-texto dark:text-slate-200 list-disc pl-5">
                      {e.intenciones.filter((i) => i.intencion).map((i, n) => <li key={n}>{oracion(i.intencion)}</li>)}
                    </ul>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
};

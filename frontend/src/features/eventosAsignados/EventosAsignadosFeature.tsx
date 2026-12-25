import React, { useCallback, useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ArrowLeftRight, ChevronRight, MapPin } from 'lucide-react';
import type { EventoAsignado, Intercambio } from '../../domain/types';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useIntercambios } from '../../hooks/useIntercambios';
import { mensajeErrorApi } from '../../services/bautismos';
import { eventosService } from '../../services/eventos';
import { nombrePropio, oracion } from '../../utils/texto';
import { estiloTipo, hora, sumarDias, ymd } from '../eventos/calendario';
import { AvisosIntercambio } from './AvisosIntercambio';
import { EventoAsignadoModal } from './EventoAsignadoModal';
import { diaEnPalabras } from './fechas';
import { Cargando } from '../../components/common/Cargando';
import { Transicion } from '../../components/common/Transicion';

type Vista = 'proximos' | 'anteriores';
const DIAS_TRAMO = 60;

/** Tramo n de la vista: 60 días desde hoy hacia adelante o hacia atrás. Hoy está en las dos: lo separa la hora. */
const rango = (vista: Vista, n: number): [string, string] => {
  const hoy = new Date();
  return vista === 'proximos'
    ? [ymd(sumarDias(hoy, n * DIAS_TRAMO)), ymd(sumarDias(hoy, (n + 1) * DIAS_TRAMO - 1))]
    : [ymd(sumarDias(hoy, -(n + 1) * DIAS_TRAMO + 1)), ymd(sumarDias(hoy, -n * DIAS_TRAMO))];
};

const cuantasIntenciones = (e: EventoAsignado) => {
  const n = e.intenciones.filter((i) => i.intencion).length;
  return n === 0 ? 'Sin intenciones anotadas' : n === 1 ? '1 intención' : `${n} intenciones`;
};

const Marcas: React.FC<{ evento: EventoAsignado; nuevo: boolean }> = ({ evento: e, nuevo }) => (
  <>
    {nuevo && <span className="px-2 py-0.5 rounded-md text-sm font-semibold bg-azul text-white">Nuevo</span>}
    {e.por_confirmar && <span className="px-2 py-0.5 rounded-md text-sm font-semibold ring-1 ring-inset ring-borde-campo dark:ring-slate-600 text-gris dark:text-slate-400">Por confirmar</span>}
    {e.estado === 'CELEBRADO' && <span className="px-2 py-0.5 rounded-md text-sm font-semibold bg-cielo text-azul-fuerte dark:bg-blue-950 dark:text-blue-200">Celebrado</span>}
    {e.intercambio && (
      <span className="px-2 py-0.5 rounded-md text-sm font-semibold bg-cielo text-azul-fuerte dark:bg-blue-950 dark:text-blue-200 inline-flex items-center gap-1">
        <ArrowLeftRight className="w-3.5 h-3.5" /> Esperando a {nombrePropio(e.intercambio.sacerdote)}
      </span>
    )}
  </>
);

/** Misas y eventos que celebra el sacerdote de la cuenta, en cualquier capilla, y los intercambios con otros sacerdotes. */
export const EventosAsignadosFeature: React.FC = () => {
  const [vista, setVista] = useState<Vista>('proximos');
  const [tramos, setTramos] = useState(1);
  const [eventos, setEventos] = useState<EventoAsignado[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState('');
  const [abierto, setAbierto] = useState<EventoAsignado | null>(null);
  const { recibidos, respuestas, nuevos, actualizar, marcarVistas, marcarEventos } = useIntercambios(true);
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();
  // La campana abre el evento con `state`
  const navigate = useNavigate();
  const deCampana = (useLocation().state as { evento?: EventoAsignado } | null)?.evento;
  const detalle = abierto || deCampana;
  const sinVer = new Set(nuevos.map((e) => e.id));
  const porVer = detalle && sinVer.has(detalle.id) ? detalle.id : '';
  useEffect(() => { if (porVer) marcarEventos([porVer]); }, [porVer, marcarEventos]);
  // Si le registran un evento o si otro sacerdote acepta mientras la pantalla está abierta, la agenda se vuelve a cargar
  const novedades = [...respuestas, ...nuevos].map((x) => x.id).join();
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let vigente = true;
    Promise.all(Array.from({ length: tramos }, (_, n) => eventosService.asignados(...rango(vista, n))))
      .then((partes) => { if (vigente) { setEventos(partes.flat()); setError(''); } })
      .catch((err) => { if (vigente) setError(mensajeErrorApi(err, 'No se pudieron cargar sus eventos.')); })
      .finally(() => { if (vigente) setCargando(false); });
    return () => { vigente = false; };
  }, [vista, tramos, novedades, version]);

  const ver = (v: Vista) => {
    if (v === vista) return;
    setCargando(true);
    setEventos([]);
    setTramos(1);
    setVista(v);
  };
  const cerrar = useCallback(() => { setAbierto(null); navigate('.', { replace: true, state: null }); }, [navigate]);
  const refrescar = () => { setVersion((n) => n + 1); actualizar(); };

  const responder = async (i: Intercambio, aceptar: boolean) => {
    try {
      await eventosService.responderIntercambio(i.id, aceptar ? 'aceptar' : 'rechazar');
      triggerAlert(aceptar ? 'asignado' : 'editado', aceptar ? 'El evento ahora es suyo' : 'Le avisamos que no puede');
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'No se pudo responder.'), 5000);
    }
    refrescar();
  };

  const ahora = new Date();
  const ordenados = eventos.filter((e) => (new Date(e.fecha_hora_fin) > ahora) === (vista === 'proximos')).sort((a, b) => (vista === 'proximos' ? 1 : -1) * a.fecha_hora_inicio.localeCompare(b.fecha_hora_inicio));
  const siguiente = vista === 'proximos' ? ordenados.find((e) => e.estado === 'PROGRAMADO') : undefined;
  const dias = new Map<string, EventoAsignado[]>();
  for (const e of ordenados) {
    if (e === siguiente) continue;
    const k = ymd(new Date(e.fecha_hora_inicio));
    dias.set(k, [...(dias.get(k) || []), e]);
  }

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <FeatureHeader title="Eventos asignados" description="Las misas y eventos que le toca celebrar. Toque uno para ver sus detalles o intercambiarlo."
        action={(
          <div role="group" aria-label="Qué eventos ver" className="flex p-1 rounded-lg bg-cielo dark:bg-slate-800">
            {([['proximos', 'Próximos'], ['anteriores', 'Anteriores']] as const).map(([v, texto]) => (
              <button key={v} type="button" aria-pressed={vista === v} onClick={() => ver(v)}
                className={`min-h-10 px-4 rounded-md text-base font-semibold cursor-pointer ${vista === v ? 'bg-white dark:bg-slate-900 text-azul dark:text-blue-300 shadow-sm' : 'text-gris dark:text-slate-400'}`}>
                {texto}
              </button>
            ))}
          </div>
        )} />

      <AvisosIntercambio recibidos={recibidos} respuestas={respuestas} onResponder={responder} onEntendido={marcarVistas} />

      {error && <p role="alert" className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-base text-rose-700 dark:text-rose-300">{error}</p>}
      <Transicion clave={vista} className="space-y-4">
      {cargando && <Cargando texto="Cargando sus eventos…" />}
      {!cargando && !error && ordenados.length === 0 && (
        <p className="p-8 text-center text-base rounded-xl bg-white dark:bg-slate-900 text-gris dark:text-slate-400">
          {vista === 'proximos' ? 'No tiene misas ni eventos por celebrar en estos días.' : 'No celebró eventos en estos días.'}
        </p>
      )}

      {siguiente && (
        <button type="button" onClick={() => setAbierto(siguiente)}
          className="w-full text-left p-5 sm:p-6 rounded-xl bg-azul hover:bg-azul-fuerte text-white flex items-center gap-4 sm:gap-6 cursor-pointer transition-colors">
          <span className="font-titulo text-4xl sm:text-5xl font-extrabold">{hora(siguiente.fecha_hora_inicio)}</span>
          <span className="min-w-0 flex-1 text-base">
            <span className="block font-semibold">Lo próximo que celebra{sinVer.has(siguiente.id) && ' (nuevo)'}</span>
            <span className="block font-titulo text-2xl font-extrabold">{oracion(siguiente.titulo)}</span>
            <span className="block">{diaEnPalabras(siguiente.fecha_hora_inicio)}</span>
            <span className="block">{nombrePropio(siguiente.capilla_nombre)}. {cuantasIntenciones(siguiente)}</span>
            {siguiente.por_confirmar && <span className="block font-semibold">Por confirmar: la reserva aún no se pagó.</span>}
            {siguiente.intercambio && <span className="block font-semibold">Esperando a {nombrePropio(siguiente.intercambio.sacerdote)} para el intercambio.</span>}
          </span>
          <ChevronRight className="w-6 h-6 shrink-0" />
        </button>
      )}

      {[...dias].map(([dia, lista]) => (
        <section key={dia}>
          <h2 className="mb-2 font-titulo text-xl font-extrabold text-texto dark:text-slate-100">{diaEnPalabras(lista[0].fecha_hora_inicio)}</h2>
          <ul className="space-y-2">
            {lista.map((e) => (
              <li key={e.id}>
                <button type="button" onClick={() => setAbierto(e)}
                  className="w-full text-left p-4 rounded-xl bg-white dark:bg-slate-900 hover:ring-2 hover:ring-inset hover:ring-azul flex items-center gap-4 cursor-pointer text-base text-texto dark:text-slate-200">
                  <span className="w-16 shrink-0 font-titulo text-2xl font-extrabold">{hora(e.fecha_hora_inicio)}</span>
                  <span className="min-w-0 flex-1 space-y-0.5">
                    <span className="flex flex-wrap items-center gap-2 font-semibold text-texto dark:text-slate-100">
                      <span className={`w-2.5 h-2.5 rounded-full ${estiloTipo(e.tipo_codigo).punto}`} aria-hidden />
                      {oracion(e.titulo)} <Marcas evento={e} nuevo={sinVer.has(e.id)} />
                    </span>
                    <span className="flex items-center gap-1.5"><MapPin className="w-4 h-4 shrink-0 text-gris" /> {nombrePropio(e.capilla_nombre)}</span>
                    <span className="block text-sm text-gris dark:text-slate-400">{cuantasIntenciones(e)}</span>
                  </span>
                  <ChevronRight className="w-5 h-5 shrink-0 text-gris" />
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}

      </Transicion>

      {!cargando && !error && (
        <button type="button" onClick={() => setTramos((n) => n + 1)}
          className="min-h-11 px-4 mx-auto block text-base font-semibold rounded-lg text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 cursor-pointer">
          {vista === 'proximos' ? 'Ver más adelante' : 'Ver más atrás'}
        </button>
      )}

      {detalle && (
        <EventoAsignadoModal key={detalle.id} evento={detalle} onClose={cerrar}
          onCambio={(mensaje) => { cerrar(); triggerAlert('editado', mensaje); refrescar(); }} />
      )}
    </div>
  );
};

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { CalendarDays, ChevronLeft, ChevronRight, Inbox, Plus } from 'lucide-react';
import type { BloqueoCalendario, Capilla, EventoLiturgico, EventoPayload, MetodoPago, Persona, Reserva } from '../../domain/types';
import { eventosService, horariosService, reservasService } from '../../services/eventos';
import { institucionService } from '../../services/institucion';
import { partidasService } from '../../services/partidas';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { MESES, diasDelMes, estiloTipo, lunes, sumarDias, ymd } from './calendario';
import { VistaAgenda, VistaMes, VistaSemana } from './VistasCalendario';
import { EventoDetalleModal, EventoFormModal } from './EventoModales';
import type { ReservaInicial } from './EventoModales';
import { SolicitudesPanel } from './components/SolicitudesPanel';
import { SelectBuscador } from '../../components/common/SelectBuscador';

type Vista = 'mes' | 'semana' | 'agenda';
// Solo ergonomía: el backend valida roles y jurisdicción
const ROLES_ESCRITURA = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR', 'SACERDOTE', 'SECRETARIO'];
const ROLES_GOBIERNO = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];

const rango = (vista: Vista, ref: Date): [Date, Date] => {
  if (vista === 'semana') return [lunes(ref), sumarDias(lunes(ref), 6)];
  if (vista === 'agenda') return [new Date(ref.getFullYear(), ref.getMonth(), 1), new Date(ref.getFullYear(), ref.getMonth() + 1, 0)];
  const dias = diasDelMes(ref);
  return [dias[0], dias[41]];
};

export const EventosFeature: React.FC = () => {
  const { user } = useAuth();
  const tiene = (roles: string[]) => !!user && (user.is_superuser || roles.includes(user.role || ''));
  const puedeEscribir = tiene(ROLES_ESCRITURA);
  const puedeCancelar = tiene(ROLES_GOBIERNO);

  const [vista, setVista] = useState<Vista>('mes');
  const [ref, setRef] = useState(() => new Date());
  const [eventos, setEventos] = useState<EventoLiturgico[]>([]);
  const [bloqueos, setBloqueos] = useState<BloqueoCalendario[]>([]);
  const [solicitudes, setSolicitudes] = useState<Reserva[]>([]);
  const [verSolicitudes, setVerSolicitudes] = useState(false);
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [sacerdotes, setSacerdotes] = useState<Persona[]>([]);
  const [filtroCapilla, setFiltroCapilla] = useState('');
  const [filtroTipo, setFiltroTipo] = useState('');
  const [loading, setLoading] = useState(true);
  const [detalle, setDetalle] = useState<EventoLiturgico | null>(null);
  const [form, setForm] = useState<{ evento: EventoLiturgico | null; dia: Date } | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const [desde, hasta] = rango(vista, ref);
  const clave = `${ymd(desde)}_${ymd(hasta)}`;

  const cargar = useCallback(() => {
    const [d, h] = clave.split('_');
    // Los bloqueos son solo informativos: si fallan, el calendario se muestra igual
    horariosService.bloqueos(d, h, filtroCapilla).then(setBloqueos).catch(() => setBloqueos([]));
    // Bandeja: solicitudes sin pago desde hoy (no salen en el calendario)
    if (puedeEscribir) {
      reservasService.listar({ estado: 'SOLICITADA', capilla: filtroCapilla || undefined, desde: ymd(new Date()) })
        .then(setSolicitudes).catch(() => setSolicitudes([]));
    }
    return eventosService.listar(d, h, filtroCapilla)
      .then(setEventos)
      .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LOS EVENTOS'), 3000))
      .finally(() => setLoading(false));
  }, [clave, filtroCapilla, triggerAlert, puedeEscribir]);
  useEffect(() => { cargar(); }, [cargar]);

  useEffect(() => {
    if (!puedeEscribir) return;
    institucionService.getCapillas().then((c) => setCapillas(c.filter((x) => x.estado === 'ACTIVA'))).catch(() => setCapillas([]));
    partidasService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));
  }, [puedeEscribir]);

  const visibles = useMemo(() => (filtroTipo ? eventos.filter((e) => e.tipo_codigo === filtroTipo) : eventos), [eventos, filtroTipo]);
  // Leyenda: los tipos presentes en el periodo (el catálogo es dinámico)
  const tiposPresentes = useMemo(
    () => [...new Map(eventos.map((e) => [e.tipo_codigo, e.tipo_nombre])).entries()].sort((a, b) => a[1].localeCompare(b[1])),
    [eventos]);
  const proximos = useMemo(() => eventos.filter((e) => e.estado === 'PROGRAMADO' && new Date(e.fecha_hora_inicio) >= new Date()).length, [eventos]);

  const mover = (n: number) =>
    setRef((r) => (vista === 'semana' ? sumarDias(r, 7 * n) : new Date(r.getFullYear(), r.getMonth() + n, 1)));

  const titulo = vista === 'semana'
    ? `${desde.getDate()} ${MESES[desde.getMonth()].slice(0, 3)} – ${hasta.getDate()} ${MESES[hasta.getMonth()].slice(0, 3)} ${hasta.getFullYear()}`
    : `${MESES[ref.getMonth()]} ${ref.getFullYear()}`;

  const ejecutar = async (accion: () => Promise<unknown>, ok: Parameters<typeof triggerAlert>[0], msg: string) => {
    setGuardando(true);
    setError('');
    try {
      await accion();
      triggerAlert(ok, msg);
      setForm(null);
      setDetalle(null);
      cargar();
    } catch (err) {
      const m = mensajeErrorApi(err, 'NO SE PUDO GUARDAR EL EVENTO');
      if (form) setError(m); else triggerAlert('error', m, 4000);
    } finally {
      setGuardando(false);
    }
  };

  // Con primera reserva: se crea el evento, la reserva y, si hay, el pago inicial
  const crearConReserva = async (p: EventoPayload, ini: ReservaInicial) => {
    const ev = await eventosService.crear(p);
    const r = await reservasService.crear({
      evento: ev.id, solicitante_nombre: ini.solicitante_nombre, solicitante_telefono: ini.solicitante_telefono,
      intencion: ini.intencion, cantidad: ini.cantidad || 1, origen: 'PRESENCIAL',
    });
    if (Number(ini.monto) > 0) await reservasService.pagar(r.id, { monto: ini.monto, metodo: ini.metodo as MetodoPago, nro_recibo: ini.nro_recibo });
  };
  const guardar = (p: EventoPayload, ini?: ReservaInicial) =>
    form?.evento
      ? ejecutar(() => eventosService.editar(form.evento!.id, p), 'editado', 'EVENTO ACTUALIZADO')
      : ini
        ? ejecutar(() => crearConReserva(p, ini), 'creado', Number(ini.monto) > 0 ? 'EVENTO Y RESERVA REGISTRADOS' : 'EVENTO REGISTRADO; LA RESERVA QUEDÓ EN SOLICITUDES PENDIENTES')
        : ejecutar(() => eventosService.crear(p), 'creado', 'EVENTO PROGRAMADO');
  const cambioReservas = (m: string) => { triggerAlert('editado', m); cargar(); };

  const nuevo = puedeEscribir && capillas.length ? (dia: Date) => { setError(''); setForm({ evento: null, dia }); } : undefined;
  const props = { ref_: ref, eventos: visibles, onEvento: setDetalle, onNuevo: nuevo, bloqueos };

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="CALENDARIO LITÚRGICO"
        description={`Misas, intenciones y celebraciones de sus capillas. ${proximos} evento(s) próximos en este periodo.`}
        icon={CalendarDays}
        action={nuevo ? (
          <button onClick={() => nuevo(new Date())} className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs uppercase tracking-wider shadow-md flex items-center gap-2 cursor-pointer">
            <Plus className="w-4 h-4" /> NUEVO EVENTO
          </button>
        ) : undefined}
      />

      <div className="flex flex-wrap items-center gap-2 p-2 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <div className="flex items-center gap-1">
          <button onClick={() => mover(-1)} className="p-2 rounded-xl hover:bg-blue-50 dark:hover:bg-slate-800 cursor-pointer" title="Anterior"><ChevronLeft className="w-4 h-4" /></button>
          <button onClick={() => setRef(new Date())} className="px-3 py-1.5 rounded-xl text-[11px] font-black text-blue-700 dark:text-blue-300 hover:bg-blue-50 dark:hover:bg-slate-800 cursor-pointer">HOY</button>
          <button onClick={() => mover(1)} className="p-2 rounded-xl hover:bg-blue-50 dark:hover:bg-slate-800 cursor-pointer" title="Siguiente"><ChevronRight className="w-4 h-4" /></button>
        </div>
        <h2 className="text-sm font-black text-slate-900 dark:text-slate-100 min-w-48">{titulo}</h2>
        <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-0.5 ml-auto">
          {(['mes', 'semana', 'agenda'] as Vista[]).map((v) => (
            <button key={v} onClick={() => setVista(v)} className={`px-3 py-1.5 rounded-lg text-[10px] font-black uppercase cursor-pointer transition-all ${vista === v ? 'bg-white dark:bg-slate-900 text-blue-700 dark:text-blue-300 shadow' : 'text-slate-500'}`}>{v}</button>
          ))}
        </div>
        {puedeEscribir && (
          <button onClick={() => setVerSolicitudes((v) => !v)} title="Solicitudes sin pago"
            className={`px-3 py-1.5 rounded-xl text-[11px] font-black flex items-center gap-1.5 cursor-pointer ${verSolicitudes ? 'bg-amber-500 text-slate-950' : 'text-amber-700 dark:text-amber-300 hover:bg-amber-50 dark:hover:bg-slate-800'}`}>
            <Inbox className="w-4 h-4" /> SOLICITUDES ({solicitudes.length})
          </button>
        )}
        {capillas.length > 1 && (
          <div className="min-w-56">
            <SelectBuscador value={filtroCapilla} onChange={setFiltroCapilla} placeholder="TODAS LAS CAPILLAS" opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))}
              className="w-full p-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-[11px] font-bold uppercase" />
          </div>
        )}
      </div>

      <div className="flex flex-wrap gap-1.5">
        {tiposPresentes.map(([t, nombre]) => (
          <button key={t} onClick={() => setFiltroTipo(filtroTipo === t ? '' : t)}
            className={`flex items-center gap-1.5 px-2 py-1 rounded-full text-[10px] font-black cursor-pointer transition-all border ${filtroTipo === t ? estiloTipo(t).chip : 'border-transparent text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800'} ${filtroTipo && filtroTipo !== t ? 'opacity-40' : ''}`}>
            <span className={`w-2 h-2 rounded-full ${estiloTipo(t).punto}`} /> {nombre}
          </button>
        ))}
      </div>

      {verSolicitudes && (
        <SolicitudesPanel solicitudes={solicitudes} puedeAnular={puedeCancelar} onCerrar={() => setVerSolicitudes(false)} onCambio={cambioReservas} />
      )}

      <div className="flex flex-wrap items-center gap-3 text-[10px] font-black text-slate-500">
        <span className="flex items-center gap-1.5"><span className="w-4 h-3 rounded border bg-blue-100 border-blue-300" /> PAGADO O CELEBRACIÓN DE LA PARROQUIA</span>
        <span className="flex items-center gap-1.5"><span className="w-4 h-3 rounded border-2 border-dashed bg-blue-100 border-blue-300 opacity-60" /> PAGO PARCIAL</span>
        <span className="flex items-center gap-1.5"><span className="w-4 h-3 rounded bg-slate-300 dark:bg-slate-700" /> BLOQUEADO</span>
      </div>

      {loading ? (
        <p className="p-12 text-center text-xs font-bold uppercase text-slate-500">Cargando calendario...</p>
      ) : (
        <AnimatePresence mode="wait">
          <motion.div key={`${vista}-${clave}`} initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }} transition={{ duration: 0.2 }}>
            {vista === 'mes' && <VistaMes {...props} />}
            {vista === 'semana' && <VistaSemana {...props} />}
            {vista === 'agenda' && <VistaAgenda {...props} />}
          </motion.div>
        </AnimatePresence>
      )}

      {detalle && (
        <EventoDetalleModal
          evento={detalle}
          puedeEditar={puedeEscribir}
          puedeCancelar={puedeCancelar}
          onReservas={cambioReservas}
          ocupado={guardando}
          onClose={() => setDetalle(null)}
          onEditar={() => { setError(''); setForm({ evento: detalle, dia: new Date(detalle.fecha_hora_inicio) }); setDetalle(null); }}
          onCelebrado={() => ejecutar(() => eventosService.editar(detalle.id, { estado: 'CELEBRADO' }), 'activo', 'EVENTO MARCADO COMO CELEBRADO')}
          onCancelar={(m) => ejecutar(() => eventosService.cancelar(detalle.id, m), 'inactivo', 'EVENTO CANCELADO')}
        />
      )}
      {form && (
        <EventoFormModal evento={form.evento} dia={form.dia} capillas={capillas} sacerdotes={sacerdotes} guardando={guardando} error={error} onClose={() => setForm(null)} onSubmit={guardar} />
      )}
    </div>
  );
};

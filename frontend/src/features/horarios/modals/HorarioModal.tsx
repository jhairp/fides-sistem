import React, { useState } from 'react';
import { AlertTriangle, Ban, CalendarClock, Church, Clock, Power, Save, X } from 'lucide-react';
import type {
  BloqueoCalendario, ClaseHorario, EventoLiturgico, EventoQueImpide, HorarioAtencion, HorarioMisa, MotivoBloqueo, TipoEventoCapilla,
} from '../../../domain/types';
import type { ActionOverlayType } from '../../../components/common/ActionOverlay';
import { horariosService } from '../../../services/eventos';
import { mensajeErrorApi } from '../../../services/bautismos';
import { SelectBuscador } from '../../../components/common/SelectBuscador';
import { Fondo } from '../../eventos/EventoModales';
import { CAJA_MODAL, DIAS_LARGOS, bs, hora, ymd } from '../../eventos/calendario';
import { inputCls, labelCls } from '../../partidas/utils';
import { NOMBRE_CLASE, corto, hhmm, validarBloqueo, validarFranja, validarMisa } from '../horarios';
import type { Pieza } from '../horarios';

export type ModoModal =
  /** clases: qué se puede crear (calendario = solo cancelaciones; horario permanente = franja o misa) */
  | { tipo: 'nuevo'; inicio: Date; fin: Date; conflictos: Pieza[]; clases: Clase[]; descripcion?: string }
  | { tipo: 'franja'; fila: HorarioAtencion }
  | { tipo: 'misa'; fila: HorarioMisa }
  | { tipo: 'bloqueo'; fila: BloqueoCalendario };

export type Clase = 'franja' | 'misa' | 'bloqueo';

interface Props {
  modo: ModoModal;
  capilla: string;
  capillaNombre: string;
  esAdmin: boolean;
  franjas: HorarioAtencion[];
  ofertas: TipoEventoCapilla[];
  eventos: EventoLiturgico[];
  onClose: () => void;
  onGuardado: (tipo: ActionOverlayType, mensaje: string) => void;
}

const MOTIVOS: MotivoBloqueo[] = ['CANCELACION', 'FERIADO', 'RETIRO', 'MANTENIMIENTO', 'OTRO'];
const finDeDia = (d: Date) => (hhmm(d) === '00:00' ? new Date(d.getTime() - 60000) : d);
const diaDe = (d: Date) => (d.getDay() + 6) % 7;
const local = (d: Date) => `${ymd(d)}T${hhmm(d)}`;
const btnSecundario = 'px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer';
const btnGuardar = 'px-5 py-2 text-sm font-bold rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white shadow-md flex items-center gap-2 cursor-pointer';

/** Crear (desde la selección del calendario) o editar una franja, una misa fija o un bloqueo. */
export const HorarioModal: React.FC<Props> = ({ modo, capilla, capillaNombre, esAdmin, franjas, ofertas, eventos, onClose, onGuardado }) => {
  const nuevo = modo.tipo === 'nuevo';
  // Al editar no hay selección: los formularios de las otras clases parten de ahora (antes fallaba con null)
  const ini = nuevo ? modo.inicio : new Date();
  const fin = nuevo ? modo.fin : new Date(ini.getTime() + 3600000);
  const [clase, setClase] = useState<Clase>(nuevo ? modo.clases[0] : modo.tipo);
  const fila = nuevo ? null : modo.fila;

  const f0 = modo.tipo === 'franja' ? modo.fila : null;
  const [franja, setFranja] = useState({
    dia_semana: f0 ? f0.dia_semana : diaDe(ini),
    hora_inicio: f0 ? corto(f0.hora_inicio) : hhmm(ini),
    hora_fin: f0 ? corto(f0.hora_fin) : (hhmm(fin) === '00:00' ? '23:59' : hhmm(fin)),
    clase: (f0 ? f0.clase : 'ATENCION') as ClaseHorario,
  });

  const m0 = modo.tipo === 'misa' ? modo.fila : null;
  const [misa, setMisa] = useState({
    dia_semana: m0 ? m0.dia_semana : diaDe(ini),
    hora: m0 ? corto(m0.hora) : hhmm(ini),
    tipo_evento_capilla: m0?.tipo_evento_capilla || '',
    precio_intencion: m0?.precio_intencion || '',
    vigente_desde: m0?.vigente_desde || ymd(new Date()),
    vigente_hasta: m0?.vigente_hasta || '',
  });

  const b0 = modo.tipo === 'bloqueo' ? modo.fila : null;
  const [bloqueo, setBloqueo] = useState({
    parroquia: b0 ? b0.capilla === null : false,
    inicio: b0 ? local(new Date(b0.inicio)) : local(ini),
    fin: b0 ? local(new Date(b0.fin)) : local(finDeDia(fin)),
    motivo: (b0?.motivo || 'CANCELACION') as MotivoBloqueo,
    descripcion: b0?.descripcion || (nuevo && modo.descripcion) || '',
  });
  // Día completo: de 00:00 del primer día a 23:59 del último
  const [diaCompleto, setDiaCompleto] = useState(() => bloqueo.inicio.endsWith('T00:00') && bloqueo.fin.endsWith('T23:59'));
  const fechaDe = (v: string) => v.slice(0, 10);
  const setDias = (desde: string, hasta: string) => setBloqueo({ ...bloqueo, inicio: `${desde}T00:00`, fin: `${hasta < desde ? desde : hasta}T23:59` });

  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const [impiden, setImpiden] = useState<EventoQueImpide[]>([]);

  const oferta = ofertas.find((o) => o.id === misa.tipo_evento_capilla);
  const vb = validarBloqueo(bloqueo.inicio, bloqueo.fin, eventos, bloqueo.parroquia ? null : capilla);
  const errores = clase === 'franja'
    ? validarFranja(franja, franjas, f0?.id)
    : clase === 'misa'
      ? [...(misa.tipo_evento_capilla ? [] : ['ELIJA EL TIPO DE MISA.']), ...validarMisa({ ...misa, duracion: oferta?.duracion_efectiva || 60 }, franjas)]
      : vb.errores;
  const activo = !fila || ('estado' in fila && fila.estado === 'ACTIVO');

  const ejecutar = async (accion: () => Promise<unknown>, tipo: ActionOverlayType, mensaje: string) => {
    setGuardando(true);
    setError('');
    setImpiden([]);
    try {
      await accion();
      onGuardado(tipo, mensaje);
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR'));
      const lista = (err as { response?: { data?: { eventos?: EventoQueImpide[] } } })?.response?.data?.eventos;
      if (lista) setImpiden(lista);
    } finally {
      setGuardando(false);
    }
  };

  const guardar = (e: React.FormEvent) => {
    e.preventDefault();
    if (errores.length) return;
    if (clase === 'franja') {
      ejecutar(() => horariosService.guardarAtencion({ ...franja, capilla }, f0?.id), f0 ? 'editado' : 'creado', f0 ? 'FRANJA ACTUALIZADA' : 'FRANJA REGISTRADA');
    } else if (clase === 'misa') {
      ejecutar(() => horariosService.guardarMisa({
        ...misa, capilla, precio_intencion: misa.precio_intencion || null, vigente_hasta: misa.vigente_hasta || null,
      }, m0?.id), m0 ? 'editado' : 'creado', m0 ? 'MISA ACTUALIZADA' : 'MISA AGREGADA A LA GRILLA');
    } else {
      ejecutar(() => horariosService.guardarBloqueo({
        capilla: bloqueo.parroquia ? null : capilla, motivo: bloqueo.motivo, descripcion: bloqueo.descripcion,
        inicio: new Date(bloqueo.inicio).toISOString(), fin: new Date(bloqueo.fin).toISOString(),
      }, b0?.id), b0 ? 'editado' : 'creado', b0 ? 'BLOQUEO ACTUALIZADO' : 'BLOQUEO REGISTRADO');
    }
  };

  const darDeBaja = () => {
    if (f0) ejecutar(() => horariosService.cambiarEstadoAtencion(f0), f0.estado === 'ACTIVO' ? 'inactivo' : 'activo', f0.estado === 'ACTIVO' ? 'FRANJA DADA DE BAJA' : 'FRANJA REACTIVADA');
    if (m0) ejecutar(() => horariosService.cambiarEstadoMisa(m0), m0.estado === 'ACTIVO' ? 'inactivo' : 'activo', m0.estado === 'ACTIVO' ? 'MISA DADA DE BAJA' : 'MISA REACTIVADA');
    if (b0) ejecutar(() => horariosService.anularBloqueo(b0.id), 'inactivo', 'BLOQUEO ANULADO');
  };

  // Párroco y rector no editan bloqueos de toda la parroquia (el backend lo impide igual)
  const soloLectura = !!b0 && b0.capilla === null && !esAdmin;
  const titulo = { franja: 'HORARIO DE ATENCIÓN', misa: 'MISA FIJA', bloqueo: 'CANCELACIÓN O BLOQUEO' }[clase];

  return (
    <Fondo>
      <form onSubmit={guardar} className={CAJA_MODAL}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-base text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <CalendarClock className="w-5 h-5 text-blue-600" /> {nuevo ? 'NUEVO' : 'EDITAR'} {titulo}
            </h3>
            <p className="text-slate-400 mt-0.5">{capillaNombre}{nuevo ? ` · ${DIAS_LARGOS[diaDe(ini)]} ${hhmm(ini)}–${hhmm(fin)}` : ''}</p>
          </div>
          <button type="button" onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-5 h-5" /></button>
        </div>

        {nuevo && modo.clases.length > 1 && (
          <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-0.5">
            {([['franja', 'ATENCIÓN / DESCANSO', Clock], ['misa', 'MISA FIJA', Church], ['bloqueo', 'BLOQUEO', Ban]] as const).filter(([c]) => modo.clases.includes(c)).map(([c, t, Icono]) => (
              <button key={c} type="button" onClick={() => setClase(c)}
                className={`flex-1 flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-[10px] font-black cursor-pointer transition-all ${clase === c ? 'bg-white dark:bg-slate-900 text-blue-700 dark:text-blue-300 shadow' : 'text-slate-500'}`}>
                <Icono className="w-3.5 h-3.5" /> {t}
              </button>
            ))}
          </div>
        )}

        {nuevo && modo.conflictos.length > 0 && clase !== 'bloqueo' && (
          <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-amber-800 dark:text-amber-300 space-y-1">
            <p className="flex items-center gap-1.5"><AlertTriangle className="w-4 h-4" /> LA SELECCIÓN CRUZA:</p>
            {modo.conflictos.map((p) => <p key={p.id} className="font-mono">{hhmm(p.inicio)}–{hhmm(p.fin)} · {p.etiqueta}</p>)}
          </div>
        )}

        {clase === 'franja' && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div>
              <label className={labelCls}>DÍA</label>
              <select className={inputCls} value={franja.dia_semana} onChange={(e) => setFranja({ ...franja, dia_semana: Number(e.target.value) })}>
                {DIAS_LARGOS.map((d, i) => <option key={d} value={i}>{d}</option>)}
              </select>
            </div>
            <div>
              <label className={labelCls}>DESDE *</label>
              <input type="time" required className={inputCls} value={franja.hora_inicio} onChange={(e) => setFranja({ ...franja, hora_inicio: e.target.value })} />
            </div>
            <div>
              <label className={labelCls}>HASTA *</label>
              <input type="time" required className={inputCls} value={franja.hora_fin} onChange={(e) => setFranja({ ...franja, hora_fin: e.target.value })} />
            </div>
            <div>
              <label className={labelCls}>CLASE</label>
              <select className={inputCls} value={franja.clase} onChange={(e) => setFranja({ ...franja, clase: e.target.value as ClaseHorario })}>
                <option value="ATENCION">ATENCIÓN</option>
                <option value="DESCANSO">DESCANSO / ALMUERZO</option>
                <option value="OCASIONAL">{NOMBRE_CLASE.OCASIONAL}</option>
              </select>
            </div>
          </div>
        )}

        {clase === 'misa' && (
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            <div>
              <label className={labelCls}>DÍA</label>
              <select className={inputCls} value={misa.dia_semana} onChange={(e) => setMisa({ ...misa, dia_semana: Number(e.target.value) })}>
                {DIAS_LARGOS.map((d, i) => <option key={d} value={i}>{d}</option>)}
              </select>
            </div>
            <div>
              <label className={labelCls}>HORA *</label>
              <input type="time" required className={inputCls} value={misa.hora} onChange={(e) => setMisa({ ...misa, hora: e.target.value })} />
            </div>
            <div>
              <label className={labelCls}>TIPO DE MISA *</label>
              <SelectBuscador required value={misa.tipo_evento_capilla} onChange={(v) => setMisa({ ...misa, tipo_evento_capilla: v })} className={inputCls}
                placeholder="SELECCIONE" opciones={ofertas.map((o) => ({ value: o.id, label: `${o.tipo_nombre} · ${bs(o.precio)}` }))} />
            </div>
            <div>
              <label className={labelCls}>PRECIO ESPECIAL (BS)</label>
              <input type="number" min="0" step="0.5" className={inputCls} placeholder={oferta ? bs(oferta.precio) : 'OPCIONAL'} value={misa.precio_intencion}
                onChange={(e) => setMisa({ ...misa, precio_intencion: e.target.value })} />
            </div>
            <div>
              <label className={labelCls}>VIGENTE DESDE</label>
              <input type="date" required className={inputCls} value={misa.vigente_desde} onChange={(e) => setMisa({ ...misa, vigente_desde: e.target.value })} />
            </div>
            <div>
              <label className={labelCls}>VIGENTE HASTA</label>
              <input type="date" className={inputCls} value={misa.vigente_hasta} onChange={(e) => setMisa({ ...misa, vigente_hasta: e.target.value })} />
            </div>
          </div>
        )}

        {clase === 'bloqueo' && (
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>ALCANCE</label>
              <select className={inputCls} disabled={soloLectura} value={bloqueo.parroquia ? 'parroquia' : 'capilla'} onChange={(e) => setBloqueo({ ...bloqueo, parroquia: e.target.value === 'parroquia' })}>
                <option value="capilla">{capillaNombre || 'ESTA CAPILLA'}</option>
                {(esAdmin || bloqueo.parroquia) && <option value="parroquia">TODA LA PARROQUIA</option>}
              </select>
            </div>
            <div>
              <label className={labelCls}>MOTIVO</label>
              <select className={inputCls} disabled={soloLectura} value={bloqueo.motivo} onChange={(e) => setBloqueo({ ...bloqueo, motivo: e.target.value as MotivoBloqueo })}>
                {MOTIVOS.map((m) => <option key={m} value={m}>{m}</option>)}
              </select>
            </div>
            <label className="col-span-2 flex items-center gap-2 cursor-pointer text-slate-700 dark:text-slate-300">
              <input type="checkbox" disabled={soloLectura} checked={diaCompleto} className="w-4 h-4 accent-blue-600"
                onChange={(e) => { setDiaCompleto(e.target.checked); if (e.target.checked) setDias(fechaDe(bloqueo.inicio), fechaDe(bloqueo.fin)); }} />
              DÍA COMPLETO (00:00 A 23:59)
            </label>
            {diaCompleto ? (
              <>
                <div>
                  <label className={labelCls}>FECHA *</label>
                  <input type="date" required disabled={soloLectura} className={inputCls} value={fechaDe(bloqueo.inicio)} onChange={(e) => setDias(e.target.value, fechaDe(bloqueo.fin))} />
                </div>
                <div>
                  <label className={labelCls}>HASTA LA FECHA</label>
                  <input type="date" required disabled={soloLectura} className={inputCls} value={fechaDe(bloqueo.fin)} onChange={(e) => setDias(fechaDe(bloqueo.inicio), e.target.value)} />
                </div>
              </>
            ) : (
              <>
                <div>
                  <label className={labelCls}>DESDE *</label>
                  <input type="datetime-local" required disabled={soloLectura} className={inputCls} value={bloqueo.inicio} onChange={(e) => setBloqueo({ ...bloqueo, inicio: e.target.value })} />
                </div>
                <div>
                  <label className={labelCls}>HASTA *</label>
                  <input type="datetime-local" required disabled={soloLectura} className={inputCls} value={bloqueo.fin} onChange={(e) => setBloqueo({ ...bloqueo, fin: e.target.value })} />
                </div>
              </>
            )}
            <div className="col-span-2">
              <label className={labelCls}>DESCRIPCIÓN</label>
              <input maxLength={200} disabled={soloLectura} className={inputCls} value={bloqueo.descripcion} onChange={(e) => setBloqueo({ ...bloqueo, descripcion: e.target.value.toUpperCase() })} />
            </div>
          </div>
        )}

        {clase === 'bloqueo' && vb.choques.length > 0 && impiden.length === 0 && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 space-y-1">
            <p className="flex items-center gap-1.5"><AlertTriangle className="w-4 h-4" /> HAY EVENTOS PROGRAMADOS EN ESE RANGO; REPROGRAMELOS O CANCÉLELOS ANTES DE BLOQUEAR:</p>
            {vb.choques.map((ev) => <p key={ev.id} className="font-mono">{ymd(new Date(ev.fecha_hora_inicio))} {hora(ev.fecha_hora_inicio)} · {ev.tipo_nombre} · {ev.capilla_nombre}</p>)}
          </div>
        )}
        {errores.length > 0 && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 space-y-1">
            {errores.map((m) => <p key={m} className="flex items-center gap-1.5"><AlertTriangle className="w-4 h-4 shrink-0" /> {m}</p>)}
          </div>
        )}
        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 space-y-1">
            <p>{error}</p>
            {impiden.map((ev) => <p key={ev.id} className="font-mono">{ev.fecha} {ev.hora} · {ev.tipo} · {ev.capilla}</p>)}
          </div>
        )}

        <div className="flex flex-wrap justify-between gap-2">
          <div>
            {fila && !soloLectura && (activo || !b0) && (
              <button type="button" disabled={guardando} onClick={darDeBaja}
                className={`px-3 py-2 rounded-xl flex items-center gap-1.5 cursor-pointer disabled:opacity-50 ${activo ? 'text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30' : 'text-emerald-600 hover:bg-emerald-50 dark:hover:bg-emerald-950/30'}`}>
                <Power className="w-4 h-4" /> {b0 ? 'Anular bloqueo' : activo ? 'Dar de baja' : 'Reactivar'}
              </button>
            )}
          </div>
          <div className="flex gap-2">
            <button type="button" onClick={onClose} className={btnSecundario}>Cancelar</button>
            {!soloLectura && activo && (
              <button type="submit" disabled={guardando || errores.length > 0} className={btnGuardar}>
                <Save className="w-4 h-4" /> {guardando ? 'Guardando...' : 'Guardar'}
              </button>
            )}
          </div>
        </div>
      </form>
    </Fondo>
  );
};

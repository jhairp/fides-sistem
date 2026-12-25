import React, { useEffect, useState } from 'react';
import { Ban, CalendarPlus, CheckCircle2, Clock, Edit3, MapPin, Save, User, X } from 'lucide-react';
import type { Capilla, EventoLiturgico, EventoPayload, MetodoPago, TipoEventoCapilla } from '../../domain/types';
import { ReservasPanel } from './components/ReservasPanel';
import { tiposEventoService } from '../../services/eventos';
import { inputCls, labelCls } from '../partidas/utils';
import { opcionesSacerdote, useSacerdotes } from '../partidas/sacerdotes';
import { CAJA_MODAL, bs, estiloTipo, hora, ymd } from './calendario';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { Cargando } from '../../components/common/Cargando';

export const Fondo: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">{children}</div>
);
const caja = CAJA_MODAL;

interface FormProps {
  evento: EventoLiturgico | null; // null = nuevo
  dia: Date;
  capillas: Capilla[];
  guardando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (p: EventoPayload, inicial?: ReservaInicial) => void;
}

/** Al crear un evento se puede registrar la primera reserva y su pago (si no, el evento queda sin reservas). */
export interface ReservaInicial {
  solicitante_nombre: string;
  solicitante_telefono: string;
  intencion: string;
  cantidad: number;
  monto: string;
  metodo: MetodoPago | '';
  nro_recibo: string;
}

export const EventoFormModal: React.FC<FormProps> = ({ evento, dia, capillas, guardando, error, onClose, onSubmit }) => {
  const [d, setD] = useState({
    capilla: evento?.capilla || capillas[0]?.id || '',
    tipo_evento_capilla: evento?.tipo_evento_capilla || '',
    titulo: evento?.titulo || '',
    fecha: evento ? ymd(new Date(evento.fecha_hora_inicio)) : ymd(dia),
    hora: evento ? hora(evento.fecha_hora_inicio) : '10:00',
    duracion_minutos: evento?.duracion_minutos || 60,
    sacerdote: evento?.sacerdote || '',
    observaciones: evento?.observaciones || '',
  });
  const { sacerdotes } = useSacerdotes(d.capilla);
  const set = (k: keyof typeof d, v: string | number) => setD((x) => ({ ...x, [k]: v }));
  const [ini, setIni] = useState<ReservaInicial>({ solicitante_nombre: '', solicitante_telefono: '', intencion: '', cantidad: 1, monto: '', metodo: '', nro_recibo: '' });
  const setI = (k: keyof ReservaInicial, v: string | number) => setIni((x) => ({ ...x, [k]: v }));

  // Tipos que ofrece la capilla elegida (con su precio); el evento editado conserva su tipo aunque se haya dado de baja
  const [ofertas, setOfertas] = useState<TipoEventoCapilla[]>([]);
  const [cargandoTipos, setCargandoTipos] = useState(true);
  useEffect(() => {
    if (!d.capilla) return;
    let vigente = true;
    tiposEventoService.ofertas(d.capilla)
      .then((o) => { if (vigente) setOfertas(o); })
      .catch(() => { if (vigente) setOfertas([]); })
      .finally(() => { if (vigente) setCargandoTipos(false); });
    return () => { vigente = false; };
  }, [d.capilla]);
  const disponibles = ofertas.filter((o) => (o.estado === 'ACTIVO' && o.tipo_estado === 'ACTIVO') || o.id === evento?.tipo_evento_capilla);
  const elegido = ofertas.find((o) => o.id === d.tipo_evento_capilla);
  // Las misas empiezan en punto y duran 1 hora (lo valida el backend); una misa antigua que no se mueve se puede editar
  const esMisa = elegido?.categoria === 'MISA';
  const horaMala = esMisa && !d.hora.endsWith(':00') && !(evento && d.hora === hora(evento.fecha_hora_inicio));

  const cambiarCapilla = (capilla: string) => {
    setCargandoTipos(true);
    setD((x) => ({ ...x, capilla, tipo_evento_capilla: '' }));
  };
  const cambiarTipo = (o: TipoEventoCapilla) =>
    setD((x) => ({
      ...x,
      tipo_evento_capilla: o.id,
      // El título sigue al tipo mientras no se haya escrito uno propio
      titulo: !x.titulo || ofertas.some((v) => v.tipo_nombre === x.titulo) ? o.tipo_nombre : x.titulo,
      duracion_minutos: evento && o.categoria !== 'MISA' ? x.duracion_minutos : o.duracion_efectiva,
    }));

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      capilla: d.capilla, tipo_evento_capilla: d.tipo_evento_capilla, titulo: d.titulo,
      fecha_hora_inicio: new Date(`${d.fecha}T${d.hora}:00`).toISOString(),
      duracion_minutos: Number(d.duracion_minutos), sacerdote: d.sacerdote || null, observaciones: d.observaciones,
    }, !evento && ini.solicitante_nombre.trim() ? ini : undefined);
  };

  return (
    <Fondo>
      <form onSubmit={enviar} className={caja}>
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <CalendarPlus className="w-4 h-4 text-blue-600" /> {evento ? 'EDITAR EVENTO' : 'NUEVO EVENTO'}
        </h3>
        {error && <p className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 normal-case">{error}</p>}
        <div>
          <label className={labelCls}>TIPO DE EVENTO *</label>
          {cargandoTipos ? (
            <Cargando texto="Cargando tipos de la capilla…" className="py-4" />
          ) : disponibles.length === 0 ? (
            <p className="text-rose-600">ESTA CAPILLA NO TIENE TIPOS DE EVENTO HABILITADOS. PIDA AL ADMINISTRADOR QUE LOS CONFIGURE.</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {disponibles.map((o) => (
                <button key={o.id} type="button" onClick={() => cambiarTipo(o)}
                  className={`px-2 py-1 rounded-lg border text-[10px] font-black cursor-pointer transition-all ${estiloTipo(o.tipo_codigo).chip} ${d.tipo_evento_capilla === o.id ? 'ring-2 ring-blue-500 scale-105' : 'opacity-60 hover:opacity-100'}`}>
                  {o.tipo_nombre} · {bs(o.precio)}
                </button>
              ))}
            </div>
          )}
          {elegido && (
            <p className="mt-1 text-[10px] text-slate-500">
              PRECIO: {bs(elegido.precio)}{elegido.admite_varias_intenciones ? ' · ADMITE VARIAS INTENCIONES EN EL MISMO HORARIO' : ''}
            </p>
          )}
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className={labelCls}>TÍTULO *</label>
            <input required value={d.titulo} onChange={(e) => set('titulo', e.target.value.toUpperCase())} placeholder="SE USA EL NOMBRE DEL TIPO" className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>CAPILLA *</label>
            <SelectBuscador required value={d.capilla} onChange={cambiarCapilla} className={inputCls} opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
          </div>
        </div>
        <div className="grid grid-cols-4 gap-3">
          <div>
            <label className={labelCls}>FECHA *</label>
            <input type="date" required value={d.fecha} onChange={(e) => set('fecha', e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>HORA *</label>
            <input type="time" required value={d.hora} onChange={(e) => set('hora', e.target.value)} className={inputCls} />
            {horaMala && <p className="mt-1 text-xs text-rose-600 dark:text-rose-400 normal-case">Las misas empiezan en punto: 8:00, no 8:15 ni 8:30.</p>}
          </div>
          <div>
            <label className={labelCls}>DURACIÓN (MIN)</label>
            <input type="number" min={1} max={720} disabled={esMisa} title={esMisa ? 'Las misas duran 1 hora' : undefined} value={d.duracion_minutos} onChange={(e) => set('duracion_minutos', e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>SACERDOTE</label>
            <SelectBuscador value={d.sacerdote} onChange={(v) => set('sacerdote', v)} className={inputCls} placeholder={evento ? '— SIN ASIGNAR —' : 'AL RECTOR O PÁRROCO'} opciones={opcionesSacerdote(sacerdotes.filter((s) => s.estado === 'ACTIVO'), d.sacerdote, d.sacerdote === evento?.sacerdote ? evento?.sacerdote_nombre : null)} />
          </div>
        </div>
        <div>
          <label className={labelCls}>OBSERVACIONES</label>
          <input value={d.observaciones} onChange={(e) => set('observaciones', e.target.value.toUpperCase())} className={inputCls} />
        </div>
        {!evento && (
          <div className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 space-y-3">
            <p className="text-slate-500">PRIMERA RESERVA (OPCIONAL) · SIN PAGO QUEDA EN SOLICITUDES PENDIENTES Y NO APARTA EL HORARIO</p>
            <div className="grid grid-cols-4 gap-3">
              <div className="col-span-2">
                <label className={labelCls}>SOLICITANTE</label>
                <input value={ini.solicitante_nombre} onChange={(e) => setI('solicitante_nombre', e.target.value.toUpperCase())} className={inputCls} />
              </div>
              <div>
                <label className={labelCls}>TELÉFONO</label>
                <input maxLength={20} value={ini.solicitante_telefono} onChange={(e) => setI('solicitante_telefono', e.target.value)} className={inputCls} />
              </div>
              <div>
                <label className={labelCls}>CANTIDAD</label>
                <input type="number" min={1} max={50} value={ini.cantidad} onChange={(e) => setI('cantidad', Number(e.target.value))} className={inputCls} />
              </div>
              <div className="col-span-4">
                <label className={labelCls}>INTENCIÓN</label>
                <input value={ini.intencion} onChange={(e) => setI('intencion', e.target.value.toUpperCase())} className={inputCls} />
              </div>
              {ini.solicitante_nombre.trim() && (
                <>
                  <div>
                    <label className={labelCls}>PAGO INICIAL (BS)</label>
                    <input type="number" min="0" step="0.01" value={ini.monto} placeholder={elegido ? bs(Number(elegido.precio) * (ini.cantidad || 1)) : ''}
                      onChange={(e) => setI('monto', e.target.value)} className={inputCls} />
                  </div>
                  <div>
                    <label className={labelCls}>MÉTODO {Number(ini.monto) > 0 ? '*' : ''}</label>
                    <select required={Number(ini.monto) > 0} value={ini.metodo} onChange={(e) => setI('metodo', e.target.value)} className={inputCls}>
                      <option value="">SELECCIONE</option>
                      <option value="EFECTIVO">EFECTIVO</option>
                      <option value="QR">QR</option>
                    </select>
                  </div>
                  <div className="col-span-2">
                    <label className={labelCls}>N° RECIBO</label>
                    <input maxLength={50} value={ini.nro_recibo} onChange={(e) => setI('nro_recibo', e.target.value.toUpperCase())} className={inputCls} />
                  </div>
                </>
              )}
            </div>
          </div>
        )}
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
          <button type="submit" disabled={guardando || !d.tipo_evento_capilla || horaMala} className="px-5 py-2 text-sm font-semibold rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white flex items-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" /> {guardando ? 'Guardando...' : 'Guardar'}
          </button>
        </div>
      </form>
    </Fondo>
  );
};

interface DetalleProps {
  evento: EventoLiturgico;
  puedeEditar: boolean;
  puedeCancelar: boolean;
  /** Cambió una reserva o un pago: recargar el calendario */
  onReservas?: (mensaje: string) => void;
  ocupado: boolean;
  onClose: () => void;
  onEditar: () => void;
  onCelebrado: () => void;
  onCancelar: (motivo: string) => void;
}

export const EventoDetalleModal: React.FC<DetalleProps> = ({ evento: e, puedeEditar, puedeCancelar, onReservas, ocupado, onClose, onEditar, onCelebrado, onCancelar }) => {
  const [motivo, setMotivo] = useState<string | null>(null);
  const programado = e.estado === 'PROGRAMADO';
  const yaPaso = new Date(e.fecha_hora_inicio) <= new Date();
  const fila = (label: string, valor?: string | null) =>
    valor ? <p><span className="text-slate-400">{label}: </span><span className="text-slate-800 dark:text-slate-200">{valor}</span></p> : null;
  return (
    <Fondo>
      <div className={caja}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <span className={`inline-block px-2 py-0.5 rounded-md border text-[10px] font-black ${estiloTipo(e.tipo_codigo).chip}`}>{e.tipo_nombre}</span>
            <h3 className="text-base text-slate-900 dark:text-slate-100 mt-1">{e.titulo}</h3>
          </div>
          <button type="button" onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-5 h-5" /></button>
        </div>
        <div className="grid grid-cols-2 gap-2 p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
          <p className="flex items-center gap-1.5"><Clock className="w-3.5 h-3.5 text-blue-600" />{new Date(e.fecha_hora_inicio).toLocaleDateString('es-BO', { weekday: 'long', day: 'numeric', month: 'long' })} · {hora(e.fecha_hora_inicio)}–{hora(e.fecha_hora_fin)}</p>
          <p className="flex items-center gap-1.5"><MapPin className="w-3.5 h-3.5 text-blue-600" />{e.capilla_nombre}</p>
          <p className="flex items-center gap-1.5"><User className="w-3.5 h-3.5 text-blue-600" />{e.sacerdote_nombre || 'SIN SACERDOTE ASIGNADO'}</p>
          <p className={e.estado === 'CANCELADO' ? 'text-rose-600' : e.estado === 'CELEBRADO' ? 'text-emerald-600' : 'text-blue-600'}>{e.estado}</p>
        </div>
        <div className="space-y-1">
          {fila('PRECIO', bs(e.precio))}
          {e.saldo !== undefined && Number(e.saldo) > 0 && fila('SALDO PENDIENTE', bs(e.saldo))}
          {fila('OBSERVACIONES', e.observaciones)}
          {fila('REGISTRADO POR', e.registrado_por_username)}
        </div>
        {e.intenciones !== undefined && (
          <ReservasPanel eventoId={e.id} programado={programado} puedeEditar={puedeEditar} puedeAnular={puedeCancelar}
            onCambio={(m) => onReservas?.(m)} />
        )}
        {motivo !== null && (
          <div className="flex gap-2">
            <input autoFocus value={motivo} onChange={(ev) => setMotivo(ev.target.value.toUpperCase())} placeholder="MOTIVO DE LA CANCELACIÓN" className={inputCls} />
            <button type="button" disabled={ocupado} onClick={() => onCancelar(motivo)} className="px-4 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-black cursor-pointer disabled:opacity-50">Confirmar</button>
          </div>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          {programado && puedeCancelar && motivo === null && (
            <button type="button" onClick={() => setMotivo('')} className="px-3 py-2 rounded-xl text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30 flex items-center gap-1.5 cursor-pointer"><Ban className="w-4 h-4" /> Cancelar evento</button>
          )}
          {programado && puedeEditar && yaPaso && (
            <button type="button" disabled={ocupado} onClick={onCelebrado} className="px-3 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white flex items-center gap-1.5 cursor-pointer disabled:opacity-50"><CheckCircle2 className="w-4 h-4" /> Marcar celebrado</button>
          )}
          {programado && puedeEditar && (
            <button type="button" onClick={onEditar} className="px-3 py-2 rounded-lg bg-azul hover:bg-azul-fuerte text-white flex items-center gap-1.5 cursor-pointer"><Edit3 className="w-4 h-4" /> Editar</button>
          )}
        </div>
      </div>
    </Fondo>
  );
};

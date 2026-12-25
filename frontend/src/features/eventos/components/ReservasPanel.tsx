import React, { useCallback, useEffect, useState } from 'react';
import { Ban, CreditCard, History, Phone, Plus, Save, User, XCircle } from 'lucide-react';
import type { EstadoReserva, MetodoPago, PagoReserva, Reserva } from '../../../domain/types';
import { reservasService } from '../../../services/eventos';
import { mensajeErrorApi } from '../../../services/bautismos';
import { inputCls, labelCls } from '../../partidas/utils';
import { bs, hora } from '../calendario';
import { Cargando } from '../../../components/common/Cargando';

const ESTILO_ESTADO: Record<EstadoReserva, string> = {
  SOLICITADA: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300',
  PAGO_PARCIAL: 'bg-sky-100 text-sky-800 dark:bg-sky-950 dark:text-sky-300',
  PAGADA: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
  CANCELADA: 'bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400',
};
const btn = 'px-2 py-1 rounded-lg flex items-center gap-1 cursor-pointer disabled:opacity-50';
const banner = 'p-2 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300';

interface FilaProps {
  r: Reserva;
  puedeEditar: boolean;
  puedeAnular: boolean;
  mostrarEvento?: boolean;
  onCambio: (mensaje: string) => void;
}

/** Una reserva: datos, saldo, registrar pago (método obligatorio), historial y anulación de pagos, cancelar. */
export const FilaReserva: React.FC<FilaProps> = ({ r, puedeEditar, puedeAnular, mostrarEvento, onCambio }) => {
  const [panel, setPanel] = useState<'' | 'pagar' | 'pagos' | 'cancelar'>('');
  const [pago, setPago] = useState({ monto: r.saldo, metodo: '' as MetodoPago | '', nro_recibo: '' });
  const [pagos, setPagos] = useState<PagoReserva[]>([]);
  const [motivo, setMotivo] = useState('');
  const [anulando, setAnulando] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState('');
  const viva = r.estado !== 'CANCELADA';
  const saldo = Number(r.saldo);
  const montoPago = Number(pago.monto);
  const errorPago = !pago.metodo ? 'ELIJA EL MÉTODO DE PAGO: QR O EFECTIVO.'
    : !(montoPago > 0) ? 'EL MONTO DEBE SER MAYOR A CERO.'
      : montoPago > saldo ? `EL PAGO SUPERA EL SALDO (${bs(r.saldo)}).` : '';

  const correr = async (accion: () => Promise<unknown>, mensaje: string) => {
    setOcupado(true);
    setError('');
    try {
      await accion();
      setPanel('');
      setAnulando(null);
      onCambio(mensaje);
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO COMPLETAR LA OPERACIÓN'));
    } finally {
      setOcupado(false);
    }
  };

  const verPagos = () => {
    setPanel(panel === 'pagos' ? '' : 'pagos');
    reservasService.pagos(r.id).then(setPagos).catch(() => setPagos([]));
  };

  return (
    <div className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 space-y-2">
      <div className="flex flex-wrap items-start gap-x-4 gap-y-1">
        <div className="flex-1 min-w-48 space-y-0.5">
          {mostrarEvento && (
            <p className="text-blue-700 dark:text-blue-300">
              {new Date(r.evento_inicio).toLocaleDateString('es-BO', { weekday: 'short', day: 'numeric', month: 'short' })} {hora(r.evento_inicio)} · {r.tipo_nombre} · {r.capilla_nombre}
            </p>
          )}
          <p className="flex items-center gap-1.5 text-slate-900 dark:text-slate-100"><User className="w-3.5 h-3.5 text-blue-600" />{r.solicitante_nombre}
            {r.solicitante_telefono && <span className="flex items-center gap-1 text-slate-500"><Phone className="w-3 h-3" />{r.solicitante_telefono}</span>}
          </p>
          {r.intencion && <p className="text-slate-500">INTENCIÓN: <span className="text-slate-800 dark:text-slate-200">{r.intencion}</span></p>}
          <p className="text-slate-500">
            {r.cantidad > 1 ? `${r.cantidad} × ` : ''}TOTAL {bs(r.monto_total)} · PAGADO {bs(r.pagado)}
            {viva && saldo > 0 && <span className="text-rose-600"> · SALDO {bs(r.saldo)}</span>} · {r.origen}
          </p>
        </div>
        <span className={`px-2 py-0.5 rounded-full text-[10px] font-black ${ESTILO_ESTADO[r.estado]}`}>{r.estado.replace('_', ' ')}</span>
      </div>

      {puedeEditar && (
        <div className="flex flex-wrap gap-1">
          {viva && saldo > 0 && (
            <button type="button" onClick={() => setPanel(panel === 'pagar' ? '' : 'pagar')} className={`${btn} bg-blue-600 hover:bg-blue-500 text-white`}>
              <CreditCard className="w-3.5 h-3.5" /> Registrar pago
            </button>
          )}
          <button type="button" onClick={verPagos} className={`${btn} text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700`}>
            <History className="w-3.5 h-3.5" /> Pagos
          </button>
          {viva && Number(r.pagado) === 0 && (
            <button type="button" onClick={() => setPanel(panel === 'cancelar' ? '' : 'cancelar')} className={`${btn} text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30`}>
              <Ban className="w-3.5 h-3.5" /> Cancelar
            </button>
          )}
        </div>
      )}

      {panel === 'pagar' && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2 items-end">
          <div>
            <label className={labelCls}>MONTO (BS) *</label>
            <input type="number" min="0.01" step="0.01" max={r.saldo} className={inputCls} value={pago.monto} onChange={(e) => setPago({ ...pago, monto: e.target.value })} />
          </div>
          <div>
            <label className={labelCls}>MÉTODO *</label>
            <select className={inputCls} value={pago.metodo} onChange={(e) => setPago({ ...pago, metodo: e.target.value as MetodoPago })}>
              <option value="">SELECCIONE</option>
              <option value="EFECTIVO">EFECTIVO</option>
              <option value="QR">QR</option>
            </select>
          </div>
          <div>
            <label className={labelCls}>N° RECIBO</label>
            <input className={inputCls} maxLength={50} value={pago.nro_recibo} onChange={(e) => setPago({ ...pago, nro_recibo: e.target.value.toUpperCase() })} />
          </div>
          <button type="button" disabled={ocupado || !!errorPago}
            onClick={() => correr(() => reservasService.pagar(r.id, { monto: pago.monto, metodo: pago.metodo as MetodoPago, nro_recibo: pago.nro_recibo }), 'PAGO REGISTRADO')}
            className="px-5 py-2.5 text-sm font-semibold rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white flex items-center justify-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" /> Guardar
          </button>
          {errorPago && <p className="col-span-full text-rose-600">{errorPago}</p>}
        </div>
      )}

      {panel === 'cancelar' && (
        <div className="flex gap-2">
          <input autoFocus value={motivo} onChange={(e) => setMotivo(e.target.value.toUpperCase())} placeholder="MOTIVO DE LA CANCELACIÓN" className={inputCls} />
          <button type="button" disabled={ocupado} onClick={() => correr(() => reservasService.cancelar(r.id, motivo), 'RESERVA CANCELADA')}
            className="px-4 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-black cursor-pointer disabled:opacity-50">Confirmar</button>
        </div>
      )}

      {panel === 'pagos' && (
        <div className="space-y-1">
          {pagos.length === 0 && <p className="text-slate-400">SIN PAGOS REGISTRADOS.</p>}
          {pagos.map((p) => (
            <div key={p.id} className={`flex flex-wrap items-center gap-x-3 gap-y-1 p-2 rounded-lg bg-white dark:bg-slate-900 ${p.estado === 'ANULADO' ? 'opacity-60' : ''}`}>
              <span className={p.estado === 'ANULADO' ? 'line-through' : ''}>{bs(p.monto)}</span>
              <span>{p.metodo}</span>
              <span className="text-slate-500">{p.fecha}{p.nro_recibo ? ` · RECIBO ${p.nro_recibo}` : ''}{p.registrado_por_username ? ` · ${p.registrado_por_username}` : ''}</span>
              {p.estado === 'ANULADO' && <span className="text-rose-600">ANULADO: {p.motivo_anulacion}</span>}
              {p.estado === 'VALIDO' && puedeAnular && anulando !== p.id && (
                <button type="button" onClick={() => { setAnulando(p.id); setMotivo(''); }} className={`${btn} ml-auto text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30`}>
                  <XCircle className="w-3.5 h-3.5" /> Anular
                </button>
              )}
              {anulando === p.id && (
                <div className="flex gap-2 w-full">
                  <input autoFocus value={motivo} onChange={(e) => setMotivo(e.target.value.toUpperCase())} placeholder="MOTIVO DE LA ANULACIÓN *" className={inputCls} />
                  <button type="button" disabled={ocupado || !motivo.trim()} onClick={() => correr(() => reservasService.anularPago(p.id, motivo), 'PAGO ANULADO')}
                    className="px-4 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-black cursor-pointer disabled:opacity-50">Confirmar</button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
      {error && <p className={banner}>{error}</p>}
    </div>
  );
};

interface PanelProps {
  eventoId: string;
  programado: boolean;
  puedeEditar: boolean;
  puedeAnular: boolean;
  onCambio: (mensaje: string) => void;
}

/** Reservas e intenciones de un evento, con alta de una nueva (presencial o por WhatsApp). */
export const ReservasPanel: React.FC<PanelProps> = ({ eventoId, programado, puedeEditar, puedeAnular, onCambio }) => {
  const [reservas, setReservas] = useState<Reserva[]>([]);
  const [cargando, setCargando] = useState(true);
  const [nueva, setNueva] = useState<null | { solicitante_nombre: string; solicitante_telefono: string; intencion: string; cantidad: number; origen: 'PRESENCIAL' | 'WHATSAPP' }>(null);
  const [error, setError] = useState('');

  const cargar = useCallback(
    () => reservasService.listar({ evento: eventoId }).then(setReservas).catch(() => setReservas([])).finally(() => setCargando(false)),
    [eventoId]);
  useEffect(() => { cargar(); }, [cargar]);

  const cambio = (m: string) => { cargar(); onCambio(m); };
  const agregar = async () => {
    if (!nueva) return;
    setError('');
    try {
      await reservasService.crear({ ...nueva, evento: eventoId });
      setNueva(null);
      cambio('RESERVA REGISTRADA');
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO REGISTRAR LA RESERVA'));
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <p className="text-slate-500">RESERVAS E INTENCIONES ({reservas.filter((r) => r.estado !== 'CANCELADA').length})</p>
        {puedeEditar && programado && !nueva && (
          <button type="button" onClick={() => setNueva({ solicitante_nombre: '', solicitante_telefono: '', intencion: '', cantidad: 1, origen: 'PRESENCIAL' })}
            className={`${btn} text-blue-700 dark:text-blue-300 hover:bg-blue-50 dark:hover:bg-slate-800`}>
            <Plus className="w-3.5 h-3.5" /> Agregar reserva
          </button>
        )}
      </div>
      {nueva && (
        <div className="p-3 rounded-xl border border-blue-200 dark:border-blue-900 space-y-2">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            <div className="col-span-2">
              <label className={labelCls}>SOLICITANTE *</label>
              <input className={inputCls} value={nueva.solicitante_nombre} onChange={(e) => setNueva({ ...nueva, solicitante_nombre: e.target.value.toUpperCase() })} />
            </div>
            <div>
              <label className={labelCls}>TELÉFONO</label>
              <input className={inputCls} maxLength={20} value={nueva.solicitante_telefono} onChange={(e) => setNueva({ ...nueva, solicitante_telefono: e.target.value })} />
            </div>
            <div>
              <label className={labelCls}>CANTIDAD</label>
              <input type="number" min={1} max={50} className={inputCls} value={nueva.cantidad} onChange={(e) => setNueva({ ...nueva, cantidad: Number(e.target.value) })} />
            </div>
            <div className="col-span-2 md:col-span-3">
              <label className={labelCls}>INTENCIÓN</label>
              <input className={inputCls} value={nueva.intencion} onChange={(e) => setNueva({ ...nueva, intencion: e.target.value.toUpperCase() })} />
            </div>
            <div>
              <label className={labelCls}>ORIGEN</label>
              <select className={inputCls} value={nueva.origen} onChange={(e) => setNueva({ ...nueva, origen: e.target.value as 'PRESENCIAL' | 'WHATSAPP' })}>
                <option value="PRESENCIAL">PRESENCIAL</option>
                <option value="WHATSAPP">WHATSAPP</option>
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setNueva(null)} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
            <button type="button" disabled={!nueva.solicitante_nombre.trim() || !(nueva.cantidad >= 1)} onClick={agregar}
              className="px-5 py-2 text-sm font-semibold rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white flex items-center gap-2 cursor-pointer">
              <Save className="w-4 h-4" /> Guardar
            </button>
          </div>
          {error && <p className={banner}>{error}</p>}
        </div>
      )}
      {cargando ? <Cargando texto="Cargando reservas…" className="py-4" />
        : reservas.length === 0 ? <p className="text-slate-400">SIN RESERVAS: CELEBRACIÓN PROGRAMADA POR LA PARROQUIA.</p>
          : reservas.map((r) => <FilaReserva key={r.id} r={r} puedeEditar={puedeEditar} puedeAnular={puedeAnular} onCambio={cambio} />)}
    </div>
  );
};

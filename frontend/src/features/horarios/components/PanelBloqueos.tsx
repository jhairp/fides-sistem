import React, { useCallback, useEffect, useState } from 'react';
import { Ban, Plus } from 'lucide-react';
import type { BloqueoCalendario, EventoQueImpide, MotivoBloqueo } from '../../../domain/types';
import type { ActionOverlayType } from '../../../components/common/ActionOverlay';
import { horariosService } from '../../../services/eventos';
import { mensajeErrorApi } from '../../../services/bautismos';
import { FeatureTable } from '../../../components/common/FeatureTable';
import type { TableColumn } from '../../../components/common/FeatureTable';
import { inputCls, labelCls } from '../../partidas/utils';

interface Props {
  capilla: string;
  capillaNombre: string;
  esAdmin: boolean;
  triggerAlert: (t: ActionOverlayType, m: string, ms?: number) => void;
}

const MOTIVOS: MotivoBloqueo[] = ['FERIADO', 'RETIRO', 'MANTENIMIENTO', 'OTRO'];
const fechaHora = (iso: string) => new Date(iso).toLocaleString('es-BO', { dateStyle: 'short', timeStyle: 'short' });
const hoyISO = () => new Date().toISOString().slice(0, 10);

/** Bloqueos de la capilla y de toda la parroquia. Se impiden si hay eventos programados en el rango. */
export const PanelBloqueos: React.FC<Props> = ({ capilla, capillaNombre, esAdmin, triggerAlert }) => {
  const anio = new Date().getFullYear();
  const [desde, setDesde] = useState(`${anio}-01-01`);
  const [hasta, setHasta] = useState(`${anio + 1}-12-31`);
  const [filas, setFilas] = useState<BloqueoCalendario[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ alcance: 'capilla', inicio: `${hoyISO()}T00:00`, fin: `${hoyISO()}T23:59`, motivo: 'RETIRO' as MotivoBloqueo, descripcion: '' });
  const [error, setError] = useState('');
  const [impiden, setImpiden] = useState<EventoQueImpide[]>([]);

  const cargar = useCallback(
    () => horariosService.bloqueos(desde, hasta, capilla).then(setFilas).catch(() => setFilas([])).finally(() => setLoading(false)),
    [capilla, desde, hasta]);
  useEffect(() => { cargar(); }, [cargar]);

  const agregar = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setImpiden([]);
    try {
      await horariosService.crearBloqueo({
        capilla: form.alcance === 'parroquia' ? null : capilla, motivo: form.motivo, descripcion: form.descripcion,
        inicio: new Date(form.inicio).toISOString(), fin: new Date(form.fin).toISOString(),
      });
      triggerAlert('creado', 'BLOQUEO REGISTRADO');
      cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO REGISTRAR EL BLOQUEO'));
      const eventos = (err as { response?: { data?: { eventos?: EventoQueImpide[] } } })?.response?.data?.eventos;
      if (eventos) setImpiden(eventos);
    }
  };

  const anular = async (b: BloqueoCalendario) => {
    try {
      await horariosService.anularBloqueo(b.id);
      triggerAlert('eliminado', 'BLOQUEO ANULADO');
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO ANULAR EL BLOQUEO'), 3000);
    }
  };

  const columnas: TableColumn<BloqueoCalendario>[] = [
    { header: 'DESDE', render: (b) => fechaHora(b.inicio) },
    { header: 'HASTA', render: (b) => fechaHora(b.fin) },
    { header: 'MOTIVO', render: (b) => <span className="font-bold">{b.motivo}</span> },
    { header: 'DESCRIPCIÓN', render: (b) => b.descripcion || '—' },
    { header: 'ALCANCE', render: (b) => b.capilla_nombre || <span className="font-bold text-slate-600 dark:text-slate-300">TODA LA PARROQUIA</span> },
    {
      header: 'ACCIONES', className: 'text-center',
      render: (b) => (esAdmin || b.capilla) ? (
        <button type="button" onClick={() => anular(b)} title="Anular bloqueo"
          className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300 hover:bg-rose-200 cursor-pointer">
          ANULAR
        </button>
      ) : null,
    },
  ];

  return (
    <div className="space-y-3">
      <form onSubmit={agregar} className="grid grid-cols-2 md:grid-cols-6 gap-2 items-end p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <div>
          <label className={labelCls}>ALCANCE</label>
          <select className={inputCls} value={form.alcance} onChange={(e) => setForm({ ...form, alcance: e.target.value })}>
            <option value="capilla">{capillaNombre || 'ESTA CAPILLA'}</option>
            {esAdmin && <option value="parroquia">TODA LA PARROQUIA</option>}
          </select>
        </div>
        <div>
          <label className={labelCls}>DESDE</label>
          <input type="datetime-local" required className={inputCls} value={form.inicio} onChange={(e) => setForm({ ...form, inicio: e.target.value })} />
        </div>
        <div>
          <label className={labelCls}>HASTA</label>
          <input type="datetime-local" required className={inputCls} value={form.fin} onChange={(e) => setForm({ ...form, fin: e.target.value })} />
        </div>
        <div>
          <label className={labelCls}>MOTIVO</label>
          <select className={inputCls} value={form.motivo} onChange={(e) => setForm({ ...form, motivo: e.target.value as MotivoBloqueo })}>
            {MOTIVOS.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
        <div>
          <label className={labelCls}>DESCRIPCIÓN</label>
          <input className={inputCls} maxLength={200} value={form.descripcion} onChange={(e) => setForm({ ...form, descripcion: e.target.value.toUpperCase() })} />
        </div>
        <button type="submit" className="flex items-center justify-center gap-1 px-5 py-2.5 text-sm font-bold rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 shadow-md cursor-pointer">
          <Plus className="w-4 h-4" /> BLOQUEAR
        </button>
        {error && <p className="col-span-full text-xs font-bold text-rose-600">{error}</p>}
        {impiden.length > 0 && (
          <ul className="col-span-full p-2 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 space-y-0.5">
            {impiden.map((ev) => (
              <li key={ev.id} className="flex items-center gap-2 text-[11px] font-bold text-rose-700 dark:text-rose-300">
                <Ban className="w-3 h-3" /> {ev.fecha} {ev.hora} · {ev.tipo} · {ev.capilla}
              </li>
            ))}
          </ul>
        )}
      </form>

      <div className="flex flex-wrap items-end gap-2 px-1">
        <div>
          <label className={labelCls}>VER DESDE</label>
          <input type="date" className={inputCls} value={desde} onChange={(e) => setDesde(e.target.value)} />
        </div>
        <div>
          <label className={labelCls}>HASTA</label>
          <input type="date" className={inputCls} value={hasta} onChange={(e) => setHasta(e.target.value)} />
        </div>
      </div>
      <FeatureTable title="BLOQUEOS ACTIVOS" data={filas} columns={columnas} loading={loading} emptyMessage="NO HAY BLOQUEOS EN ESTE PERIODO." />
    </div>
  );
};

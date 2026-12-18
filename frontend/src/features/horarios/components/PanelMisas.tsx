import React, { useCallback, useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import type { HorarioMisa, TipoEventoCapilla } from '../../../domain/types';
import type { ActionOverlayType } from '../../../components/common/ActionOverlay';
import { horariosService, tiposEventoService } from '../../../services/eventos';
import { mensajeErrorApi } from '../../../services/bautismos';
import { FeatureTable } from '../../../components/common/FeatureTable';
import type { TableColumn } from '../../../components/common/FeatureTable';
import { StatusToggleButton } from '../../../components/common/TableButtons';
import { SelectBuscador } from '../../../components/common/SelectBuscador';
import { DIAS_LARGOS, bs } from '../../eventos/calendario';
import { inputCls, labelCls } from '../../partidas/utils';

interface Props {
  capilla: string;
  triggerAlert: (t: ActionOverlayType, m: string, ms?: number) => void;
}

const VACIO = { dia_semana: '6', hora: '08:00', tipo_evento_capilla: '', precio_intencion: '', vigente_desde: '', vigente_hasta: '' };

/** Misas fijas de la semana, con precio especial de intención opcional por horario. */
export const PanelMisas: React.FC<Props> = ({ capilla, triggerAlert }) => {
  const [filas, setFilas] = useState<HorarioMisa[]>([]);
  const [ofertas, setOfertas] = useState<TipoEventoCapilla[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(VACIO);
  const [error, setError] = useState('');

  const cargar = useCallback(
    () => horariosService.misas(capilla).then(setFilas).catch(() => setFilas([])).finally(() => setLoading(false)),
    [capilla]);
  useEffect(() => { cargar(); }, [cargar]);
  useEffect(() => {
    tiposEventoService.ofertas(capilla, true)
      .then((o) => setOfertas(o.filter((x) => x.categoria === 'MISA')))
      .catch(() => setOfertas([]));
  }, [capilla]);

  const agregar = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await horariosService.crearMisa({
        capilla, dia_semana: Number(form.dia_semana), hora: form.hora, tipo_evento_capilla: form.tipo_evento_capilla,
        precio_intencion: form.precio_intencion || null, vigente_hasta: form.vigente_hasta || null,
        ...(form.vigente_desde ? { vigente_desde: form.vigente_desde } : {}),
      });
      triggerAlert('creado', 'MISA AGREGADA A LA GRILLA');
      setForm({ ...VACIO, dia_semana: form.dia_semana });
      cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR LA MISA'));
    }
  };

  const alternar = async (m: HorarioMisa) => {
    try {
      await horariosService.cambiarEstadoMisa(m);
      triggerAlert(m.estado === 'ACTIVO' ? 'eliminado' : 'activo', m.estado === 'ACTIVO' ? 'MISA DESACTIVADA' : 'MISA ACTIVADA');
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CAMBIAR EL ESTADO'), 3000);
    }
  };

  const columnas: TableColumn<HorarioMisa>[] = [
    { header: 'DÍA', render: (m) => DIAS_LARGOS[m.dia_semana] },
    { header: 'HORA', render: (m) => <span className="font-mono font-bold">{m.hora.slice(0, 5)}</span> },
    { header: 'TIPO', render: (m) => <span>{m.tipo_nombre}{m.admite_varias_intenciones ? <span className="ml-1 text-[9px] text-emerald-600">VARIAS INTENCIONES</span> : ''}</span> },
    { header: 'PRECIO', render: (m) => m.precio_intencion !== null ? <b>{bs(m.precio_intencion)} <span className="text-[9px] text-amber-600">ESPECIAL</span></b> : bs(m.precio_tipo) },
    { header: 'VIGENCIA', render: (m) => `${m.vigente_desde} → ${m.vigente_hasta || 'SIN FIN'}` },
    {
      header: 'ACCIONES', className: 'text-center',
      render: (m) => <StatusToggleButton isActive={m.estado === 'ACTIVO'} onToggle={() => alternar(m)} activeText="ACTIVO" inactiveText="INACTIVO" />,
    },
  ];

  return (
    <div className="space-y-3">
      <form onSubmit={agregar} className="grid grid-cols-2 md:grid-cols-7 gap-2 items-end p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <div>
          <label className={labelCls}>DÍA</label>
          <select className={inputCls} value={form.dia_semana} onChange={(e) => setForm({ ...form, dia_semana: e.target.value })}>
            {DIAS_LARGOS.map((d, i) => <option key={d} value={i}>{d}</option>)}
          </select>
        </div>
        <div>
          <label className={labelCls}>HORA</label>
          <input type="time" required className={inputCls} value={form.hora} onChange={(e) => setForm({ ...form, hora: e.target.value })} />
        </div>
        <div className="col-span-2">
          <label className={labelCls}>TIPO DE MISA</label>
          <SelectBuscador required value={form.tipo_evento_capilla} onChange={(v) => setForm({ ...form, tipo_evento_capilla: v })}
            placeholder="SELECCIONE" opciones={ofertas.map((o) => ({ value: o.id, label: `${o.tipo_nombre} · ${bs(o.precio)}` }))} />
        </div>
        <div>
          <label className={labelCls}>PRECIO ESPECIAL (BS)</label>
          <input type="number" min="0" step="0.5" className={inputCls} placeholder="OPCIONAL" value={form.precio_intencion}
            onChange={(e) => setForm({ ...form, precio_intencion: e.target.value })} />
        </div>
        <div>
          <label className={labelCls}>VIGENTE HASTA</label>
          <input type="date" className={inputCls} value={form.vigente_hasta} onChange={(e) => setForm({ ...form, vigente_hasta: e.target.value })} />
        </div>
        <button type="submit" className="flex items-center justify-center gap-1 px-5 py-2.5 text-sm font-bold rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 shadow-md cursor-pointer">
          <Plus className="w-4 h-4" /> AGREGAR
        </button>
        {error && <p className="col-span-full text-xs font-bold text-rose-600">{error}</p>}
      </form>
      <FeatureTable title="GRILLA SEMANAL" data={filas} columns={columnas} loading={loading} emptyMessage="ESTA CAPILLA NO TIENE MISAS FIJAS." />
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { Save, Tags } from 'lucide-react';
import type { CategoriaTipoEvento, CuentaContable, TipoEvento } from '../../../domain/types';
import { contabilidadService } from '../../../services/contabilidad';
import { SelectBuscador } from '../../../components/common/SelectBuscador';
import { inputCls, labelCls } from '../../partidas/utils';
import { CATEGORIAS_TIPO as CATEGORIAS } from '../../eventos/calendario';

interface Props {
  tipo: TipoEvento | null; // null = nuevo
  /** Desde una capilla: el precio es el suyo y no se ven el código ni el alcance */
  enCapilla?: boolean;
  /** Otras capillas usan el tipo: solo se cambian el precio y la duración */
  compartido?: boolean;
  guardando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (datos: Partial<TipoEvento>) => void;
}

export const TipoEventoFormModal: React.FC<Props> = ({ tipo, enCapilla = false, compartido = false, guardando, error, onClose, onSubmit }) => {
  const [d, setD] = useState({
    codigo: tipo?.codigo || '',
    nombre: tipo?.nombre || '',
    categoria: tipo?.categoria || ('MISA' as CategoriaTipoEvento),
    es_comun: tipo?.es_comun ?? true,
    duracion_minutos: tipo?.duracion_minutos ?? 60,
    admite_varias_intenciones: tipo?.admite_varias_intenciones ?? false,
    precio_base: tipo?.precio_base ?? '0',
    cuenta_contable: tipo?.cuenta_contable || '',
  });
  const [cuentas, setCuentas] = useState<CuentaContable[]>([]);
  useEffect(() => { contabilidadService.cuentas('INGRESO').then((c) => setCuentas(c.filter((x) => x.estado === 'ACTIVA'))).catch(() => setCuentas([])); }, []);
  const set = (k: keyof typeof d, v: string | number | boolean) => setD((x) => ({ ...x, [k]: v }));

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    const datos: Partial<TipoEvento> = {
      ...d,
      nombre: d.nombre.trim(),
      duracion_minutos: Number(d.duracion_minutos) || 60,
      precio_base: String(d.precio_base || '0'),
      cuenta_contable: d.cuenta_contable || null,
    };
    if (tipo) delete datos.codigo; // el código no cambia
    onSubmit(datos);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in">
      <form onSubmit={enviar} className="relative w-full max-w-2xl max-h-[92vh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs uppercase font-bold">
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <Tags className="w-4 h-4 text-blue-600" /> {tipo ? 'EDITAR TIPO DE EVENTO' : 'NUEVO TIPO DE EVENTO'}
        </h3>
        {error && <p className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 whitespace-pre-line normal-case">{error}</p>}

        {compartido && (
          <p className="p-3 rounded-xl bg-bruma dark:bg-slate-800 text-sm font-normal normal-case text-slate-700 dark:text-slate-300">
            Otras capillas también usan este tipo: aquí solo puede cambiar el precio y la duración en esta capilla.
          </p>
        )}
        <div className={enCapilla ? '' : 'grid grid-cols-2 gap-3'}>
          {!enCapilla && <div>
            <label className={labelCls}>CÓDIGO *</label>
            <input required disabled={!!tipo} value={d.codigo} placeholder="MISA_DIFUNTO"
              onChange={(e) => set('codigo', e.target.value.toUpperCase().replace(/\s+/g, '_'))} className={`${inputCls} disabled:opacity-60`} />
          </div>}
          <div>
            <label className={labelCls}>NOMBRE *</label>
            <input required maxLength={120} disabled={compartido} value={d.nombre} onChange={(e) => set('nombre', e.target.value.toUpperCase())} className={`${inputCls} disabled:opacity-60`} />
          </div>
        </div>
        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className={labelCls}>CATEGORÍA</label>
            <select disabled={compartido} value={d.categoria} onChange={(e) => set('categoria', e.target.value)} className={`${inputCls} disabled:opacity-60`}>
              {CATEGORIAS.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
            </select>
          </div>
          <div>
            <label className={labelCls}>DURACIÓN (MIN)</label>
            <input type="number" min={1} max={720} value={d.duracion_minutos} onChange={(e) => set('duracion_minutos', e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>{enCapilla ? 'PRECIO (BS)' : 'PRECIO BASE (BS)'}</label>
            <input type="number" min={0} step="0.01" value={d.precio_base} onChange={(e) => set('precio_base', e.target.value)} className={inputCls} />
          </div>
        </div>
        {!compartido && <div>
          <label className={labelCls}>CUENTA DE INGRESO {tipo || enCapilla ? '' : '*'}</label>
          <SelectBuscador value={d.cuenta_contable} onChange={(v) => set('cuenta_contable', v)} required={!tipo && !enCapilla} className={inputCls}
            placeholder="SIN CUENTA: VA A 1.1.14 DONACIÓN" opciones={cuentas.map((c) => ({ value: c.id, label: `${c.codigo} ${c.nombre}` }))} />
        </div>}
        {!enCapilla && <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-slate-300">
          <input type="checkbox" checked={d.es_comun} onChange={(e) => set('es_comun', e.target.checked)} className="w-4 h-4 accent-blue-600" />
          COMÚN A TODAS LAS CAPILLAS (SI NO, ES ESPECÍFICO Y SE HABILITA POR CAPILLA)
        </label>}
        {!compartido && <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-slate-300">
          <input type="checkbox" checked={d.admite_varias_intenciones} onChange={(e) => set('admite_varias_intenciones', e.target.checked)} className="w-4 h-4 accent-blue-600" />
          ADMITE VARIAS INTENCIONES EN EL MISMO HORARIO (SIN CUPO MÁXIMO)
        </label>}
        {!enCapilla && <p className="text-[10px] text-slate-500 normal-case">
          El precio base se usa al habilitar el tipo en una capilla; luego cada capilla tiene su propio precio. Un tipo común se habilita en todas las capillas activas al guardarlo.
        </p>}

        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
          <button type="submit" disabled={guardando} className="px-5 py-2 text-sm font-semibold rounded-lg bg-azul hover:bg-azul-fuerte disabled:opacity-50 text-white flex items-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" /> {guardando ? 'Guardando...' : 'Guardar'}
          </button>
        </div>
      </form>
    </div>
  );
};

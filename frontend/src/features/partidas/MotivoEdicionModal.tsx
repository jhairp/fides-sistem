import React, { useState } from 'react';
import { ClipboardEdit } from 'lucide-react';
import type { MotivoEdicion, TipoMotivoEdicion } from '../../domain/types';
import { inputCls, labelCls } from './utils';

const MOTIVOS: { value: TipoMotivoEdicion; label: string }[] = [
  { value: 'ERROR_DIGITACION', label: 'DATOS INCORRECTOS AL SUBIRLO AL SISTEMA' },
  { value: 'CORRECCION_ARZOBISPADO', label: 'DATOS CORREGIDOS DEL LIBRO CON PERMISO DEL ARZOBISPADO' },
  { value: 'ACTUALIZACION', label: 'ACTUALIZACIÓN (DATOS REGISTRADOS RECIENTEMENTE)' },
];

interface Props {
  guardando: boolean;
  onClose: () => void;
  onConfirm: (motivo: MotivoEdicion) => void;
}

/** Antes de guardar una edición: por qué se cambia la partida (obligatorio, queda en la auditoría). */
export const MotivoEdicionModal: React.FC<Props> = ({ guardando, onClose, onConfirm }) => {
  const [tipo, setTipo] = useState<TipoMotivoEdicion | ''>('');
  const [detalle, setDetalle] = useState('');
  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <form
        onSubmit={(e) => { e.preventDefault(); if (tipo && detalle.trim()) onConfirm({ tipo, detalle: detalle.trim() }); }}
        className="w-full max-w-md p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl space-y-3 text-xs uppercase font-bold"
      >
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <ClipboardEdit className="w-4 h-4 text-amber-600" /> MOTIVO DE LA EDICIÓN
        </h3>
        <p className="text-[11px] text-slate-500 normal-case font-semibold">
          Indique por qué modifica esta partida. Queda registrado en la auditoría junto con los cambios.
        </p>
        <div className="space-y-2">
          {MOTIVOS.map((m) => (
            <label key={m.value}
              className={`flex items-start gap-2 p-2.5 rounded-xl border cursor-pointer ${tipo === m.value ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/40 text-blue-800 dark:text-blue-200' : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'}`}>
              <input type="radio" name="motivo" required value={m.value} checked={tipo === m.value}
                onChange={() => setTipo(m.value)} className="mt-0.5" />
              <span>{m.label}</span>
            </label>
          ))}
        </div>
        <div>
          <label className={labelCls}>ESPECIFICACIÓN *</label>
          <textarea required rows={3} value={detalle} onChange={(e) => setDetalle(e.target.value.toUpperCase())}
            placeholder="EJ. SE CORRIGIÓ EL APELLIDO MATERNO SEGÚN EL LIBRO" className={inputCls} />
        </div>
        <div className="pt-2 flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Volver</button>
          <button type="submit" disabled={guardando || !tipo || !detalle.trim()}
            className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold cursor-pointer">
            {guardando ? 'Guardando...' : 'Guardar cambios'}
          </button>
        </div>
      </form>
    </div>
  );
};

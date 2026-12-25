import React, { useEffect, useRef, useState } from 'react';
import { Building2, Map, Save } from 'lucide-react';
import type { Capilla, Parroquia } from '../../domain/types';
import { MapaPicker } from '../../components/common/MapaPicker';
import { inputCls, labelCls } from '../partidas/utils';
import { FotosCapilla, type FotoNueva } from './FotosCapilla';
import { SelectBuscador } from '../../components/common/SelectBuscador';

export interface CambiosFotos {
  quitar: string[];
  subir: FotoNueva[];
  /** Avisa cada foto ya subida, para no repetirla si otra falla y se vuelve a guardar */
  alSubir: (f: FotoNueva) => void;
}

interface Props {
  capilla: Capilla | null; // null = nueva
  parroquias: Parroquia[];
  guardando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (datos: Record<string, unknown>, fotos: CambiosFotos) => void;
}

export const CapillaFormModal: React.FC<Props> = ({ capilla, parroquias, guardando, error, onClose, onSubmit }) => {
  const [d, setD] = useState({
    nombre: capilla?.nombre || '',
    parroquia: capilla?.parroquia || parroquias[0]?.id || '',
    es_sede_principal: !!capilla?.es_sede_principal,
    ciudad: capilla?.ciudad || 'LA PAZ',
    municipio: capilla?.municipio || 'NUESTRA SEÑORA DE LA PAZ',
    provincia: capilla?.provincia || '',
    pais: capilla?.pais || 'BOLIVIA',
    direccion: capilla?.direccion || '',
    telefono: capilla?.telefono || '',
    whatsapp: capilla?.whatsapp || '',
    capacidad_personas: capilla?.capacidad_personas ?? 200,
    coordenadas_gps: capilla?.coordenadas_gps || capilla?.coordenadas || '',
  });
  const [quitadas, setQuitadas] = useState<string[]>([]);
  const [nuevas, setNuevas] = useState<FotoNueva[]>([]);
  const sacarNueva = (f: FotoNueva) => setNuevas((x) => x.filter((n) => n !== f));
  // Las vistas previas ocupan memoria del navegador hasta liberarlas
  const previas = useRef<string[]>([]);
  useEffect(() => () => previas.current.forEach((u) => URL.revokeObjectURL(u)), []);

  const set = (k: keyof typeof d, v: string | number | boolean) => setD((x) => ({ ...x, [k]: v }));
  const texto = (k: 'nombre' | 'ciudad' | 'municipio' | 'provincia' | 'pais' | 'direccion', label: string, required = false) => (
    <div>
      <label className={labelCls}>{label}{required && ' *'}</label>
      <input required={required} value={d[k]} onChange={(e) => set(k, e.target.value.toUpperCase())} className={inputCls} />
    </div>
  );

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      ...d,
      nombre: d.nombre.trim(),
      direccion: d.direccion.trim() || null,
      provincia: d.provincia.trim() || null,
      pais: d.pais.trim() || 'BOLIVIA',
      telefono: d.telefono.trim() || null,
      whatsapp: d.whatsapp.trim() || null,
      coordenadas_gps: d.coordenadas_gps.trim() || null,
      capacidad_personas: Number(d.capacidad_personas) || 0,
    }, { quitar: quitadas, subir: nuevas, alSubir: sacarNueva });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      {/* Una foto soltada fuera del recuadro no debe abrirse en el navegador y perder el formulario */}
      <form onSubmit={enviar} onDragOver={(e) => e.preventDefault()} onDrop={(e) => e.preventDefault()} className="relative w-full max-w-2xl max-h-[92vh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs uppercase font-bold">
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <Building2 className="w-4 h-4 text-blue-600" /> {capilla ? 'EDITAR CAPILLA' : 'REGISTRAR CAPILLA'}
        </h3>
        {error && <p className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 whitespace-pre-line">{error}</p>}

        <div className="grid grid-cols-2 gap-3">
          {texto('nombre', 'NOMBRE', true)}
          <div>
            <label className={labelCls}>PARROQUIA *</label>
            <SelectBuscador required value={d.parroquia} onChange={(v) => set('parroquia', v)} className={inputCls} placeholder="SELECCIONE..."
              opciones={parroquias.map((p) => ({ value: p.id, label: p.nombre }))} />
          </div>
        </div>
        <FotosCapilla
          guardadas={(capilla?.fotos || []).filter((id) => !quitadas.includes(id))}
          nuevas={nuevas}
          onAgregar={(f) => { previas.current.push(...f.map((x) => x.url)); setNuevas((x) => [...x, ...f]); }}
          onQuitarGuardada={(id) => setQuitadas((x) => [...x, id])}
          onQuitarNueva={sacarNueva}
        />
        <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-slate-300">
          <input type="checkbox" checked={d.es_sede_principal} onChange={(e) => set('es_sede_principal', e.target.checked)} className="w-4 h-4 accent-blue-600" />
          ES LA SEDE PRINCIPAL DE LA PARROQUIA
        </label>
        <div className="grid grid-cols-2 gap-3">
          {texto('ciudad', 'CIUDAD')}
          {texto('municipio', 'MUNICIPIO')}
          {texto('provincia', 'PROVINCIA / DEPARTAMENTO')}
          {texto('pais', 'PAÍS')}
        </div>
        {texto('direccion', 'DIRECCIÓN')}
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className={labelCls}>TELÉFONO</label>
            <input value={d.telefono} onChange={(e) => set('telefono', e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>WHATSAPP (CON CÓDIGO DE PAÍS)</label>
            <input value={d.whatsapp} onChange={(e) => set('whatsapp', e.target.value)} placeholder="59171234567" inputMode="tel" className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>CAPACIDAD (PERSONAS)</label>
            <input type="number" min={0} value={d.capacidad_personas} onChange={(e) => set('capacidad_personas', e.target.value)} className={inputCls} />
          </div>
          <div>
            <label className={labelCls}>COORDENADAS GPS</label>
            <input value={d.coordenadas_gps} onChange={(e) => set('coordenadas_gps', e.target.value)} placeholder="-16.4965, -68.1328" className={inputCls} />
          </div>
        </div>

        <div className="space-y-1.5">
          <p className="flex items-center gap-1.5 text-[10px] text-blue-600 dark:text-blue-400"><Map className="w-3.5 h-3.5" /> UBICACIÓN EN EL MAPA</p>
          <MapaPicker value={d.coordenadas_gps} onChange={(c) => set('coordenadas_gps', c)} height="h-56" />
        </div>

        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
          <button type="submit" disabled={guardando} className="px-5 py-2 text-sm font-semibold rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white flex items-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" /> {guardando ? 'Guardando...' : 'Guardar'}
          </button>
        </div>
      </form>
    </div>
  );
};

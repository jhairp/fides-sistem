import React, { useState } from 'react';
import { Plus, Save, X } from 'lucide-react';
import type {
  ContrayenteDatos,
  LibroSacramental,
  MatrimonioPayload,
  PartidaMatrimonio,
  Persona,
} from '../../domain/types';
import { inputCls, labelCls, nombreVacio } from '../partidas/utils';
import { LibroSelect, NombreFieldset, SacerdoteSelect } from '../partidas/Campos';
import { BautismoBuscador } from '../partidas/BautismoBuscador';

type Contrayente = 'novio' | 'novia';
type Rol = 'padrino' | 'madrina' | 'testigo_1' | 'testigo_2';
const ROLES: { rol: Rol; label: string }[] = [
  { rol: 'padrino', label: 'PADRINO' },
  { rol: 'madrina', label: 'MADRINA' },
  { rol: 'testigo_1', label: 'TESTIGO 1' },
  { rol: 'testigo_2', label: 'TESTIGO 2' },
];

interface Props {
  libros: LibroSacramental[];
  sacerdotes: Persona[];
  matrimonio?: PartidaMatrimonio | null; // presente = edición
  guardando: boolean;
  onClose: () => void;
  onSubmit: (data: MatrimonioPayload) => void;
  onNuevoLibro: () => void;
}

const contrayente = (p?: Persona | null): ContrayenteDatos => ({
  ...nombreVacio(p),
  apellido_paterno: p?.apellido_paterno || '',
  ci: p?.ci || '',
  fecha_nacimiento: p?.fecha_nacimiento || '',
  lugar_nacimiento: p?.lugar_nacimiento || '',
});

export const MatrimonioFormModal: React.FC<Props> = ({
  libros, sacerdotes, matrimonio, guardando, onClose, onSubmit, onNuevoLibro,
}) => {
  const p = matrimonio?.partida_detalle;
  const m = matrimonio;
  const [datos, setDatos] = useState<MatrimonioPayload>({
    libro: p?.libro || '',
    numero_folio: p?.numero_folio || '',
    numero_partida: p?.numero_partida || '',
    fecha_sacramento: p?.fecha_sacramento || new Date().toISOString().split('T')[0],
    sacerdote_celebrante: p?.sacerdote_celebrante ? { id: p.sacerdote_celebrante } : null,
    sacerdote_certificador: p?.sacerdote_certificador ? { id: p.sacerdote_certificador } : null,
    observaciones: p?.observaciones || '',
    nota_interna: p?.nota_interna || '',
    novio: contrayente(m?.novio_detalle),
    novia: contrayente(m?.novia_detalle),
    padrino: nombreVacio(m?.padrino_detalle),
    madrina: nombreVacio(m?.madrina_detalle),
    testigo_1: nombreVacio(m?.testigo_1_detalle),
    testigo_2: nombreVacio(m?.testigo_2_detalle),
    reg_civil_oficialia: m?.reg_civil_oficialia || '',
    reg_civil_libro: m?.reg_civil_libro || '',
    reg_civil_partida: m?.reg_civil_partida || '',
    reg_civil_fecha: m?.reg_civil_fecha || '',
  });

  const set = <K extends keyof MatrimonioPayload>(campo: K, valor: MatrimonioPayload[K]) =>
    setDatos((d) => ({ ...d, [campo]: valor }));
  const setC = (quien: Contrayente, campo: keyof ContrayenteDatos, valor: string) =>
    setDatos((d) => ({ ...d, [quien]: { ...d[quien], [campo]: valor } }));

  const texto = (label: string, value: string | undefined, onChange: (v: string) => void, required = false) => (
    <div>
      <label className={labelCls}>{label}{required && ' *'}</label>
      <input required={required} value={value || ''} onChange={(e) => onChange(e.target.value.toUpperCase())} className={inputCls} />
    </div>
  );

  const fichaContrayente = (quien: Contrayente) => (
    <fieldset className="p-3 rounded-xl border border-blue-100 dark:border-slate-700 space-y-3">
      <legend className="px-1 text-blue-600 dark:text-blue-400">{quien === 'novio' ? 'NOVIO' : 'NOVIA'}</legend>
      <div className="grid grid-cols-3 gap-3">
        {texto('NOMBRES', datos[quien].nombres, (v) => setC(quien, 'nombres', v), true)}
        {texto('APELLIDO PATERNO', datos[quien].apellido_paterno, (v) => setC(quien, 'apellido_paterno', v), true)}
        {texto('APELLIDO MATERNO', datos[quien].apellido_materno, (v) => setC(quien, 'apellido_materno', v))}
      </div>
      <div className="grid grid-cols-3 gap-3">
        {texto('CI', datos[quien].ci, (v) => setC(quien, 'ci', v))}
        <div>
          <label className={labelCls}>FECHA DE NACIMIENTO *</label>
          <input type="date" required value={datos[quien].fecha_nacimiento} onChange={(e) => setC(quien, 'fecha_nacimiento', e.target.value)} className={inputCls} />
        </div>
        {texto('LUGAR DE NACIMIENTO', datos[quien].lugar_nacimiento, (v) => setC(quien, 'lugar_nacimiento', v))}
      </div>
    </fieldset>
  );

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm">
      <div className="w-full max-w-3xl max-h-[92vh] overflow-y-auto p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-2xl space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-2">
            <Plus className="w-4 h-4 text-blue-600" />
            {matrimonio ? 'EDITAR PARTIDA DE MATRIMONIO' : 'INSCRIPCIÓN DE PARTIDA DE MATRIMONIO'}
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer" title="Cerrar"><X className="w-5 h-5" /></button>
        </div>

        <form onSubmit={(e) => { e.preventDefault(); onSubmit(datos); }} className="space-y-4 text-xs uppercase font-bold">
          <div className="grid grid-cols-4 gap-3">
            <div className="col-span-2">
              <LibroSelect label="LIBRO DE MATRIMONIOS" libros={libros} value={datos.libro}
                onChange={(v) => set('libro', v)} onNuevoLibro={onNuevoLibro} />
            </div>
            {texto('FOLIO', datos.numero_folio, (v) => set('numero_folio', v), true)}
            {texto('PARTIDA', datos.numero_partida, (v) => set('numero_partida', v), true)}
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className={labelCls}>FECHA DEL MATRIMONIO *</label>
              <input type="date" required value={datos.fecha_sacramento} onChange={(e) => set('fecha_sacramento', e.target.value)} className={inputCls} />
            </div>
            <SacerdoteSelect label="SACERDOTE CELEBRANTE" sacerdotes={sacerdotes}
              value={datos.sacerdote_celebrante || null} onChange={(v) => set('sacerdote_celebrante', v)} />
            <SacerdoteSelect label="SACERDOTE QUE CERTIFICA" sacerdotes={sacerdotes}
              value={datos.sacerdote_certificador || null} onChange={(v) => set('sacerdote_certificador', v)} />
          </div>

          {fichaContrayente('novio')}
          {fichaContrayente('novia')}

          {!matrimonio && (
            <fieldset className="p-3 rounded-xl border border-dashed border-slate-200 dark:border-slate-700 space-y-2">
              <legend className="px-1 text-slate-500">ANOTAR EN EL BAUTISMO (OPCIONAL, SOLO SI ESTÁ EN SU CAPILLA)</legend>
              <div className="grid grid-cols-2 gap-3">
                <BautismoBuscador label="BAUTISMO DEL NOVIO" value={datos.bautismo_novio || null} onChange={(id) => set('bautismo_novio', id)} />
                <BautismoBuscador label="BAUTISMO DE LA NOVIA" value={datos.bautismo_novia || null} onChange={(id) => set('bautismo_novia', id)} />
              </div>
              <p className="text-[10px] text-slate-400 normal-case">Se emitirá una nota marginal de matrimonio en cada bautismo elegido (requiere sacerdote celebrante).</p>
            </fieldset>
          )}

          <div className="grid grid-cols-2 gap-3">
            {ROLES.map(({ rol, label }) => (
              <NombreFieldset key={rol} label={label} value={datos[rol]} onChange={(v) => set(rol, v)} />
            ))}
          </div>

          <div className="grid grid-cols-4 gap-3">
            {texto('OFICIALÍA REG. CIVIL', datos.reg_civil_oficialia, (v) => set('reg_civil_oficialia', v))}
            {texto('LIBRO REG. CIVIL', datos.reg_civil_libro, (v) => set('reg_civil_libro', v))}
            {texto('PARTIDA REG. CIVIL', datos.reg_civil_partida, (v) => set('reg_civil_partida', v))}
            <div>
              <label className={labelCls}>FECHA REG. CIVIL</label>
              <input type="date" value={datos.reg_civil_fecha || ''} onChange={(e) => set('reg_civil_fecha', e.target.value)} className={inputCls} />
            </div>
          </div>

          <div>
            <label className={labelCls}>NOTAS MARGINALES</label>
            <textarea rows={2} value={datos.observaciones || ''} onChange={(e) => set('observaciones', e.target.value.toUpperCase())} className={inputCls} />
          </div>

          <div>
            <label className={labelCls}>NOTA INTERNA (NO SALE EN EL CERTIFICADO)</label>
            <textarea rows={2} value={datos.nota_interna || ''} onChange={(e) => set('nota_interna', e.target.value.toUpperCase())} className={inputCls} />
          </div>

          <div className="pt-3 flex justify-end space-x-2">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold cursor-pointer">
              CANCELAR
            </button>
            <button type="submit" disabled={guardando} className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-black cursor-pointer flex items-center gap-2">
              <Save className="w-4 h-4" />
              {guardando ? 'GUARDANDO...' : 'GUARDAR PARTIDA'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

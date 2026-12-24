import React, { useState } from 'react';
import { Plus } from 'lucide-react';
import type { CapillaOpcion, LibroSacramental, OpcionSacerdote, PersonaNombre, SacerdoteRef } from '../../domain/types';
import { inputCls, labelCls, nombreVacio } from './utils';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { useAuth } from '../../hooks/useAuth';
import { puedeEnlazarPropios } from '../../utils/cuenta';
import { opcionesSacerdote } from './sacerdotes';
import { partidasService } from '../../services/partidas';
import { mensajeErrorApi } from '../../services/bautismos';

/** Casilla de texto con etiqueta (las etiquetas tienen altura fija para alinear la fila). */
export const CampoTexto: React.FC<{
  label: string;
  value?: string | null;
  onChange: (v: string) => void;
  required?: boolean;
  type?: 'text' | 'date';
  className?: string;
}> = ({ label, value, onChange, required = false, type = 'text', className = '' }) => (
  <div className={`min-w-0 ${className}`}>
    <label className={labelCls}>{label}{required && ' *'}</label>
    <input
      type={type}
      required={required}
      value={value || ''}
      onChange={(e) => onChange(type === 'date' ? e.target.value : e.target.value.toUpperCase())}
      className={inputCls}
    />
  </div>
);

/**
 * Sacerdote de la parroquia (`sacerdotes`, ver useSacerdotes) o nuevo, solo con el nombre. El nuevo queda como propio si
 * lo registra la administración o el párroco y como invitado si lo registra otro; los invitados celebran, no certifican.
 */
export const SacerdoteSelect: React.FC<{
  label: string;
  sacerdotes: OpcionSacerdote[];
  value: SacerdoteRef | null;
  /** Nombre del que la partida ya tiene, por si ya no está en la parroquia */
  nombreActual?: string | null;
  admiteInvitado?: boolean;
  onChange: (v: SacerdoteRef | null) => void;
}> = ({ label, sacerdotes, value, nombreActual, admiteInvitado = false, onChange }) => {
  const enlazaPropios = puedeEnlazarPropios(useAuth().user);
  const nuevo = !!value && 'nueva' in value;
  const actual = value && 'id' in value ? value.id : nuevo ? '__nuevo' : '';
  return (
    <div className="min-w-0">
      <label className={labelCls}>{label}</label>
      <SelectBuscador
        value={actual}
        onChange={(v) => onChange(v === '' ? null : v === '__nuevo' ? { nueva: nombreVacio() } : { id: v })}
        className={inputCls}
        placeholder="— SIN REGISTRAR —"
        opciones={[
          ...opcionesSacerdote(sacerdotes, nuevo ? '' : actual, nombreActual, admiteInvitado),
          ...(enlazaPropios ? [{ value: '__nuevo', label: '+ REGISTRAR NUEVO SACERDOTE' }]
            : admiteInvitado ? [{ value: '__nuevo', label: '+ AGREGAR PADRE INVITADO' }] : []),
        ]}
      />
      {nuevo && (
        <input
          required
          autoFocus
          placeholder="NOMBRE COMPLETO (EJ. P. JUAN PEREZ)"
          value={value.nueva.nombres}
          onChange={(e) => onChange({ nueva: { nombres: e.target.value.toUpperCase() } })}
          className={`${inputCls} mt-2`}
        />
      )}
    </div>
  );
};

/** Selector de libro (solo el número) con botón para crear uno nuevo. */
export const LibroSelect: React.FC<{
  label: string;
  libros: LibroSacramental[];
  value: string;
  onChange: (id: string) => void;
  onNuevoLibro: () => void;
}> = ({ label, libros, value, onChange, onNuevoLibro }) => (
  <div className="min-w-0">
    <label className={labelCls}>{label} *</label>
    <div className="flex gap-2">
      {/* min-w-0: sin esto el texto del selector empuja el botón sobre las casillas vecinas */}
      <div className="flex-1 min-w-0">
        <SelectBuscador required value={value} onChange={onChange} className={inputCls} placeholder="SELECCIONE UN LIBRO"
          opciones={libros.map((l) => ({ value: l.id, label: `LIBRO ${l.numero_libro}` }))} />
      </div>
      <button
        type="button"
        onClick={onNuevoLibro}
        title="Crear un libro nuevo en su capilla"
        className="shrink-0 px-3 rounded-lg bg-blue-50 dark:bg-slate-800 border border-blue-200 dark:border-slate-700 text-blue-700 dark:text-blue-300 hover:bg-blue-600 hover:text-white cursor-pointer whitespace-nowrap"
      >
        + Libro
      </button>
    </div>
  </div>
);

/** Fila de ubicación canónica: libro (con + LIBRO), folio y partida; en pantallas angostas el libro ocupa su propia fila. */
export const UbicacionCampos: React.FC<{
  labelLibro: string;
  libros: LibroSacramental[];
  libro: string;
  folio: string;
  partida: string;
  onChange: (campo: 'libro' | 'numero_folio' | 'numero_partida', valor: string) => void;
  onNuevoLibro: () => void;
}> = ({ labelLibro, libros, libro, folio, partida, onChange, onNuevoLibro }) => (
  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
    <div className="col-span-2">
      <LibroSelect label={labelLibro} libros={libros} value={libro} onChange={(v) => onChange('libro', v)} onNuevoLibro={onNuevoLibro} />
    </div>
    <CampoTexto label="FOLIO / PÁGINA" required value={folio} onChange={(v) => onChange('numero_folio', v)} />
    <CampoTexto label="PARTIDA" required value={partida} onChange={(v) => onChange('numero_partida', v)} />
  </div>
);

/** Persona registrada solo con nombre (padres, padrinos, testigos). */
export const NombreFieldset: React.FC<{
  label: string;
  value?: PersonaNombre | null;
  onChange: (v: PersonaNombre) => void;
}> = ({ label, value, onChange }) => (
  <fieldset className="p-3 rounded-xl border border-slate-100 dark:border-slate-800 min-w-0">
    <legend className="px-1 text-slate-500">{label}</legend>
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
      {(['nombres', 'apellido_paterno', 'apellido_materno'] as const).map((campo) => (
        <input
          key={campo}
          placeholder={campo === 'nombres' ? 'NOMBRES' : campo === 'apellido_paterno' ? 'AP. PATERNO' : 'AP. MATERNO'}
          title={campo === 'nombres' ? 'Nombres' : campo === 'apellido_paterno' ? 'Apellido paterno' : 'Apellido materno'}
          value={value?.[campo] || ''}
          onChange={(e) => onChange({ ...nombreVacio(value), [campo]: e.target.value.toUpperCase() })}
          className={inputCls}
        />
      ))}
    </div>
  </fieldset>
);

/**
 * Parroquia/capilla donde fue bautizado: cualquier capilla registrada. Si no existe, se crea
 * en el momento solo con el nombre (sus demás datos se completan después en Capillas).
 */
export const CapillaBautismoSelect: React.FC<{
  label: string;
  value?: string | null;
  onChange: (id: string | null) => void;
  capillas: CapillaOpcion[];
  onCapillaCreada: (c: CapillaOpcion) => void;
}> = ({ label, value, onChange, capillas, onCapillaCreada }) => {
  const [creando, setCreando] = useState(false);
  const [nombre, setNombre] = useState('');
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');

  const crear = async () => {
    if (!nombre.trim()) return;
    setGuardando(true);
    setError('');
    try {
      const capilla = await partidasService.crearCapillaRapida(nombre);
      onCapillaCreada(capilla);
      onChange(capilla.id);
      setCreando(false);
      setNombre('');
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO CREAR LA CAPILLA'));
    } finally {
      setGuardando(false);
    }
  };

  return (
    <div className="min-w-0">
      <label className={labelCls}>{label}</label>
      <div className="flex gap-2">
        <div className="flex-1 min-w-0">
          <SelectBuscador value={value || ''} onChange={(v) => onChange(v || null)} className={inputCls} placeholder="— SIN DATOS —"
            opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
        </div>
        <button type="button" onClick={() => setCreando((v) => !v)} title="Registrar una capilla que no está en la lista (solo el nombre)"
          className="shrink-0 px-3 rounded-lg bg-blue-50 dark:bg-slate-800 border border-blue-200 dark:border-slate-700 text-blue-700 dark:text-blue-300 hover:bg-blue-600 hover:text-white cursor-pointer whitespace-nowrap flex items-center gap-1">
          <Plus className="w-3.5 h-3.5" /> Capilla
        </button>
      </div>
      {creando && (
        <div className="mt-2 flex gap-2">
          <input autoFocus placeholder="NOMBRE DE LA CAPILLA O PARROQUIA" value={nombre}
            onChange={(e) => setNombre(e.target.value.toUpperCase())}
            onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); crear(); } }}
            className={`${inputCls} flex-1 min-w-0`} />
          <button type="button" onClick={crear} disabled={guardando || !nombre.trim()}
            className="shrink-0 px-3 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold cursor-pointer">
            {guardando ? '...' : 'CREAR'}
          </button>
        </div>
      )}
      {error && <p className="mt-1 text-[10px] text-rose-600 normal-case">{error}</p>}
    </div>
  );
};

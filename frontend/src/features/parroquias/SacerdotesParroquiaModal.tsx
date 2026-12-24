import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link2, Save, Search, UserPlus, X } from 'lucide-react';
import type { Parroquia, Persona, PersonaNombre, SacerdoteParroquia, VinculoSacerdote } from '../../domain/types';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { mensajeErrorApi } from '../../services/bautismos';
import { partidasService } from '../../services/partidas';
import { sacerdotesService } from '../../services/sacerdotes';
import { nombrePropio } from '../../utils/texto';
import { CampoTexto } from '../partidas/Campos';
import { inputCls, labelCls, nombreVacio } from '../partidas/utils';

interface Props {
  parroquia: Parroquia;
  /** Solo ergonomía: el backend valida que los propios los enlacen la administración o el párroco */
  puedeEnlazarPropios: boolean;
  onClose: () => void;
  onCambio: (tipo: 'creado' | 'eliminado', mensaje: string) => void;
}

const botonPrimario = 'px-4 py-2 text-sm font-semibold rounded-lg bg-azul hover:bg-azul-fuerte disabled:opacity-50 text-white inline-flex items-center gap-2 cursor-pointer';
const botonSecundario = 'px-4 py-2 text-sm font-semibold rounded-lg border border-borde-campo dark:border-slate-600 text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 inline-flex items-center gap-2 cursor-pointer';
const botonTexto = 'px-3 py-1.5 text-sm font-semibold rounded-lg text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer';

const NUEVO = '__nuevo';

/** Elegir un sacerdote registrado o escribir uno nuevo, como propio o como invitado. */
const AgregarForm: React.FC<{
  vinculo: VinculoSacerdote;
  candidatos: Persona[];
  guardando: boolean;
  onCancelar: () => void;
  onGuardar: (s: { persona: string } | { nueva: PersonaNombre }) => void;
}> = ({ vinculo, candidatos, guardando, onCancelar, onGuardar }) => {
  const [persona, setPersona] = useState('');
  const [nueva, setNueva] = useState<PersonaNombre>(nombreVacio());
  const esNuevo = persona === NUEVO;
  const set = (campo: keyof PersonaNombre) => (v: string) => setNueva((n) => ({ ...n, [campo]: v }));
  return (
    <form
      onSubmit={(e) => { e.preventDefault(); onGuardar(esNuevo ? { nueva } : { persona }); }}
      className="p-4 rounded-xl border border-linea dark:border-slate-700 bg-bruma dark:bg-slate-800/40 space-y-3"
    >
      <div>
        <label className={labelCls}>{vinculo === 'PROPIO' ? 'Sacerdote de esta parroquia *' : 'Padre invitado *'}</label>
        <SelectBuscador required value={persona} onChange={setPersona} className={inputCls} placeholder="ELIJA UN SACERDOTE"
          opciones={[
            { value: NUEVO, label: '+ NO ESTÁ EN LA LISTA: REGISTRARLO' },
            ...candidatos.map((c) => ({ value: c.id || '', label: c.nombre_completo || '' })),
          ]} />
      </div>
      {esNuevo && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <CampoTexto label="Nombres" required value={nueva.nombres} onChange={set('nombres')} />
          <CampoTexto label="Apellido paterno" required value={nueva.apellido_paterno} onChange={set('apellido_paterno')} />
          <CampoTexto label="Apellido materno" value={nueva.apellido_materno} onChange={set('apellido_materno')} />
        </div>
      )}
      <p className="text-xs text-gris dark:text-slate-400">
        {vinculo === 'PROPIO'
          ? 'Podrá celebrar, certificar y autorizar notas en todas las capillas de la parroquia.'
          : 'Podrá celebrar en todas las capillas de la parroquia, pero no certificar partidas ni autorizar notas.'}
      </p>
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onCancelar} className={botonTexto}>Cancelar</button>
        <button type="submit" disabled={guardando || !persona} className={botonPrimario}>
          <Save className="w-4 h-4" /> {guardando ? 'Guardando...' : vinculo === 'PROPIO' ? 'Enlazar' : 'Agregar'}
        </button>
      </div>
    </form>
  );
};

export const SacerdotesParroquiaModal: React.FC<Props> = ({ parroquia, puedeEnlazarPropios, onClose, onCambio }) => {
  const [enlaces, setEnlaces] = useState<SacerdoteParroquia[]>([]);
  const [todos, setTodos] = useState<Persona[]>([]);
  const [cargando, setCargando] = useState(true);
  const [agregando, setAgregando] = useState<VinculoSacerdote | null>(null);
  const [quitando, setQuitando] = useState('');
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const [q, setQ] = useState('');

  const cargar = useCallback(
    () => Promise.all([sacerdotesService.deParroquia(parroquia.id), partidasService.getSacerdotes()])
      .then(([e, t]) => { setEnlaces(e); setTodos(t); })
      .catch((err) => setError(mensajeErrorApi(err, 'No se pudieron cargar los sacerdotes.')))
      .finally(() => setCargando(false)),
    [parroquia.id],
  );
  useEffect(() => { cargar(); }, [cargar]);

  const candidatos = useMemo(() => {
    const ya = new Set(enlaces.map((e) => e.persona));
    return todos.filter((t) => t.id && !ya.has(t.id) && t.estado !== 'INACTIVO');
  }, [enlaces, todos]);

  const ejecutar = async (accion: () => Promise<unknown>, tipo: 'creado' | 'eliminado', mensaje: string) => {
    setGuardando(true);
    setError('');
    try {
      await accion();
      setAgregando(null);
      setQuitando('');
      onCambio(tipo, mensaje);
      await cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'No se pudo guardar el cambio.'));
    } finally {
      setGuardando(false);
    }
  };

  const palabras = q.trim().toUpperCase().split(/\s+/);
  const visibles = enlaces.filter((e) => palabras.every((p) => e.nombre_completo.toUpperCase().includes(p)));
  const abrir = (v: VinculoSacerdote) => { setError(''); setAgregando(v); };

  const grupo = (titulo: string, vinculo: VinculoSacerdote, vacio: string) => {
    const filas = visibles.filter((e) => e.vinculo === vinculo);
    const puedeQuitar = vinculo === 'INVITADO' || puedeEnlazarPropios;
    return (
      <section>
        <h4 className="font-titulo text-lg font-bold text-texto dark:text-slate-100">{titulo} <span className="text-gris dark:text-slate-400 font-normal">{filas.length}</span></h4>
        {filas.length === 0 && <p className="py-2 text-sm text-gris dark:text-slate-400">{q.trim() ? 'Ninguno coincide con la búsqueda.' : vacio}</p>}
        <ul className="divide-y divide-linea dark:divide-slate-800">
          {filas.map((e) => (
            <li key={e.id} className="min-h-11 py-1 flex items-center justify-between gap-3">
              <span className="min-w-0">
                <span className="block font-titulo text-base text-texto dark:text-slate-100">{nombrePropio(e.nombre_completo)}</span>
                {e.parroquia_origen && <span className="block text-xs text-gris dark:text-slate-400">De {nombrePropio(e.parroquia_origen)}</span>}
              </span>
              {puedeQuitar && (quitando === e.id ? (
                <span className="shrink-0 flex items-center gap-1">
                  <button type="button" onClick={() => setQuitando('')} className={botonTexto}>No</button>
                  <button type="button" disabled={guardando} className="px-3 py-1.5 text-sm font-semibold rounded-lg text-anulada hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                    onClick={() => ejecutar(() => sacerdotesService.quitar(e.id), 'eliminado', 'Sacerdote quitado de la parroquia')}>
                    Sí, quitar
                  </button>
                </span>
              ) : (
                <button type="button" onClick={() => setQuitando(e.id)} className={`shrink-0 ${botonTexto}`} aria-label={`Quitar a ${nombrePropio(e.nombre_completo)}`}>Quitar</button>
              ))}
            </li>
          ))}
        </ul>
      </section>
    );
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in">
      <div role="dialog" aria-modal="true" aria-labelledby="titulo-sacerdotes"
        className="relative w-full max-w-2xl h-[90vh] flex flex-col gap-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-4 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 id="titulo-sacerdotes" className="font-titulo text-2xl font-bold text-texto dark:text-slate-100">Sacerdotes</h3>
            <p className="text-sm text-gris dark:text-slate-400">{nombrePropio(parroquia.nombre)}. Los comparten todas sus capillas.</p>
          </div>
          <button type="button" onClick={onClose} title="Cerrar" aria-label="Cerrar" className="p-1.5 rounded-lg text-gris hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-5 h-5" /></button>
        </div>
        {!agregando && (
          <div className="flex flex-wrap gap-2">
            {puedeEnlazarPropios && (
              <button type="button" onClick={() => abrir('PROPIO')} className={botonPrimario}><Link2 className="w-4 h-4" /> Enlazar sacerdote</button>
            )}
            <button type="button" onClick={() => abrir('INVITADO')} className={puedeEnlazarPropios ? botonSecundario : botonPrimario}>
              <UserPlus className="w-4 h-4" /> Agregar padre invitado
            </button>
          </div>
        )}
        {error && <p role="alert" className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-sm text-rose-700 dark:text-rose-300">{error}</p>}
        {agregando && (
          <AgregarForm key={agregando} vinculo={agregando} candidatos={candidatos} guardando={guardando}
            onCancelar={() => { setAgregando(null); setError(''); }}
            onGuardar={(s) => ejecutar(() => sacerdotesService.agregar(parroquia.id, agregando, s), 'creado',
              agregando === 'PROPIO' ? 'Sacerdote enlazado a la parroquia' : 'Padre invitado agregado')} />
        )}
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
          <input value={q} onChange={(e) => setQ(e.target.value.toUpperCase())} placeholder="BUSCAR POR NOMBRE" aria-label="Buscar sacerdote" className={`${inputCls} pl-9`} />
        </div>
        <div className="flex-1 min-h-0 overflow-y-auto space-y-5 pr-1">
          {cargando ? <p className="text-sm text-gris">Cargando sacerdotes...</p> : (
            <>
              {grupo('Invitados', 'INVITADO', 'No hay padres invitados.')}
              {grupo('De la parroquia', 'PROPIO', 'Aún no hay sacerdotes enlazados.')}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

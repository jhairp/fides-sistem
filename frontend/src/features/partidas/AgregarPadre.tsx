import React, { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { Save, UserPlus, UserRoundPlus } from 'lucide-react';
import type { OpcionSacerdote, Persona, PersonaNombre, SacerdoteParroquia, VinculoSacerdote } from '../../domain/types';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { useAuth } from '../../hooks/useAuth';
import { mensajeErrorApi } from '../../services/bautismos';
import { partidasService } from '../../services/partidas';
import { sacerdotesService, type DestinoSacerdote } from '../../services/sacerdotes';
import { puedeEnlazarPropios } from '../../utils/cuenta';
import { CampoTexto } from './Campos';
import { inputCls, labelCls, nombreVacio } from './utils';

/** ENLAZAR e INVITAR eligen a uno registrado; NUEVO lo registra y pregunta si es invitado o de la parroquia. */
export type ModoPadre = 'ENLAZAR' | 'INVITAR' | 'NUEVO';

const TITULOS: Record<ModoPadre, string> = {
  ENLAZAR: 'Enlazar sacerdote', INVITAR: 'Agregar padre invitado', NUEVO: 'Registrar nuevo padre',
};
const AYUDA: Record<VinculoSacerdote, string> = {
  PROPIO: 'Podrá celebrar, certificar y autorizar notas en todas las capillas de la parroquia.',
  INVITADO: 'Podrá celebrar en todas las capillas de la parroquia, pero no certificar partidas ni autorizar notas.',
};

/** Guarda de inmediato y entrega el sacerdote ya enlazado a la parroquia de `destino`. */
export const AgregarPadreForm: React.FC<{
  modo: ModoPadre;
  destino: DestinoSacerdote;
  /** Ids de los que ya están en la parroquia: no se ofrecen */
  yaEstan: string[];
  /** Solo registrar de la parroquia (notas marginales: el invitado no las autoriza) */
  soloPropio?: boolean;
  onCancelar: () => void;
  onAgregado: (s: SacerdoteParroquia) => void;
}> = ({ modo, destino, yaEstan, soloPropio, onCancelar, onAgregado }) => {
  // Solo ergonomía: el backend valida quién enlaza sacerdotes de la parroquia
  const enlazaPropios = puedeEnlazarPropios(useAuth().user);
  const [vinculo, setVinculo] = useState<VinculoSacerdote | ''>(
    modo === 'ENLAZAR' || soloPropio ? 'PROPIO' : modo === 'INVITAR' || !enlazaPropios ? 'INVITADO' : '');
  const [todos, setTodos] = useState<Persona[] | null>(null);
  const [persona, setPersona] = useState('');
  const [nueva, setNueva] = useState<PersonaNombre>(nombreVacio());
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const set = (campo: keyof PersonaNombre) => (v: string) => setNueva((n) => ({ ...n, [campo]: v }));

  useEffect(() => {
    if (modo === 'NUEVO') return;
    partidasService.getSacerdotes().then(setTodos)
      .catch((err) => setError(mensajeErrorApi(err, 'No se pudieron cargar los sacerdotes.')));
  }, [modo]);
  const candidatos = (todos || []).filter((t) => t.id && !yaEstan.includes(t.id) && t.estado !== 'INACTIVO');

  const guardar = async (e: React.FormEvent) => {
    e.preventDefault();
    e.stopPropagation(); // en un portal, el envío llegaría también al formulario de la partida
    if (!vinculo) return;
    setGuardando(true);
    setError('');
    try {
      onAgregado(await sacerdotesService.agregar(destino, vinculo, modo === 'NUEVO' ? { nueva } : { persona }));
    } catch (err) {
      setError(mensajeErrorApi(err, 'No se pudo guardar el sacerdote.'));
      setGuardando(false);
    }
  };

  return (
    <form onSubmit={guardar} className="space-y-3">
      <h4 className="font-titulo text-lg font-bold text-texto dark:text-slate-100">{TITULOS[modo]}</h4>
      {modo === 'NUEVO' ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <CampoTexto label="Nombres" required value={nueva.nombres} onChange={set('nombres')} />
            <CampoTexto label="Apellido paterno" required value={nueva.apellido_paterno} onChange={set('apellido_paterno')} />
            <CampoTexto label="Apellido materno" value={nueva.apellido_materno} onChange={set('apellido_materno')} />
          </div>
          {!soloPropio && (
            <fieldset>
              <legend className="mb-1 text-xs font-medium text-texto dark:text-slate-300">Este padre es *</legend>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {([['INVITADO', 'Invitado de otra parroquia'], ['PROPIO', 'Pertenece a la parroquia']] as const).map(([v, texto]) => {
                  const bloqueado = v === 'PROPIO' && !enlazaPropios;
                  return (
                    <label key={v} className={`flex items-center gap-2 min-h-11 px-3 rounded-lg border text-sm font-semibold text-texto dark:text-slate-100 ${
                      vinculo === v ? 'border-azul bg-cielo dark:bg-blue-950' : 'border-borde-campo dark:border-slate-600'
                    } ${bloqueado ? 'opacity-50' : 'cursor-pointer'}`}>
                      <input type="radio" name="vinculo-padre" required checked={vinculo === v} disabled={bloqueado} onChange={() => setVinculo(v)} />
                      {texto}
                    </label>
                  );
                })}
              </div>
              {!enlazaPropios && (
                <p className="mt-1 text-xs text-gris dark:text-slate-400">Los de la parroquia los registran el párroco o la administración.</p>
              )}
            </fieldset>
          )}
        </>
      ) : (
        <div>
          <label className={labelCls}>{modo === 'ENLAZAR' ? 'Sacerdote de esta parroquia *' : 'Padre invitado *'}</label>
          {todos && candidatos.length === 0 ? (
            <p className="text-sm text-gris dark:text-slate-400">Todos los sacerdotes registrados ya están en la parroquia. Use «Registrar nuevo padre».</p>
          ) : (
            <SelectBuscador required value={persona} onChange={setPersona} className={inputCls} placeholder={todos ? 'ELIJA UN SACERDOTE' : 'CARGANDO...'}
              opciones={candidatos.map((c) => ({ value: c.id || '', label: c.nombre_completo || '' }))} />
          )}
        </div>
      )}
      {vinculo && <p className="text-xs text-gris dark:text-slate-400">{AYUDA[vinculo]}</p>}
      {error && <p role="alert" className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-sm text-rose-700 dark:text-rose-300">{error}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onCancelar} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
        <button type="submit" disabled={guardando || (modo !== 'NUEVO' && !persona)}
          className="px-5 py-2 text-sm font-semibold rounded-lg bg-azul hover:bg-azul-fuerte disabled:opacity-50 text-white inline-flex items-center gap-2 cursor-pointer">
          <Save className="w-4 h-4" /> {guardando ? 'Guardando...' : 'Guardar'}
        </button>
      </div>
    </form>
  );
};

/** Botones del formulario de una partida o nota: agregan el padre a la parroquia de la capilla sin salir del registro. */
export const BotonesPadre: React.FC<{
  capilla?: string | null;
  sacerdotes: OpcionSacerdote[];
  soloPropio?: boolean;
  onAgregado: (s: OpcionSacerdote) => void;
}> = ({ capilla, sacerdotes, soloPropio, onAgregado }) => {
  const [modo, setModo] = useState<ModoPadre | null>(null);
  const enlazaPropios = puedeEnlazarPropios(useAuth().user);
  if (soloPropio && !enlazaPropios) return null;
  const boton = (m: ModoPadre, icono: React.ReactNode) => (
    <button type="button" disabled={!capilla} onClick={() => setModo(m)}
      className="min-h-9 px-3 py-1.5 rounded-lg border border-borde-campo dark:border-slate-600 text-sm font-semibold normal-case text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 disabled:opacity-50 disabled:cursor-not-allowed inline-flex items-center gap-2 cursor-pointer">
      {icono} {TITULOS[m]}
    </button>
  );
  return (
    <div className="flex flex-wrap items-center gap-2">
      {!soloPropio && boton('INVITAR', <UserPlus className="w-4 h-4" />)}
      {boton('NUEVO', <UserRoundPlus className="w-4 h-4" />)}
      {!capilla && <span className="text-xs font-normal normal-case text-gris dark:text-slate-400">Elija primero {soloPropio ? 'la partida' : 'el libro'}.</span>}
      {modo && capilla && createPortal(
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in">
          <div role="dialog" aria-modal="true" aria-label={TITULOS[modo]}
            className="w-full max-w-2xl max-h-[92vh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-4 sm:p-6">
            <AgregarPadreForm modo={modo} destino={{ capilla }} yaEstan={sacerdotes.map((s) => s.id)} soloPropio={soloPropio}
              onCancelar={() => setModo(null)}
              onAgregado={(s) => { setModo(null); onAgregado({ id: s.persona, nombre_completo: s.nombre_completo, vinculo: s.vinculo }); }} />
          </div>
        </div>, document.body)}
    </div>
  );
};

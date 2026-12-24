import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Link2, UserPlus, UserRoundPlus } from 'lucide-react';
import type { EstadoSacerdote, Parroquia, SacerdoteParroquia } from '../../domain/types';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { FeatureTable, type TableColumn } from '../../components/common/FeatureTable';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import { mensajeErrorApi } from '../../services/bautismos';
import { institucionService } from '../../services/institucion';
import { sacerdotesService } from '../../services/sacerdotes';
import { puedeEnlazarPropios } from '../../utils/cuenta';
import { nombrePropio } from '../../utils/texto';
import { AgregarPadreForm, type ModoPadre } from '../partidas/AgregarPadre';
import { inputCls, labelCls } from '../partidas/utils';

const ESTADOS: { value: EstadoSacerdote; label: string; plural: string }[] = [
  { value: 'ACTIVO', label: 'Activo', plural: 'Activos' },
  { value: 'INACTIVO', label: 'Inactivo', plural: 'Inactivos' },
  { value: 'FALLECIDO', label: 'Fallecido', plural: 'Fallecidos' },
];
const DECADAS = [2020, 2010, 2000, 1990, 1980, 1970];

const botonPrimario = 'px-4 py-2 text-sm font-semibold rounded-lg bg-azul hover:bg-azul-fuerte disabled:opacity-50 text-white inline-flex items-center gap-2 cursor-pointer';
const botonSecundario = 'px-4 py-2 text-sm font-semibold rounded-lg border border-borde-campo dark:border-slate-600 text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 disabled:opacity-50 inline-flex items-center gap-2 cursor-pointer';
const botonTexto = 'px-3 py-1.5 text-sm font-semibold rounded-lg text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer';

/** Sacerdotes de una parroquia y su estado: los activos reciben eventos; todos pueden figurar en los registros. */
export const SacerdotesFeature: React.FC = () => {
  const { user } = useAuth();
  // Solo ergonomía: el backend valida rol y jurisdicción
  const gestiona = puedeEnlazarPropios(user);
  const esAdmin = gestiona && user?.role !== 'PARROCO';
  const [params, setParams] = useSearchParams();
  const [parroquias, setParroquias] = useState<Parroquia[]>([]);
  const [porDefecto, setPorDefecto] = useState('');
  const parroquia = params.get('parroquia') || porDefecto;

  const [filas, setFilas] = useState<SacerdoteParroquia[]>([]);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState('');
  const [estado, setEstado] = useState('');
  const [vinculo, setVinculo] = useState('');
  const [antesDe, setAntesDe] = useState('');
  const [elegidos, setElegidos] = useState<Set<string>>(new Set());
  const [agregando, setAgregando] = useState<ModoPadre | null>(null);
  const [quitando, setQuitando] = useState('');
  const [guardando, setGuardando] = useState(false);
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  useEffect(() => {
    Promise.all([institucionService.getParroquias(), institucionService.getCapillas()])
      .then(([todas, capillas]) => {
        const propias = todas.filter((p) => p.en_jurisdiccion && p.estado === 'ACTIVA');
        const sede = capillas.find((c) => c.es_sede_principal)?.parroquia;
        setParroquias(propias);
        setPorDefecto((propias.find((p) => p.id === sede) || propias[0])?.id || '');
        if (!propias.length) setLoading(false);
      })
      .catch((err) => { setLoading(false); triggerAlert('error', mensajeErrorApi(err, 'No se pudieron cargar las parroquias.'), 3500); });
  }, [triggerAlert]);

  const cargar = useCallback(
    () => (parroquia ? sacerdotesService.deParroquia(parroquia)
      .then(setFilas)
      .catch((err) => { setFilas([]); triggerAlert('error', mensajeErrorApi(err, 'No se pudieron cargar los sacerdotes.'), 3500); })
      .finally(() => setLoading(false)) : Promise.resolve()),
    [parroquia, triggerAlert]);
  useEffect(() => { cargar(); }, [cargar]);

  const cambiarParroquia = (id: string) => {
    setLoading(true);
    setElegidos(new Set());
    setAgregando(null);
    setParams({ parroquia: id }, { replace: true });
  };

  const ejecutar = async (accion: () => Promise<unknown>, tipo: 'editado' | 'eliminado', mensaje: string) => {
    setGuardando(true);
    try {
      await accion();
      triggerAlert(tipo, mensaje);
      setElegidos(new Set());
      setQuitando('');
      await cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'No se pudo guardar el cambio.'), 6000);
    } finally {
      setGuardando(false);
    }
  };
  const cambiarEstado = (personas: string[], nuevo: EstadoSacerdote) =>
    ejecutar(() => sacerdotesService.cambiarEstado(parroquia, personas, nuevo), 'editado',
      personas.length === 1 ? 'Estado del sacerdote actualizado' : `${personas.length} sacerdotes actualizados`);

  // El estado de un invitado lo decide la parroquia a la que pertenece
  const editable = (f: SacerdoteParroquia) => gestiona && (esAdmin || !f.parroquia_origen);
  const palabras = q.trim().split(/\s+/);
  const visibles = filas.filter((f) =>
    palabras.every((p) => f.nombre_completo.toUpperCase().includes(p))
    && (!estado || f.estado === estado) && (!vinculo || f.vinculo === vinculo)
    && (!antesDe || (antesDe === 'NUNCA' ? !f.ultimo_registro : !!f.ultimo_registro && f.ultimo_registro < `${antesDe}-01-01`)));
  const seleccionables = visibles.filter(editable).map((f) => f.persona);
  const todosElegidos = seleccionables.length > 0 && seleccionables.every((id) => elegidos.has(id));
  // Al cambiar un filtro, lo elegido que deja de verse no se modifica
  const seleccion = seleccionables.filter((id) => elegidos.has(id));
  const alternar = (id: string) => setElegidos((s) => {
    const n = new Set(s);
    if (!n.delete(id)) n.add(id);
    return n;
  });

  const columns: TableColumn<SacerdoteParroquia>[] = [
    ...(gestiona ? [{
      header: 'Elegir',
      className: 'text-center w-16',
      render: (f: SacerdoteParroquia) => editable(f) && (
        <input type="checkbox" className="w-4.5 h-4.5 accent-azul cursor-pointer" checked={elegidos.has(f.persona)}
          onChange={() => alternar(f.persona)} aria-label={`Elegir a ${nombrePropio(f.nombre_completo)}`} />
      ),
    }] : []),
    { header: 'Nombre', render: (f) => <span className="font-titulo text-base">{nombrePropio(f.nombre_completo)}</span> },
    {
      header: 'Pertenece a',
      render: (f) => (f.vinculo === 'PROPIO' ? 'Esta parroquia' : `Invitado${f.parroquia_origen ? ` de ${nombrePropio(f.parroquia_origen)}` : ''}`),
    },
    { header: 'Registros', className: 'text-right', render: (f) => f.registros.toLocaleString('es-BO') },
    { header: 'Último registro', render: (f) => (f.ultimo_registro ? f.ultimo_registro.split('-').reverse().join('/') : 'Ninguno') },
    {
      header: 'Estado',
      render: (f) => (editable(f) ? (
        <select value={f.estado} disabled={guardando} aria-label={`Estado de ${nombrePropio(f.nombre_completo)}`}
          onChange={(e) => cambiarEstado([f.persona], e.target.value as EstadoSacerdote)}
          className="h-9 px-2 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-texto dark:text-slate-200 text-sm font-semibold cursor-pointer">
          {ESTADOS.map((e) => <option key={e.value} value={e.value}>{e.label}</option>)}
        </select>
      ) : ESTADOS.find((e) => e.value === f.estado)?.label),
    },
    {
      header: 'Acciones',
      className: 'text-center',
      render: (f) => ((gestiona || f.vinculo === 'INVITADO') && (quitando === f.id ? (
        <span className="inline-flex items-center gap-1">
          <button type="button" onClick={() => setQuitando('')} className={botonTexto}>No</button>
          <button type="button" disabled={guardando} className="px-3 py-1.5 text-sm font-semibold rounded-lg text-anulada hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
            onClick={() => ejecutar(() => sacerdotesService.quitar(f.id), 'eliminado', 'Sacerdote quitado de la parroquia')}>
            Sí, quitar
          </button>
        </span>
      ) : (
        <button type="button" onClick={() => setQuitando(f.id)} className={botonTexto} aria-label={`Quitar a ${nombrePropio(f.nombre_completo)}`}>Quitar</button>
      ))),
    },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <FeatureHeader
        title="Sacerdotes"
        description="Los activos pueden recibir misas y eventos. Los inactivos y fallecidos ya no, pero se pueden elegir en bautizos, matrimonios y demás registros."
        action={parroquia ? (
          <>
            <button type="button" onClick={() => setAgregando('INVITAR')} className={botonSecundario}><UserPlus className="w-4 h-4" /> Agregar padre invitado</button>
            {gestiona && <button type="button" onClick={() => setAgregando('ENLAZAR')} className={botonSecundario}><Link2 className="w-4 h-4" /> Enlazar sacerdote</button>}
            <button type="button" onClick={() => setAgregando('NUEVO')} className={botonPrimario}><UserRoundPlus className="w-4 h-4" /> Registrar nuevo padre</button>
          </>
        ) : undefined}
      />
      {parroquias.length > 1 && (
        <div className="max-w-md">
          <label className={labelCls}>Parroquia</label>
          <SelectBuscador value={parroquia} onChange={cambiarParroquia} placeholder="" className={inputCls}
            opciones={parroquias.map((p) => ({ value: p.id, label: nombrePropio(p.nombre) }))} />
        </div>
      )}
      <FeatureSearchFilters
        searchTerm={q}
        onSearchTermChange={setQ}
        placeholder="Buscar por nombre"
        selectFilters={[
          { value: estado, onChange: setEstado, placeholder: 'Todos los estados', options: ESTADOS.map((e) => ({ value: e.value, label: e.plural })) },
          { value: vinculo, onChange: setVinculo, placeholder: 'Propios e invitados', options: [{ value: 'PROPIO', label: 'De la parroquia' }, { value: 'INVITADO', label: 'Invitados' }] },
          {
            value: antesDe, onChange: setAntesDe, placeholder: 'Cualquier último registro',
            options: [...DECADAS.map((a) => ({ value: String(a), label: `Último registro antes de ${a}` })), { value: 'NUNCA', label: 'Sin registros' }],
          },
        ]}
      />
      {gestiona && seleccionables.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 text-sm text-texto dark:text-slate-200">
          <button type="button" className={botonTexto} onClick={() => setElegidos(new Set(todosElegidos ? [] : seleccionables))}>
            {todosElegidos ? 'Quitar la selección' : `Elegir los ${seleccionables.length} de la lista`}
          </button>
          {seleccion.length > 0 && (
            <>
              <span>{seleccion.length} {seleccion.length === 1 ? 'elegido' : 'elegidos'}. Marcar como:</span>
              {ESTADOS.map((e) => (
                <button key={e.value} type="button" disabled={guardando} onClick={() => cambiarEstado(seleccion, e.value)} className={botonSecundario}>
                  {seleccion.length === 1 ? e.label : e.plural}
                </button>
              ))}
            </>
          )}
        </div>
      )}
      <FeatureTable title="Sacerdotes de la parroquia" columns={columns} data={visibles} loading={loading}
        emptyMessage={filas.length ? 'Ningún sacerdote coincide con la búsqueda.' : 'Aún no hay sacerdotes en esta parroquia.'} />
      {agregando && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in">
          <div role="dialog" aria-modal="true" aria-label="Agregar sacerdote"
            className="w-full max-w-2xl max-h-[92vh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-4 sm:p-6">
            <AgregarPadreForm key={agregando} modo={agregando} destino={{ parroquia }} yaEstan={filas.map((f) => f.persona)}
              onCancelar={() => setAgregando(null)}
              onAgregado={(s) => {
                setAgregando(null);
                triggerAlert('creado', s.vinculo === 'PROPIO' ? 'Sacerdote agregado a la parroquia' : 'Padre invitado agregado');
                cargar();
              }} />
          </div>
        </div>
      )}
    </div>
  );
};

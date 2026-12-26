import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Plus } from 'lucide-react';
import type { Capilla, LibroSacramental, SugerenciaCapacidad } from '../../domain/types';
import { institucionService } from '../../services/institucion';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { Button } from '../../components/common/Button';
import { Cargando } from '../../components/common/Cargando';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { SinCapillaAviso } from '../../components/common/SinCapillaAviso';
import { Transicion } from '../../components/common/Transicion';
import { nombrePropio } from '../../utils/texto';
import { Estante } from './components/Estante';
import { LibroDetalle } from './components/LibroDetalle';
import { AjustarCapacidadModal } from './modals/AjustarCapacidadModal';
import { LibroFormModal } from './modals/LibroFormModal';
import { SACRAMENTOS, contar, estaCompleto } from './utils';

// Solo ergonomía: crear libros = roles de escritura en su capilla; editar/cerrar/archivar = gobierno
const ROLES_GOBIERNO = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];
const TIPOS = SACRAMENTOS.map((s) => ({ label: s.plural, value: s.clave as string }));
const ESTADOS = [{ label: 'Abiertos', value: 'ABIERTO' }, { label: 'Cerrados', value: 'CERRADO' }, { label: 'Archivados', value: 'ARCHIVADO' }];
const LLENADO = [{ label: 'Completos', value: 'COMPLETO' }, { label: 'Incompletos', value: 'INCOMPLETO' }];

export const LibrosFeature: React.FC = () => {
  const { user } = useAuth();
  const esGobierno = !!user && (user.is_superuser || ROLES_GOBIERNO.includes(user.role || ''));
  const [params, setParams] = useSearchParams();
  const abierto = params.get('libro') || '';

  const [libros, setLibros] = useState<LibroSacramental[] | null>(null);
  const [sugerencias, setSugerencias] = useState<SugerenciaCapacidad[]>([]);
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [version, setVersion] = useState(0);
  const [filtroTipo, setFiltroTipo] = useState('');
  const [filtroEstado, setFiltroEstado] = useState('');
  const [filtroCapilla, setFiltroCapilla] = useState('');
  const [filtroLlenado, setFiltroLlenado] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [modal, setModal] = useState<{ libro: LibroSacramental | null } | null>(null);
  const [ajustando, setAjustando] = useState(false);
  const [avance, setAvance] = useState<number | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  useEffect(() => {
    institucionService.getBiblioteca()
      .then(setLibros)
      .catch((err) => { setLibros((l) => l ?? []); triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LOS LIBROS'), 3000); });
  }, [version, triggerAlert]);
  // Recorre todas las partidas: se pide una vez y cada libro sale de la lista al guardarlo. Si falla, la biblioteca funciona igual
  useEffect(() => {
    if (esGobierno) institucionService.getSugerenciasCapacidad().then(setSugerencias).catch(() => setSugerencias([]));
  }, [esGobierno]);
  useEffect(() => { institucionService.getCapillas().then((c) => setCapillas(c.filter((x) => x.estado === 'ACTIVA'))).catch(() => setCapillas([])); }, []);

  const recargar = () => setVersion((v) => v + 1);
  const quitarSugerencias = (ids: (string | undefined)[]) => setSugerencias((ss) => ss.filter((s) => !ids.includes(s.id)));

  const guardar = async (l: Partial<LibroSacramental>) => {
    setGuardando(true);
    setError('');
    try {
      await institucionService.guardarLibro(l);
      triggerAlert(l.id ? 'editado' : 'creado', l.id ? 'LIBRO ACTUALIZADO' : 'LIBRO REGISTRADO');
      setModal(null);
      quitarSugerencias([l.id]);
      recargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR EL LIBRO'));
    } finally {
      setGuardando(false);
    }
  };

  // Uno por uno: cada cambio queda en la auditoría con su libro
  const ajustar = async (elegidas: SugerenciaCapacidad[]) => {
    setError('');
    let hechos = 0;
    try {
      for (const s of elegidas) {
        setAvance(hechos + 1);
        await institucionService.guardarLibro(s);
        hechos += 1;
      }
      triggerAlert('editado', hechos === 1 ? 'CAPACIDAD ACTUALIZADA' : `CAPACIDAD ACTUALIZADA EN ${hechos} LIBROS`);
      setAjustando(false);
    } catch (err) {
      const motivo = mensajeErrorApi(err, 'NO SE PUDO GUARDAR LA CAPACIDAD');
      setError(`Se ajustaron ${hechos} de ${elegidas.length}. ${motivo}`);
      if (!ajustando) triggerAlert('error', motivo, 3000);
    } finally {
      setAvance(null);
      quitarSugerencias(elegidas.slice(0, hechos).map((s) => s.id));
      recargar();
    }
  };

  const q = searchTerm.trim();
  const visibles = (libros ?? []).filter((l) =>
    (!q || l.numero_libro.toUpperCase().includes(q))
    && (!filtroCapilla || l.capilla === filtroCapilla)
    && (!filtroTipo || l.tipo_sacramento === filtroTipo)
    && (!filtroEstado || l.estado === filtroEstado)
    && (!filtroLlenado || estaCompleto(l) === (filtroLlenado === 'COMPLETO')))
    .sort((a, b) => a.numero_libro.localeCompare(b.numero_libro, 'es', { numeric: true }));
  const porCapilla = [...new Set(visibles.map((l) => l.capilla))].map((id) => visibles.filter((l) => l.capilla === id))
    .sort((a, b) => (a[0].capilla_nombre ?? '').localeCompare(b[0].capilla_nombre ?? '', 'es'));
  const propuestas = sugerencias.flatMap((sugerencia) => {
    const libro = libros?.find((l) => l.id === sugerencia.id);
    return libro ? [{ libro, sugerencia }] : [];
  }).sort((a, b) => (a.libro.capilla_nombre ?? '').localeCompare(b.libro.capilla_nombre ?? '', 'es')
    || a.libro.tipo_sacramento.localeCompare(b.libro.tipo_sacramento)
    || a.libro.numero_libro.localeCompare(b.libro.numero_libro, 'es', { numeric: true }));

  const biblioteca = (
    <div className="space-y-5">
      <SinCapillaAviso />
      <FeatureHeader
        title="Libros"
        description="El color de cada lomo sube hasta donde llega lo registrado. Toque un libro para ver las páginas donde faltan partidas."
        action={capillas.length ? <Button onClick={() => { setError(''); setModal({ libro: null }); }}><Plus className="w-4 h-4" /> Nuevo libro</Button> : undefined}
      />
      <FeatureSearchFilters
        searchTerm={searchTerm}
        onSearchTermChange={setSearchTerm}
        placeholder="BUSCAR POR NÚMERO DE LIBRO..."
        selectFilters={[
          { value: filtroCapilla, onChange: setFiltroCapilla, placeholder: 'Todas las capillas', options: capillas.map((c) => ({ label: nombrePropio(c.nombre), value: c.id })) },
          { value: filtroTipo, onChange: setFiltroTipo, placeholder: 'Todos los sacramentos', options: TIPOS },
          { value: filtroLlenado, onChange: setFiltroLlenado, placeholder: 'Completos e incompletos', options: LLENADO },
          { value: filtroEstado, onChange: setFiltroEstado, placeholder: 'Todos los estados', options: ESTADOS },
        ]}
      />
      <ul className="flex flex-wrap gap-x-5 gap-y-1 text-base text-texto dark:text-slate-100">
        {SACRAMENTOS.map((s) => <li key={s.clave} className="flex items-center gap-2"><span className={`w-3 h-4 rounded-sm ${s.fondo}`} />{s.plural}</li>)}
      </ul>
      {esGobierno && propuestas.length > 0 && (
        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <p className="text-base text-texto dark:text-slate-100 max-w-[75ch]">
            {contar(propuestas.length, 'libro')} {propuestas.length === 1 ? 'parece' : 'parecen'} tener otra cantidad de páginas o de partidas por página, y por eso se {propuestas.length === 1 ? 've' : 'ven'} más {propuestas.length === 1 ? 'vacío' : 'vacíos'} de lo que {propuestas.length === 1 ? 'está' : 'están'}.
          </p>
          <Button variant="secondary" className="shrink-0" onClick={() => { setError(''); setAjustando(true); }}>Revisar y ajustar</Button>
        </div>
      )}
      {libros === null ? <Cargando texto="Cargando los libros…" /> : porCapilla.length === 0 ? (
        <p className="py-12 text-center text-base text-gris dark:text-slate-400">
          {libros.length ? 'Ningún libro coincide con los filtros.' : 'Todavía no hay libros en sus capillas.'}
        </p>
      ) : porCapilla.map((suyos) => (
        <section key={suyos[0].capilla} className="p-4 sm:p-5 rounded-xl bg-white dark:bg-slate-900 space-y-6">
          <h2 className="font-titulo text-2xl font-extrabold text-texto dark:text-slate-100">{nombrePropio(suyos[0].capilla_nombre)}</h2>
          {SACRAMENTOS.map((s) => {
            const delTipo = suyos.filter((l) => l.tipo_sacramento === s.clave);
            return delTipo.length > 0 && <Estante key={s.clave} titulo={s.plural} libros={delTipo} onAbrir={(l) => { setParams({ libro: l.id }); window.scrollTo(0, 0); }} />;
          })}
        </section>
      ))}
    </div>
  );

  return (
    <>
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <Transicion clave={abierto}>
        {abierto ? (
          <LibroDetalle id={abierto} version={version} puedeEditar={esGobierno} sugerencia={sugerencias.find((s) => s.id === abierto)}
            onVolver={() => setParams({})} onEditar={(libro) => { setError(''); setModal({ libro }); }} onAjustar={(s) => ajustar([s])} />
        ) : biblioteca}
      </Transicion>
      {modal && <LibroFormModal libro={modal.libro} capillas={capillas} guardando={guardando} error={error} onClose={() => setModal(null)} onSubmit={guardar} />}
      {ajustando && <AjustarCapacidadModal propuestas={propuestas} avance={avance} error={error} onClose={() => setAjustando(false)} onSubmit={ajustar} />}
    </>
  );
};

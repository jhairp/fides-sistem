import React, { useEffect, useState } from 'react';
import { BookOpen, Cake, Calendar, Eye, MapPin, Plus, Printer, User } from 'lucide-react';
import type { BautismoPayload, LibroSacramental, PartidaBautismo, Persona } from '../../domain/types';
import { bautismosService, mensajeErrorApi } from '../../services/bautismos';
import { partidasService, type NuevoLibro } from '../../services/partidas';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureTable, type TableColumn } from '../../components/common/FeatureTable';
import { SacramentoFiltros } from '../../components/common/SacramentoFiltros';
import { filtrosVacios, paramsDeFiltros, type FiltrosSacramento } from '../../domain/filtrosSacramento';
import { usePaginacionServidor } from '../../hooks/usePaginacionServidor';
import { EditButton, StatusToggleButton } from '../../components/common/TableButtons';
import { BautismoFormModal } from './BautismoFormModal';
import { AnularPartidaModal } from '../partidas/AnularPartidaModal';
import { NuevoLibroModal } from '../partidas/NuevoLibroModal';
import { VerActaModal } from './VerActaModal';
import { ImprimirCertificadoModal } from '../partidas/ImprimirCertificadoModal';
import { SinCapillaAviso } from '../../components/common/SinCapillaAviso';
import { btnIcono, fechaDMY, nombreDe } from '../partidas/utils';

// Solo ergonomía: el backend valida (CanManageSacramentosPermission)
const ROLES_ANULACION = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];

const ubicacion = (b: PartidaBautismo) => {
  const p = b.partida_detalle;
  return p ? `LIBRO ${p.libro_numero} / FOLIO ${p.numero_folio} / PARTIDA ${p.numero_partida}` : '—';
};

export const BautismosFeature: React.FC = () => {
  const { user } = useAuth();
  const puedeAnular = !!user && (user.is_superuser || ROLES_ANULACION.includes(user.role || ''));

  const [bautismos, setBautismos] = useState<PartidaBautismo[]>([]);
  const [libros, setLibros] = useState<LibroSacramental[]>([]);
  const [sacerdotes, setSacerdotes] = useState<Persona[]>([]);
  const [loading, setLoading] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [formAbierto, setFormAbierto] = useState(false);
  const [libroAbierto, setLibroAbierto] = useState(false);
  const [editando, setEditando] = useState<PartidaBautismo | null>(null);
  const [viendo, setViendo] = useState<PartidaBautismo | null>(null);
  const [imprimiendo, setImprimiendo] = useState<PartidaBautismo | null>(null);
  const [anulando, setAnulando] = useState<PartidaBautismo | null>(null);
  const [filtros, setFiltros] = useState<FiltrosSacramento>(filtrosVacios);
  const [recarga, setRecarga] = useState(0);
  const pag = usePaginacionServidor(20, () => setLoading(true));
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargarSacerdotes = () => partidasService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));

  useEffect(() => {
    partidasService.getLibros('BAUTISMO').then(setLibros).catch(() => setLibros([]));
    partidasService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));
  }, []);

  // Búsqueda en el backend (todas las partidas de su capilla), con espera breve al escribir
  // Página actual con los filtros aplicados; el indicador de carga lo enciende quien cambia página o filtros
  useEffect(() => {
    bautismosService
      .listarBautismos({ ...pag.params, ...paramsDeFiltros(filtros) })
      .then((r) => {
        setBautismos(r.results);
        pag.setTotalItems(r.count);
      })
      .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS PARTIDAS'), 3000))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filtros, recarga, pag.tabla.page, pag.tabla.pageSize, pag.ordenParam]);

  const recargar = () => {
    setLoading(true);
    setRecarga((n) => n + 1);
  };

  const buscar = (f: FiltrosSacramento) => {
    setLoading(true);
    setFiltros({ ...f });
    pag.irAPrimera();
  };

  const cerrarForm = () => {
    setFormAbierto(false);
    setEditando(null);
  };

  const guardar = async (datos: BautismoPayload) => {
    setGuardando(true);
    try {
      if (editando) {
        await bautismosService.updateBautismo(editando.partida, datos);
        triggerAlert('editado', 'PARTIDA DE BAUTISMO ACTUALIZADA');
      } else {
        await bautismosService.createBautismo(datos);
        triggerAlert('creado', 'PARTIDA DE BAUTISMO REGISTRADA');
      }
      cerrarForm();
      recargar();
      cargarSacerdotes(); // por si se registró un sacerdote nuevo
    } catch (err) {
      // El modal sigue abierto para no perder lo digitado
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL GUARDAR LA PARTIDA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const crearLibro = async (datos: NuevoLibro) => {
    setGuardando(true);
    try {
      const libro = await partidasService.createLibro('BAUTISMO', datos);
      setLibros((ls) => [...ls, libro]);
      setLibroAbierto(false);
      triggerAlert('creado', `LIBRO ${libro.numero_libro} CREADO`);
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL CREAR EL LIBRO'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const imprimir = async (presbiteroId: string) => {
    if (!imprimiendo) return;
    setGuardando(true);
    try {
      await partidasService.abrirCertificado('bautismos', imprimiendo.partida, presbiteroId);
      setImprimiendo(null);
    } catch {
      triggerAlert('error', 'NO SE PUDO GENERAR EL CERTIFICADO', 3500);
    } finally {
      setGuardando(false);
    }
  };

  const anular = async (motivo: string) => {
    if (!anulando) return;
    setGuardando(true);
    try {
      const anulada = anulando.partida_detalle?.estado_partida === 'ANULADA';
      await partidasService[anulada ? 'reactivar' : 'anular']('bautismos', anulando.partida, motivo);
      triggerAlert(anulada ? 'activo' : 'eliminado', anulada ? 'PARTIDA DE BAUTISMO REACTIVADA' : 'PARTIDA DE BAUTISMO ANULADA (BAJA LÓGICA)');
      setAnulando(null);
      recargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL CAMBIAR EL ESTADO DE LA PARTIDA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const columns: TableColumn<PartidaBautismo>[] = [
    {
      header: 'Bautizado',
      sort: [{ key: 'titular' }],
      render: (b) => {
        const anulada = b.partida_detalle?.estado_partida === 'ANULADA';
        return (
          <div className="space-y-0.5">
            <p className="font-bold text-slate-900 dark:text-slate-100 uppercase text-xs flex items-center gap-1.5">
              <User className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400 flex-shrink-0" />
              <span className={anulada ? 'line-through text-slate-400' : ''}>{nombreDe(b.bautizado_detalle) || '—'}</span>
              {anulada && <span className="px-1.5 rounded bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300 text-[9px]">ANULADA</span>}
            </p>
            {b.bautizado_detalle?.ci && (
              <p className="text-[10px] font-semibold text-slate-400 uppercase pl-5">CI: {b.bautizado_detalle.ci}</p>
            )}
          </div>
        );
      },
    },
    {
      header: 'Fecha Nacimiento',
      sort: [{ key: 'fecha_nacimiento' }],
      render: (b) => (
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-800 dark:text-amber-300 font-mono">
          <Cake className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400 flex-shrink-0" />
          <span>{fechaDMY(b.bautizado_detalle?.fecha_nacimiento) || 'NO ESPECIFICADA'}</span>
        </span>
      ),
    },
    {
      header: 'Ubicación Canónica (Libro / Página / Partida)',
      sort: [{ key: 'libro', label: 'LIBRO' }, { key: 'folio', label: 'PÁGINA' }, { key: 'partida', label: 'PARTIDA' }],
      render: (b) => (
        <div className="space-y-1">
          <div className="inline-flex items-center gap-2 bg-slate-100 dark:bg-slate-800/80 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700/60 text-xs font-mono font-bold text-slate-800 dark:text-slate-200">
            <span className="text-blue-600 dark:text-blue-400">LIBRO {b.partida_detalle?.libro_numero}</span>
            <span className="text-slate-400 dark:text-slate-600">•</span>
            <span className="text-amber-600 dark:text-amber-400">FOLIO {b.partida_detalle?.numero_folio}</span>
            <span className="text-slate-400 dark:text-slate-600">•</span>
            <span className="text-emerald-600 dark:text-emerald-400">PARTIDA {b.partida_detalle?.numero_partida}</span>
          </div>
          <p className="text-[10px] font-semibold text-slate-500 dark:text-slate-400 uppercase flex items-center gap-1">
            <MapPin className="w-3 h-3 text-slate-400" />
            <span>{b.partida_detalle?.capilla_nombre}</span>
          </p>
        </div>
      ),
    },
    {
      header: 'Fecha Celebración',
      sort: [{ key: 'fecha' }],
      render: (b) => (
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-slate-200 font-mono">
          <Calendar className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
          <span>{fechaDMY(b.partida_detalle?.fecha_sacramento)}</span>
        </span>
      ),
    },
    {
      header: 'Sacerdote Celebrante',
      sort: [{ key: 'sacerdote' }],
      render: (b) => (
        <span className="text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase">
          {b.partida_detalle?.sacerdote_nombre || '—'}
        </span>
      ),
    },
    {
      header: 'Acciones',
      className: 'text-center',
      render: (b) => {
        const activa = b.partida_detalle?.estado_partida !== 'ANULADA';
        return (
          <div className="flex items-center justify-center gap-1.5">
            {activa && <EditButton title="Editar partida" onClick={() => { setEditando(b); setFormAbierto(true); }} />}
            <button onClick={() => setViendo(b)} className={btnIcono('bg-blue-600')} title="Ver acta">
              <Eye className="w-4 h-4" />
            </button>
            {activa && (
              <button onClick={() => setImprimiendo(b)} className={btnIcono('bg-emerald-600')} title="Imprimir certificado">
                <Printer className="w-4 h-4" />
              </button>
            )}
            {puedeAnular && (
              <StatusToggleButton isActive={activa} onToggle={() => setAnulando(b)} activeText="ACTIVA" inactiveText="ANULADA" />
            )}
          </div>
        );
      },
    },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <SinCapillaAviso />

      <FeatureHeader
        title="REGISTRO DE PARTIDAS DE BAUTISMO"
        description="Partidas de su capilla. Para consultar todas las capillas use Búsqueda de Sacramentos."
        icon={BookOpen}
        action={
          <button
            onClick={() => { setEditando(null); setFormAbierto(true); }}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs uppercase tracking-wider transition-all shadow-md shadow-blue-600/20 flex items-center justify-center gap-2 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>NUEVA PARTIDA DE BAUTISMO</span>
          </button>
        }
      />

      <SacramentoFiltros loading={loading} onBuscar={buscar} titularLabel="DATOS DEL BAUTIZADO:" />

      <FeatureTable
        title="Libro de Bautismos"
        columns={columns}
        data={bautismos}
        loading={loading}
        emptyMessage="No se encontraron partidas de bautismo en su capilla."
        serverPagination={pag.tabla}
      />

      {formAbierto && (
        <BautismoFormModal
          libros={libros}
          sacerdotes={sacerdotes}
          bautismo={editando}
          guardando={guardando}
          onClose={cerrarForm}
          onSubmit={guardar}
          onNuevoLibro={() => setLibroAbierto(true)}
        />
      )}
      {libroAbierto && <NuevoLibroModal titulo="NUEVO LIBRO DE BAUTISMOS" guardando={guardando} onClose={() => setLibroAbierto(false)} onSubmit={crearLibro} />}
      {viendo && <VerActaModal bautismo={viendo} onClose={() => setViendo(null)} />}
      {imprimiendo && (
        <ImprimirCertificadoModal
          descripcion={`${nombreDe(imprimiendo.bautizado_detalle)} · ${ubicacion(imprimiendo)}`}
          sacerdotes={sacerdotes}
          generando={guardando}
          onClose={() => setImprimiendo(null)}
          onConfirm={imprimir}
        />
      )}
      {anulando && (
        <AnularPartidaModal
          descripcion={`${nombreDe(anulando.bautizado_detalle)} · ${ubicacion(anulando)}`}
          reactivar={anulando.partida_detalle?.estado_partida === 'ANULADA'}
          guardando={guardando}
          onClose={() => setAnulando(null)}
          onConfirm={anular}
        />
      )}
    </div>
  );
};

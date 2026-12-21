import React, { useEffect, useState } from 'react';
import { Calendar, Eye, Heart, MapPin, Plus, Printer, User } from 'lucide-react';
import type { LibroSacramental, MatrimonioPayload, PartidaMatrimonio, Persona } from '../../domain/types';
import { matrimoniosService } from '../../services/matrimonios';
import { mensajeErrorApi } from '../../services/bautismos';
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
import { MatrimonioFormModal } from './MatrimonioFormModal';
import { AnularPartidaModal } from '../partidas/AnularPartidaModal';
import { NuevoLibroModal } from '../partidas/NuevoLibroModal';
import { ImprimirCertificadoModal } from '../partidas/ImprimirCertificadoModal';
import { ActaModal } from '../partidas/ActaModal';
import { SinCapillaAviso } from '../../components/common/SinCapillaAviso';
import { btnIcono, fechaDMY, nombreDe } from '../partidas/utils';

// Solo ergonomía: el backend valida (CanManageSacramentosPermission)
const ROLES_ANULACION = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];

const contrayentes = (m: PartidaMatrimonio) => `${nombreDe(m.novio_detalle)} Y ${nombreDe(m.novia_detalle)}`;
const ubicacion = (m: PartidaMatrimonio) => {
  const p = m.partida_detalle;
  return p ? `LIBRO ${p.libro_numero} / FOLIO ${p.numero_folio} / PARTIDA ${p.numero_partida}` : '—';
};

const filasActa = (m: PartidaMatrimonio): [string, string | undefined | null][] => {
  const p = m.partida_detalle;
  return [
    ['Capilla', p?.capilla_nombre],
    ['Libro / Folio / Partida', p ? `${p.libro_numero} / ${p.numero_folio} / ${p.numero_partida}` : ''],
    ['Estado', p?.estado_partida],
    ['Fecha del matrimonio', fechaDMY(p?.fecha_sacramento)],
    ['Novio', nombreDe(m.novio_detalle)],
    ['CI / Nacimiento novio', [m.novio_detalle?.ci, fechaDMY(m.novio_detalle?.fecha_nacimiento)].filter(Boolean).join(' / ')],
    ['Bautizado en la parroquia de', m.capilla_bautismo_novio_nombre],
    ['Padres del novio', [nombreDe(m.padre_novio_detalle), nombreDe(m.madre_novio_detalle)].filter(Boolean).join(' / ')],
    ['Novia', nombreDe(m.novia_detalle)],
    ['CI / Nacimiento novia', [m.novia_detalle?.ci, fechaDMY(m.novia_detalle?.fecha_nacimiento)].filter(Boolean).join(' / ')],
    ['Bautizada en la parroquia de', m.capilla_bautismo_novia_nombre],
    ['Padres de la novia', [nombreDe(m.padre_novia_detalle), nombreDe(m.madre_novia_detalle)].filter(Boolean).join(' / ')],
    ['Padrino', nombreDe(m.padrino_detalle)],
    ['Madrina', nombreDe(m.madrina_detalle)],
    ['Testigos', [nombreDe(m.testigo_1_detalle), nombreDe(m.testigo_2_detalle)].filter(Boolean).join(' / ')],
    ['Matrimonio civil (lugar / fecha)', [m.reg_civil_lugar, fechaDMY(m.reg_civil_fecha)].filter(Boolean).join(' / ')],
    ['Registro civil (oficialía / libro / partida)',
      [m.reg_civil_oficialia, m.reg_civil_libro, m.reg_civil_partida].filter(Boolean).join(' / ')],
    ['Sacerdote celebrante', p?.sacerdote_nombre],
    ['Sacerdote que certifica', p?.sacerdote_certificador_nombre],
    ['Notas marginales', p?.observaciones || 'NINGUNO.'],
    ['Nota interna', p?.nota_interna],
  ];
};

export const MatrimoniosFeature: React.FC = () => {
  const { user } = useAuth();
  const puedeAnular = !!user && (user.is_superuser || ROLES_ANULACION.includes(user.role || ''));

  const [matrimonios, setMatrimonios] = useState<PartidaMatrimonio[]>([]);
  const [libros, setLibros] = useState<LibroSacramental[]>([]);
  const [sacerdotes, setSacerdotes] = useState<Persona[]>([]);
  const [loading, setLoading] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [formAbierto, setFormAbierto] = useState(false);
  const [libroAbierto, setLibroAbierto] = useState(false);
  const [editando, setEditando] = useState<PartidaMatrimonio | null>(null);
  const [viendo, setViendo] = useState<PartidaMatrimonio | null>(null);
  const [imprimiendo, setImprimiendo] = useState<PartidaMatrimonio | null>(null);
  const [anulando, setAnulando] = useState<PartidaMatrimonio | null>(null);
  const [filtros, setFiltros] = useState<FiltrosSacramento>(filtrosVacios);
  const [recarga, setRecarga] = useState(0);
  const pag = usePaginacionServidor(20, () => setLoading(true));
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargarSacerdotes = () => partidasService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));

  useEffect(() => {
    partidasService.getLibros('MATRIMONIO').then(setLibros).catch(() => setLibros([]));
    partidasService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));
  }, []);

  // Página actual con los filtros aplicados; el indicador de carga lo enciende quien cambia página o filtros
  useEffect(() => {
    matrimoniosService
      .listarMatrimonios({ ...pag.params, ...paramsDeFiltros(filtros) })
      .then((r) => {
        setMatrimonios(r.results);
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

  const guardar = async (datos: MatrimonioPayload) => {
    setGuardando(true);
    try {
      if (editando) {
        await matrimoniosService.updateMatrimonio(editando.partida, datos);
        triggerAlert('editado', 'PARTIDA DE MATRIMONIO ACTUALIZADA');
      } else {
        await matrimoniosService.createMatrimonio(datos);
        triggerAlert('creado', 'PARTIDA DE MATRIMONIO REGISTRADA');
      }
      cerrarForm();
      recargar();
      cargarSacerdotes();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL GUARDAR LA PARTIDA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const crearLibro = async (datos: NuevoLibro) => {
    setGuardando(true);
    try {
      const libro = await partidasService.createLibro('MATRIMONIO', datos);
      setLibros((ls) => [...ls, libro]);
      setLibroAbierto(false);
      triggerAlert('creado', `LIBRO ${libro.numero_libro} CREADO`);
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL CREAR EL LIBRO'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const anular = async (motivo: string) => {
    if (!anulando) return;
    setGuardando(true);
    try {
      const anulada = anulando.partida_detalle?.estado_partida === 'ANULADA';
      await partidasService[anulada ? 'reactivar' : 'anular']('matrimonios', anulando.partida, motivo);
      triggerAlert(anulada ? 'activo' : 'eliminado', anulada ? 'PARTIDA DE MATRIMONIO REACTIVADA' : 'PARTIDA DE MATRIMONIO ANULADA (BAJA LÓGICA)');
      setAnulando(null);
      recargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL CAMBIAR EL ESTADO DE LA PARTIDA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const columns: TableColumn<PartidaMatrimonio>[] = [
    {
      header: 'Contrayentes',
      sort: [{ key: 'titular', label: 'NOVIO' }],
      render: (m) => {
        const anulada = m.partida_detalle?.estado_partida === 'ANULADA';
        return (
          <div className={`space-y-0.5 ${anulada ? 'line-through text-slate-400' : ''}`}>
            {[m.novio_detalle, m.novia_detalle].map((c, i) => (
              <p key={i} className="font-bold text-slate-900 dark:text-slate-100 uppercase text-xs flex items-center gap-1.5">
                <User className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400 flex-shrink-0" />
                <span>{nombreDe(c) || '—'}</span>
                {c?.ci && <span className="text-[10px] font-semibold text-slate-400">CI: {c.ci}</span>}
              </p>
            ))}
            {anulada && <span className="px-1.5 rounded bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300 text-[9px] font-bold">ANULADA</span>}
          </div>
        );
      },
    },
    {
      header: 'Ubicación Canónica (Libro / Página / Partida)',
      sort: [{ key: 'libro', label: 'LIBRO' }, { key: 'folio', label: 'PÁGINA' }, { key: 'partida', label: 'PARTIDA' }],
      render: (m) => (
        <div className="space-y-1">
          <div className="inline-flex items-center gap-2 bg-slate-100 dark:bg-slate-800/80 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700/60 text-xs font-mono font-bold text-slate-800 dark:text-slate-200">
            <span className="text-blue-600 dark:text-blue-400">LIBRO {m.partida_detalle?.libro_numero}</span>
            <span className="text-slate-400 dark:text-slate-600">•</span>
            <span className="text-amber-600 dark:text-amber-400">FOLIO {m.partida_detalle?.numero_folio}</span>
            <span className="text-slate-400 dark:text-slate-600">•</span>
            <span className="text-emerald-600 dark:text-emerald-400">PARTIDA {m.partida_detalle?.numero_partida}</span>
          </div>
          <p className="text-[10px] font-semibold text-slate-500 dark:text-slate-400 uppercase flex items-center gap-1">
            <MapPin className="w-3 h-3 text-slate-400" />
            <span>{m.partida_detalle?.capilla_nombre}</span>
          </p>
        </div>
      ),
    },
    {
      header: 'Fecha Celebración',
      sort: [{ key: 'fecha' }],
      render: (m) => (
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-slate-200 font-mono">
          <Calendar className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
          <span>{fechaDMY(m.partida_detalle?.fecha_sacramento)}</span>
        </span>
      ),
    },
    {
      header: 'Sacerdote Celebrante',
      sort: [{ key: 'sacerdote' }],
      render: (m) => (
        <span className="text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase">
          {m.partida_detalle?.sacerdote_nombre || '—'}
        </span>
      ),
    },
    {
      header: 'Acciones',
      className: 'text-center',
      render: (m) => {
        const activa = m.partida_detalle?.estado_partida !== 'ANULADA';
        return (
          <div className="flex items-center justify-center gap-1.5">
            {activa && <EditButton title="Editar partida" onClick={() => { setEditando(m); setFormAbierto(true); }} />}
            <button onClick={() => setViendo(m)} className={btnIcono('bg-blue-600')} title="Ver acta">
              <Eye className="w-4 h-4" />
            </button>
            {activa && (
              <button onClick={() => setImprimiendo(m)} className={btnIcono('bg-emerald-600')} title="Imprimir certificado">
                <Printer className="w-4 h-4" />
              </button>
            )}
            {puedeAnular && (
              <StatusToggleButton isActive={activa} onToggle={() => setAnulando(m)} activeText="ACTIVA" inactiveText="ANULADA" />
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
        title="REGISTRO DE PARTIDAS DE MATRIMONIO"
        description="Partidas de su capilla. Para consultar todas las capillas use Búsqueda de Sacramentos."
        icon={Heart}
        action={
          <button
            onClick={() => { setEditando(null); setFormAbierto(true); }}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs uppercase tracking-wider transition-all shadow-md shadow-blue-600/20 flex items-center justify-center gap-2 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>NUEVA PARTIDA DE MATRIMONIO</span>
          </button>
        }
      />

      <SacramentoFiltros loading={loading} onBuscar={buscar} titularLabel="DATOS DE LOS CONTRAYENTES (NOVIO O NOVIA):" mostrarPadres={false} />

      <FeatureTable
        title="Libro de Matrimonios"
        columns={columns}
        data={matrimonios}
        loading={loading}
        emptyMessage="No se encontraron partidas de matrimonio en su capilla."
        serverPagination={pag.tabla}
      />

      {formAbierto && (
        <MatrimonioFormModal
          libros={libros}
          sacerdotes={sacerdotes}
          matrimonio={editando}
          guardando={guardando}
          onClose={cerrarForm}
          onSubmit={guardar}
          onNuevoLibro={() => setLibroAbierto(true)}
        />
      )}
      {libroAbierto && (
        <NuevoLibroModal titulo="NUEVO LIBRO DE MATRIMONIOS" guardando={guardando} onClose={() => setLibroAbierto(false)} onSubmit={crearLibro} />
      )}
      {viendo && <ActaModal titulo="ACTA DE MATRIMONIO" filas={filasActa(viendo)} onClose={() => setViendo(null)} />}
      {imprimiendo && (
        <ImprimirCertificadoModal
          ruta="matrimonios"
          partidaId={imprimiendo.partida}
          descripcion={`${contrayentes(imprimiendo)} · ${ubicacion(imprimiendo)}`}
          onClose={() => setImprimiendo(null)}
          onImpreso={(n) => triggerAlert('creado', `IMPRESIÓN REGISTRADA (PAPEL Nº ${n})`)}
        />
      )}
      {anulando && (
        <AnularPartidaModal
          descripcion={`${contrayentes(anulando)} · ${ubicacion(anulando)}`}
          reactivar={anulando.partida_detalle?.estado_partida === 'ANULADA'}
          guardando={guardando}
          onClose={() => setAnulando(null)}
          onConfirm={anular}
        />
      )}
    </div>
  );
};

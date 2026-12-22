import React, { useEffect, useState } from 'react';
import { BookHeart, Eye, Plus, Printer } from 'lucide-react';
import type { LibroSacramental, PartidaSimple, PartidaSimplePayload, Persona, TipoSacramentoSimple } from '../../domain/types';
import { CONFIG_SIMPLE, sacramentosSimplesService } from '../../services/sacramentosSimples';
import { mensajeErrorApi } from '../../services/bautismos';
import { partidasService, type NuevoLibro } from '../../services/partidas';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { nombrePropio, oracion } from '../../utils/texto';
import { Signatura } from '../../components/common/Signatura';
import { FeatureTable, type TableColumn } from '../../components/common/FeatureTable';
import { SacramentoFiltros } from '../../components/common/SacramentoFiltros';
import { filtrosVacios, paramsDeFiltros, type FiltrosSacramento } from '../../domain/filtrosSacramento';
import { usePaginacionServidor } from '../../hooks/usePaginacionServidor';
import { EditButton, StatusToggleButton } from '../../components/common/TableButtons';
import { AnularPartidaModal } from '../partidas/AnularPartidaModal';
import { NuevoLibroModal } from '../partidas/NuevoLibroModal';
import { ImprimirCertificadoModal } from '../partidas/ImprimirCertificadoModal';
import { ActaModal, type FilaActa } from '../partidas/ActaModal';
import { SinCapillaAviso } from '../../components/common/SinCapillaAviso';
import { btnIcono, fechaDMY, nombreDe } from '../partidas/utils';
import { SacramentoSimpleFormModal } from './SacramentoSimpleFormModal';
import { TEXTOS_SIMPLE } from './textos';

// Solo ergonomía: el backend valida (CanManageSacramentosPermission)
const ROLES_ANULACION = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];

const ubicacion = (x: PartidaSimple) => {
  const p = x.partida_detalle;
  return p ? `LIBRO ${p.libro_numero} / FOLIO ${p.numero_folio} / PARTIDA ${p.numero_partida}` : '—';
};

/** Pantalla de partidas de primera comunión o confirmación (misma estructura que bautismos). */
export const SacramentoSimpleFeature: React.FC<{ tipo: TipoSacramentoSimple }> = ({ tipo }) => {
  const textos = TEXTOS_SIMPLE[tipo];
  const { ruta, titular: campoTitular } = CONFIG_SIMPLE[tipo];
  const titularDe = (x: PartidaSimple): Persona | undefined => x[`${campoTitular}_detalle`];

  const { user } = useAuth();
  const puedeAnular = !!user && (user.is_superuser || ROLES_ANULACION.includes(user.role || ''));

  const [partidas, setPartidas] = useState<PartidaSimple[]>([]);
  const [libros, setLibros] = useState<LibroSacramental[]>([]);
  const [sacerdotes, setSacerdotes] = useState<Persona[]>([]);
  const [loading, setLoading] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [formAbierto, setFormAbierto] = useState(false);
  const [libroAbierto, setLibroAbierto] = useState(false);
  const [editando, setEditando] = useState<PartidaSimple | null>(null);
  const [viendo, setViendo] = useState<PartidaSimple | null>(null);
  const [imprimiendo, setImprimiendo] = useState<PartidaSimple | null>(null);
  const [anulando, setAnulando] = useState<PartidaSimple | null>(null);
  const [filtros, setFiltros] = useState<FiltrosSacramento>(filtrosVacios);
  const [recarga, setRecarga] = useState(0);
  const pag = usePaginacionServidor(20, () => setLoading(true));
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargarSacerdotes = () => partidasService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));

  useEffect(() => {
    partidasService.getLibros(tipo).then(setLibros).catch(() => setLibros([]));
    partidasService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));
  }, [tipo]);

  useEffect(() => {
    sacramentosSimplesService
      .listar(tipo, { ...pag.params, ...paramsDeFiltros(filtros) })
      .then((r) => {
        setPartidas(r.results);
        pag.setTotalItems(r.count);
      })
      .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS PARTIDAS'), 3000))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tipo, filtros, recarga, pag.tabla.page, pag.tabla.pageSize, pag.ordenParam]);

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

  const guardar = async (datos: PartidaSimplePayload) => {
    setGuardando(true);
    try {
      if (editando) {
        await sacramentosSimplesService.actualizar(tipo, editando.partida, datos);
        triggerAlert('editado', `PARTIDA DE ${textos.nombre} ACTUALIZADA`);
      } else {
        await sacramentosSimplesService.crear(tipo, datos);
        triggerAlert('creado', `PARTIDA DE ${textos.nombre} REGISTRADA`);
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
      const libro = await partidasService.createLibro(tipo, datos);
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
      await partidasService[anulada ? 'reactivar' : 'anular'](ruta, anulando.partida, motivo);
      triggerAlert(anulada ? 'activo' : 'eliminado', anulada ? 'PARTIDA REACTIVADA' : 'PARTIDA ANULADA (BAJA LÓGICA)');
      setAnulando(null);
      recargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL CAMBIAR EL ESTADO DE LA PARTIDA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const filasActa = (x: PartidaSimple): FilaActa[] => {
    const p = x.partida_detalle;
    const t = titularDe(x);
    return [
      ['Capilla', p?.capilla_nombre],
      ['Libro / Folio / Partida', p ? `${p.libro_numero} / ${p.numero_folio} / ${p.numero_partida}` : ''],
      ['Estado', p?.estado_partida],
      [textos.columna, nombreDe(t)],
      ['CI / Sexo', [t?.ci, t?.sexo].filter(Boolean).join(' / ')],
      [`Fecha de ${textos.nombre.toLowerCase()}`, fechaDMY(p?.fecha_sacramento)],
      ['Fecha / lugar de nacimiento', [fechaDMY(t?.fecha_nacimiento), t?.lugar_nacimiento].filter(Boolean).join(' / ')],
      ['Bautizado en la parroquia de', x.capilla_bautismo_nombre],
      ['Padre', nombreDe(x.padre_detalle)],
      ['Madre', nombreDe(x.madre_detalle)],
      ['Padrino', nombreDe(x.padrino_detalle)],
      ['Madrina', nombreDe(x.madrina_detalle)],
      ['Sacerdote celebrante', p?.sacerdote_nombre],
      ['Sacerdote que certifica', p?.sacerdote_certificador_nombre],
      ['Notas marginales', p?.observaciones || 'NINGUNA'],
      ['Nota interna', p?.nota_interna],
    ];
  };

  const columns: TableColumn<PartidaSimple>[] = [
    {
      header: textos.columna,
      sort: [{ key: 'titular' }],
      render: (x) => {
        const anulada = x.partida_detalle?.estado_partida === 'ANULADA';
        const t = titularDe(x);
        return (
          <div className="space-y-0.5">
            <p className="font-titulo font-bold text-lg leading-tight flex flex-wrap items-baseline gap-x-2 min-w-44">
              <span className={anulada ? 'line-through text-slate-400' : ''}>{nombrePropio(nombreDe(t)) || '—'}</span>
              {anulada && <span className="px-1.5 rounded bg-anulada-suave text-anulada dark:bg-rose-950 dark:text-rose-300 font-sans text-sm font-semibold">Anulada</span>}
            </p>
            {t?.ci && <p className="font-sans text-sm text-gris dark:text-slate-400">CI: {t.ci}</p>}
          </div>
        );
      },
    },
    {
      header: 'Nacimiento',
      sort: [{ key: 'fecha_nacimiento' }],
      render: (x) => (
        <span className="whitespace-nowrap tabular-nums">
          <span>{fechaDMY(titularDe(x)?.fecha_nacimiento) || 'Sin registrar'}</span>
        </span>
      ),
    },
    {
      header: 'Lugar en el libro',
      sort: [{ key: 'libro', label: 'LIBRO' }, { key: 'folio', label: 'FOLIO' }, { key: 'partida', label: 'PARTIDA' }],
      render: (x) => (
        <div className="space-y-1">
          <Signatura libro={x.partida_detalle?.libro_numero} folio={x.partida_detalle?.numero_folio} partida={x.partida_detalle?.numero_partida} />
          <p className="text-sm text-gris dark:text-slate-400">
            <span>{nombrePropio(x.partida_detalle?.capilla_nombre)}</span>
          </p>
        </div>
      ),
    },
    {
      header: 'Celebración',
      sort: [{ key: 'fecha' }],
      render: (x) => (
        <span className="whitespace-nowrap tabular-nums">
          <span>{fechaDMY(x.partida_detalle?.fecha_sacramento)}</span>
        </span>
      ),
    },
    {
      header: 'Celebrante',
      sort: [{ key: 'sacerdote' }],
      render: (x) => (
        <span>{nombrePropio(x.partida_detalle?.sacerdote_nombre) || '—'}</span>
      ),
    },
    {
      header: 'Acciones',
      className: 'text-center',
      render: (x) => {
        const activa = x.partida_detalle?.estado_partida !== 'ANULADA';
        return (
          <div className="flex items-center justify-center gap-1.5">
            {activa && <EditButton title="Editar partida" onClick={() => { setEditando(x); setFormAbierto(true); }} />}
            <button onClick={() => setViendo(x)} className={btnIcono} title="Ver acta">
              <Eye className="w-4 h-4" />
            </button>
            {activa && (
              <button onClick={() => setImprimiendo(x)} className={btnIcono} title="Imprimir certificado">
                <Printer className="w-4 h-4" />
              </button>
            )}
            {puedeAnular && (
              <StatusToggleButton isActive={activa} onToggle={() => setAnulando(x)} activeText="ACTIVA" inactiveText="ANULADA" />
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
        title={textos.titulo}
        description="Partidas de su capilla. Para consultar todas las capillas use Buscar partidas."
        icon={BookHeart}
        action={
          <button
            onClick={() => { setEditando(null); setFormAbierto(true); }}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte text-white font-semibold text-sm flex items-center justify-center gap-2 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>{textos.nuevo}</span>
          </button>
        }
      />

      <SacramentoFiltros loading={loading} onBuscar={buscar} titularLabel={`DATOS DEL ${textos.titular}:`} />

      <FeatureTable
        title={oracion(textos.libro)}
        columns={columns}
        data={partidas}
        loading={loading}
        emptyMessage={`No se encontraron partidas de ${textos.nombre.toLowerCase()} en su capilla.`}
        serverPagination={pag.tabla}
      />

      {formAbierto && (
        <SacramentoSimpleFormModal
          key={editando?.partida || 'nueva'}
          textos={textos}
          libros={libros}
          sacerdotes={sacerdotes}
          partida={editando}
          titular={editando ? titularDe(editando) : null}
          guardando={guardando}
          onClose={cerrarForm}
          onSubmit={guardar}
          onNuevoLibro={() => setLibroAbierto(true)}
        />
      )}
      {libroAbierto && <NuevoLibroModal titulo={`NUEVO ${textos.libro}`} guardando={guardando} onClose={() => setLibroAbierto(false)} onSubmit={crearLibro} />}
      {viendo && <ActaModal titulo={`ACTA DE ${textos.nombre}`} filas={filasActa(viendo)} onClose={() => setViendo(null)} />}
      {imprimiendo && (
        <ImprimirCertificadoModal
          ruta={ruta}
          partidaId={imprimiendo.partida}
          descripcion={`${nombreDe(titularDe(imprimiendo))} · ${ubicacion(imprimiendo)}`}
          onClose={() => setImprimiendo(null)}
          onImpreso={(n) => triggerAlert('creado', `IMPRESIÓN REGISTRADA (PAPEL Nº ${n})`)}
        />
      )}
      {anulando && (
        <AnularPartidaModal
          descripcion={`${nombreDe(titularDe(anulando))} · ${ubicacion(anulando)}`}
          reactivar={anulando.partida_detalle?.estado_partida === 'ANULADA'}
          guardando={guardando}
          onClose={() => setAnulando(null)}
          onConfirm={anular}
        />
      )}
    </div>
  );
};

export const ComunionesFeature: React.FC = () => <SacramentoSimpleFeature key="COMUNION" tipo="COMUNION" />;
export const ConfirmacionesFeature: React.FC = () => <SacramentoSimpleFeature key="CONFIRMACION" tipo="CONFIRMACION" />;

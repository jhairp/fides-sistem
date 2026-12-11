import React, { useCallback, useEffect, useState } from 'react';
import { BookOpen, Cake, Calendar, Eye, MapPin, Plus, Printer, User } from 'lucide-react';
import type { BautismoPayload, LibroSacramental, PartidaBautismo, Persona } from '../../domain/types';
import { bautismosService, mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureTable, type TableColumn } from '../../components/common/FeatureTable';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { EditButton } from '../../components/common/TableButtons';
import { BautismoFormModal } from './BautismoFormModal';
import { AnularBautismoModal } from './AnularBautismoModal';
import { NuevoLibroModal } from './NuevoLibroModal';
import { VerActaModal } from './VerActaModal';
import { ImprimirCertificadoModal } from './ImprimirCertificadoModal';
import { fechaDMY, nombreDe } from './utils';

// Solo ergonomía: el backend valida (CanManageSacramentosPermission)
const ROLES_ANULACION = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];

const ubicacion = (b: PartidaBautismo) => {
  const p = b.partida_detalle;
  return p ? `LIBRO ${p.libro_numero} / FOLIO ${p.numero_folio} / PARTIDA ${p.numero_partida}` : '—';
};

const btnAccion =
  'inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-blue-50 dark:bg-slate-800 hover:bg-blue-600 hover:text-white text-blue-700 dark:text-blue-300 text-[10px] font-bold uppercase transition-all shadow-sm cursor-pointer border border-blue-200 dark:border-slate-700';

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
  const [searchTerm, setSearchTerm] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  // El indicador de carga lo enciende quien recarga (evita setState síncrono dentro del efecto)
  const cargar = useCallback(
    (q?: string) =>
      bautismosService
        .getBautismos(q)
        .then(setBautismos)
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS PARTIDAS'), 3000))
        .finally(() => setLoading(false)),
    [triggerAlert]
  );
  const cargarSacerdotes = () => bautismosService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));

  useEffect(() => {
    bautismosService.getLibrosBautismo().then(setLibros).catch(() => setLibros([]));
    bautismosService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));
  }, []);

  // Búsqueda en el backend (todas las partidas de su capilla), con espera breve al escribir
  useEffect(() => {
    const t = setTimeout(() => cargar(searchTerm.trim()), 350);
    return () => clearTimeout(t);
  }, [searchTerm, cargar]);

  const recargar = () => {
    setLoading(true);
    cargar(searchTerm.trim());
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

  const crearLibro = async (datos: { capilla: string; numero_libro: string; fecha_apertura: string }) => {
    setGuardando(true);
    try {
      const libro = await bautismosService.createLibro(datos);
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
      await bautismosService.abrirCertificado(imprimiendo.partida, presbiteroId);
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
      await bautismosService.anularBautismo(anulando.partida, motivo);
      triggerAlert('eliminado', 'PARTIDA DE BAUTISMO ANULADA (BAJA LÓGICA)');
      setAnulando(null);
      recargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL ANULAR LA PARTIDA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const columns: TableColumn<PartidaBautismo>[] = [
    {
      header: 'Bautizado',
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
      render: (b) => (
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-800 dark:text-amber-300 font-mono">
          <Cake className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400 flex-shrink-0" />
          <span>{fechaDMY(b.bautizado_detalle?.fecha_nacimiento) || 'NO ESPECIFICADA'}</span>
        </span>
      ),
    },
    {
      header: 'Ubicación Canónica (Libro / Página / Partida)',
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
      render: (b) => (
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-slate-200 font-mono">
          <Calendar className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
          <span>{fechaDMY(b.partida_detalle?.fecha_sacramento)}</span>
        </span>
      ),
    },
    {
      header: 'Sacerdote Celebrante',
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
            <button onClick={() => setViendo(b)} className={btnAccion} title="Ver acta">
              <Eye className="w-3.5 h-3.5" /> <span>VER ACTA</span>
            </button>
            {activa && (
              <button onClick={() => setImprimiendo(b)} className={btnAccion} title="Imprimir certificado">
                <Printer className="w-3.5 h-3.5" /> <span>CERTIFICADO</span>
              </button>
            )}
            {activa && puedeAnular && (
              <button
                onClick={() => setAnulando(b)}
                className="px-2.5 py-1.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 hover:bg-rose-600 hover:text-white text-rose-700 dark:text-rose-300 text-[10px] font-bold uppercase transition-all cursor-pointer"
                title="Anular partida (baja lógica)"
              >
                ANULAR
              </button>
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

      <FeatureSearchFilters searchTerm={searchTerm} onSearchTermChange={setSearchTerm} placeholder="BUSCAR POR NOMBRE, CI O PADRES..." />

      <FeatureTable
        title="Libro de Bautismos"
        columns={columns}
        data={bautismos}
        loading={loading}
        emptyMessage="No se encontraron partidas de bautismo en su capilla."
        defaultPageSize={20}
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
      {libroAbierto && <NuevoLibroModal guardando={guardando} onClose={() => setLibroAbierto(false)} onSubmit={crearLibro} />}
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
        <AnularBautismoModal
          descripcion={`${nombreDe(anulando.bautizado_detalle)} · ${ubicacion(anulando)}`}
          guardando={guardando}
          onClose={() => setAnulando(null)}
          onConfirm={anular}
        />
      )}
    </div>
  );
};

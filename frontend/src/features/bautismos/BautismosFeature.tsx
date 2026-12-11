import React, { useCallback, useEffect, useState } from 'react';
import { BookOpen, Plus } from 'lucide-react';
import type { BautismoPayload, LibroSacramental, PartidaBautismo } from '../../domain/types';
import { bautismosService, mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureTable } from '../../components/common/FeatureTable';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { EditButton } from '../../components/common/TableButtons';
import { BautismoFormModal } from './BautismoFormModal';
import { AnularBautismoModal } from './AnularBautismoModal';

// Solo ergonomía: el backend valida (CanManageSacramentosPermission)
const ROLES_ANULACION = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];

const nombreBautizado = (b: PartidaBautismo) => {
  const p = b.bautizado_detalle;
  return p ? `${p.nombres} ${p.apellido_paterno} ${p.apellido_materno || ''}`.trim() : '—';
};

const ubicacion = (b: PartidaBautismo) => {
  const p = b.partida_detalle;
  return p ? `L. ${p.libro_numero} / F. ${p.numero_folio} / P. ${p.numero_partida}` : '—';
};

export const BautismosFeature: React.FC = () => {
  const { user } = useAuth();
  const puedeAnular = !!user && (user.is_superuser || ROLES_ANULACION.includes(user.role || ''));

  const [bautismos, setBautismos] = useState<PartidaBautismo[]>([]);
  const [libros, setLibros] = useState<LibroSacramental[]>([]);
  const [loading, setLoading] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [formAbierto, setFormAbierto] = useState(false);
  const [editando, setEditando] = useState<PartidaBautismo | null>(null);
  const [anulando, setAnulando] = useState<PartidaBautismo | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  // El indicador de carga lo enciende quien recarga (evita setState síncrono dentro del efecto)
  const cargar = useCallback(
    () =>
      bautismosService
        .getBautismos()
        .then(setBautismos)
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS PARTIDAS'), 3000))
        .finally(() => setLoading(false)),
    [triggerAlert]
  );

  useEffect(() => {
    cargar();
    bautismosService.getLibrosBautismo().then(setLibros).catch(() => setLibros([]));
  }, [cargar]);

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
      setLoading(true);
      cargar();
    } catch (err) {
      // El modal sigue abierto para no perder lo digitado
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL GUARDAR LA PARTIDA'), 3500);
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
      setLoading(true);
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL ANULAR LA PARTIDA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const columns = [
    {
      header: 'Bautizado',
      render: (b: PartidaBautismo) => (
        <div className="flex items-center gap-2 font-bold">
          <div className="w-6 h-6 rounded-lg bg-blue-100 dark:bg-blue-950 text-blue-600 dark:text-blue-400 flex items-center justify-center">
            <BookOpen className="w-3.5 h-3.5" />
          </div>
          <span>{nombreBautizado(b)}</span>
        </div>
      ),
    },
    { header: 'Libro / Folio / Partida', render: (b: PartidaBautismo) => <span>{ubicacion(b)}</span> },
    { header: 'Fecha', render: (b: PartidaBautismo) => <span>{b.partida_detalle?.fecha_sacramento || '—'}</span> },
    {
      header: 'Padres',
      render: (b: PartidaBautismo) => <span>{b.padre_nombre || '—'} / {b.madre_nombre || '—'}</span>,
    },
    {
      header: 'Estado Partida',
      render: (b: PartidaBautismo) => {
        const anulada = b.partida_detalle?.estado_partida === 'ANULADA';
        return (
          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${anulada
            ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
            : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'}`}>
            {b.partida_detalle?.estado_partida || '—'}
          </span>
        );
      },
    },
    {
      header: 'Acciones',
      className: 'text-right',
      render: (b: PartidaBautismo) =>
        b.partida_detalle?.estado_partida === 'ANULADA' ? null : (
          <div className="flex justify-end gap-2">
            <EditButton title="Editar partida" onClick={() => { setEditando(b); setFormAbierto(true); }} />
            {puedeAnular && (
              <button
                onClick={() => setAnulando(b)}
                className="px-2.5 py-1 rounded-lg bg-rose-50 dark:bg-rose-950/40 hover:bg-rose-600 hover:text-white text-rose-700 dark:text-rose-300 text-[10px] font-bold uppercase transition-all cursor-pointer"
                title="Anular partida (baja lógica)"
              >
                ANULAR
              </button>
            )}
          </div>
        ),
    },
  ];

  const term = searchTerm.toLowerCase();
  const filtrados = bautismos.filter((b) =>
    `${nombreBautizado(b)} ${b.padre_nombre || ''} ${b.madre_nombre || ''}`.toLowerCase().includes(term)
  );

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="REGISTRO DE PARTIDAS DE BAUTISMO"
        description="Últimas partidas de su jurisdicción. Para el archivo histórico completo use Búsqueda de Sacramentos."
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

      <FeatureSearchFilters searchTerm={searchTerm} onSearchTermChange={setSearchTerm} placeholder="BUSCAR POR NOMBRE O PADRES..." />

      <FeatureTable
        title="Libro de Bautismos"
        columns={columns}
        data={filtrados}
        loading={loading}
        emptyMessage="No se encontraron partidas de bautismo en su jurisdicción."
        defaultPageSize={20}
      />

      {formAbierto && (
        <BautismoFormModal libros={libros} bautismo={editando} guardando={guardando} onClose={cerrarForm} onSubmit={guardar} />
      )}

      {anulando && (
        <AnularBautismoModal
          descripcion={`${nombreBautizado(anulando)} · ${ubicacion(anulando)}`}
          guardando={guardando}
          onClose={() => setAnulando(null)}
          onConfirm={anular}
        />
      )}
    </div>
  );
};

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Plus, Tags } from 'lucide-react';
import type { Capilla, TipoEvento } from '../../domain/types';
import { tiposEventoService } from '../../services/eventos';
import { institucionService } from '../../services/institucion';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { FeatureTable } from '../../components/common/FeatureTable';
import type { TableColumn } from '../../components/common/FeatureTable';
import { EditButton, StatusToggleButton } from '../../components/common/TableButtons';
import { CATEGORIAS_TIPO, bs, estiloTipo } from '../eventos/calendario';
import { TipoEventoFormModal } from './modals/TipoEventoFormModal';
import { OfertasCapillaPanel } from './components/OfertasCapillaPanel';
import { Transicion } from '../../components/common/Transicion';

type Pestana = 'catalogo' | 'capillas';

/** Catálogo de tipos de evento y precios por capilla. Solo SUPERADMIN/ADMINISTRADOR (el backend lo exige). */
export const TiposEventoFeature: React.FC = () => {
  const [pestana, setPestana] = useState<Pestana>('catalogo');
  const [tipos, setTipos] = useState<TipoEvento[]>([]);
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filtroEstado, setFiltroEstado] = useState('');
  const [filtroAlcance, setFiltroAlcance] = useState('');
  const [modal, setModal] = useState<{ tipo: TipoEvento | null } | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargar = useCallback(
    () => tiposEventoService.listar()
      .then(setTipos)
      .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LOS TIPOS DE EVENTO'), 3000))
      .finally(() => setLoading(false)),
    [triggerAlert]);

  useEffect(() => { cargar(); }, [cargar]);
  useEffect(() => {
    institucionService.getCapillas()
      .then((c) => setCapillas(c.filter((x) => x.estado === 'ACTIVA').sort((a, b) => a.nombre.localeCompare(b.nombre))))
      .catch(() => setCapillas([]));
  }, []);

  const guardar = async (datos: Partial<TipoEvento>) => {
    setGuardando(true);
    setError('');
    try {
      await tiposEventoService.guardar(datos, modal?.tipo?.id);
      triggerAlert(modal?.tipo ? 'editado' : 'creado', modal?.tipo ? 'TIPO DE EVENTO ACTUALIZADO' : 'TIPO DE EVENTO REGISTRADO');
      setModal(null);
      cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR EL TIPO DE EVENTO'));
    } finally {
      setGuardando(false);
    }
  };

  const cambiarEstado = async (t: TipoEvento) => {
    try {
      await tiposEventoService.cambiarEstado(t);
      const activo = t.estado === 'INACTIVO';
      triggerAlert(activo ? 'activo' : 'inactivo', `TIPO ${activo ? 'ACTIVADO' : 'DADO DE BAJA'}`);
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CAMBIAR EL ESTADO'), 3500);
    }
  };

  const filtrados = useMemo(() => {
    const q = searchTerm.trim().toUpperCase();
    return tipos.filter((t) =>
      (!filtroEstado || t.estado === filtroEstado) &&
      (!filtroAlcance || String(t.es_comun) === filtroAlcance) &&
      (!q || [t.codigo, t.nombre].some((v) => v.toUpperCase().includes(q))));
  }, [tipos, searchTerm, filtroEstado, filtroAlcance]);

  const categoria = (c: string) => CATEGORIAS_TIPO.find((x) => x.value === c)?.label || c;
  const columns: TableColumn<TipoEvento>[] = [
    {
      header: 'TIPO',
      render: (t) => (
        <div>
          <span className={`inline-block px-2 py-0.5 rounded-md border text-[10px] font-black ${estiloTipo(t.codigo).chip}`}>{t.nombre}</span>
          <p className="text-[10px] text-slate-400 mt-0.5">{t.codigo}</p>
        </div>
      ),
    },
    { header: 'CATEGORÍA', render: (t) => categoria(t.categoria) },
    { header: 'ALCANCE', render: (t) => (t.es_comun ? 'COMÚN' : 'ESPECÍFICO') },
    { header: 'DURACIÓN', render: (t) => `${t.duracion_minutos} MIN` },
    { header: 'VARIAS INTENCIONES', render: (t) => (t.admite_varias_intenciones ? 'SÍ' : 'NO') },
    { header: 'PRECIO BASE', render: (t) => bs(t.precio_base) },
    {
      header: 'ACCIONES',
      className: 'text-center',
      render: (t) => (
        <div className="flex items-center justify-center gap-2">
          <StatusToggleButton isActive={t.estado === 'ACTIVO'} onToggle={() => cambiarEstado(t)} />
          <EditButton onClick={() => { setError(''); setModal({ tipo: t }); }} title="Editar tipo de evento" />
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="TIPOS DE EVENTO"
        description="Catálogo de misas y celebraciones, y el precio que cobra cada capilla."
        icon={Tags}
        action={pestana === 'catalogo' ? (
          <button onClick={() => { setError(''); setModal({ tipo: null }); }}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte text-white font-semibold text-sm flex items-center gap-2 cursor-pointer">
            <Plus className="w-4 h-4" /> Nuevo tipo
          </button>
        ) : undefined}
      />

      <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-0.5 w-fit">
        {([['catalogo', 'CATÁLOGO GENERAL'], ['capillas', 'PRECIOS POR CAPILLA']] as [Pestana, string][]).map(([p, label]) => (
          <button key={p} onClick={() => setPestana(p)}
            className={`px-3 py-1.5 rounded-lg text-[10px] font-black uppercase cursor-pointer transition-all ${pestana === p ? 'bg-white dark:bg-slate-900 text-blue-700 dark:text-blue-300 shadow' : 'text-slate-500'}`}>
            {label}
          </button>
        ))}
      </div>

      <Transicion clave={pestana} className="space-y-4">
      {pestana === 'catalogo' ? (
        <>
          <FeatureSearchFilters
            searchTerm={searchTerm}
            onSearchTermChange={setSearchTerm}
            placeholder="BUSCAR POR NOMBRE O CÓDIGO..."
            selectFilters={[
              {
                value: filtroAlcance,
                onChange: setFiltroAlcance,
                placeholder: 'COMUNES Y ESPECÍFICOS',
                options: [{ label: 'COMUNES', value: 'true' }, { label: 'ESPECÍFICOS', value: 'false' }],
              },
              {
                value: filtroEstado,
                onChange: setFiltroEstado,
                placeholder: 'TODOS LOS ESTADOS',
                options: [{ label: 'ACTIVOS', value: 'ACTIVO' }, { label: 'INACTIVOS', value: 'INACTIVO' }],
              },
            ]}
          />
          <FeatureTable
            title="CATÁLOGO GENERAL"
            data={filtrados}
            columns={columns}
            loading={loading}
            emptyMessage="NINGÚN TIPO DE EVENTO COINCIDE CON LA BÚSQUEDA."
          />
        </>
      ) : (
        <OfertasCapillaPanel capillas={capillas} tipos={tipos} avisar={triggerAlert} />
      )}
      </Transicion>

      {modal && (
        <TipoEventoFormModal tipo={modal.tipo} guardando={guardando} error={error} onClose={() => setModal(null)} onSubmit={guardar} />
      )}
    </div>
  );
};

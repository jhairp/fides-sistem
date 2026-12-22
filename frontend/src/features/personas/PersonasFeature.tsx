import React, { useCallback, useEffect, useState } from 'react';
import { Plus, Users } from 'lucide-react';
import type { EstadoPersona, Persona } from '../../domain/types';
import { personasService } from '../../services/personas';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { nombrePropio } from '../../utils/texto';
import { FeatureTable, type TableColumn } from '../../components/common/FeatureTable';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { usePaginacionServidor } from '../../hooks/usePaginacionServidor';
import { EditButton, StatusToggleButton } from '../../components/common/TableButtons';
import { PersonaFormModal } from './PersonaFormModal';
import { fechaDMY, nombreDe } from '../partidas/utils';

// Solo ergonomía: el backend valida quién puede dar de baja
const ROLES_BAJA = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];

const TIPOS: Record<string, string> = {
  FIEL: 'FIEL', SACERDOTE: 'SACERDOTE', PADRE_MADRE: 'PADRE/MADRE', PADRINO_MADRINA: 'PADRINO/MADRINA',
  TESTIGO: 'TESTIGO', HISTORICO: 'HISTÓRICO',
};

export const PersonasFeature: React.FC = () => {
  const { user } = useAuth();
  const puedeDarBaja = !!user && (user.is_superuser || ROLES_BAJA.includes(user.role || ''));

  const [personas, setPersonas] = useState<Persona[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [formAbierto, setFormAbierto] = useState(false);
  const [editando, setEditando] = useState<Persona | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filtroEstado, setFiltroEstado] = useState('');
  const [filtroTipo, setFiltroTipo] = useState('FIEL'); // titulares; padres y padrinos son la mayoría de las fichas
  const pag = usePaginacionServidor(20, () => setLoading(true));
  const { page, pageSize } = pag.tabla;
  const { setTotalItems } = pag;
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargar = useCallback(
    (search: string, estado: string, tipo_persona: string, pagina: number, tamano: number) =>
      personasService
        .getPersonas({ search, estado, tipo_persona, page: pagina, page_size: tamano })
        .then((r) => { setPersonas(r.results); setTotal(r.count); setTotalItems(r.count); })
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS PERSONAS'), 3000))
        .finally(() => setLoading(false)),
    [triggerAlert, setTotalItems]
  );

  useEffect(() => {
    const t = setTimeout(() => cargar(searchTerm.trim(), filtroEstado, filtroTipo, page, pageSize), 350);
    return () => clearTimeout(t);
  }, [searchTerm, filtroEstado, filtroTipo, page, pageSize, cargar]);

  const recargar = () => {
    setLoading(true);
    cargar(searchTerm.trim(), filtroEstado, filtroTipo, page, pageSize);
  };

  const guardar = async (p: Persona) => {
    setGuardando(true);
    try {
      if (editando) {
        await personasService.updatePersona(p);
        triggerAlert('editado', 'PERSONA ACTUALIZADA');
      } else {
        await personasService.createPersona(p);
        triggerAlert('creado', 'PERSONA REGISTRADA');
      }
      setFormAbierto(false);
      setEditando(null);
      recargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL GUARDAR LA PERSONA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const cambiarEstado = async (p: Persona) => {
    const nuevo: EstadoPersona = p.estado === 'INACTIVO' ? 'ACTIVO' : 'INACTIVO';
    try {
      await personasService.cambiarEstado(p.id as string, nuevo);
      triggerAlert(nuevo === 'ACTIVO' ? 'activo' : 'inactivo', `PERSONA ${nuevo === 'ACTIVO' ? 'REACTIVADA' : 'DADA DE BAJA'}`);
      recargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CAMBIAR EL ESTADO'), 3500);
    }
  };

  const columns: TableColumn<Persona>[] = [
    {
      header: 'Nombre completo',
      render: (p) => (
        <p className="font-titulo font-bold text-lg leading-tight flex flex-wrap items-baseline gap-x-2 min-w-44">
          <span>{nombrePropio(nombreDe(p))}</span>
        </p>
      ),
    },
    { header: 'CI', render: (p) => <span className="tabular-nums">{p.ci || '—'}</span> },
    {
      header: 'Nacimiento',
      render: (p) => (
        <span className="whitespace-nowrap tabular-nums">
          {fechaDMY(p.fecha_nacimiento) || '—'}
        </span>
      ),
    },
    { header: 'Tipo', render: (p) => <span className="text-sm">{TIPOS[p.tipo_persona || ''] || p.tipo_persona}</span> },
    {
      header: 'Estado',
      className: 'text-center',
      render: (p) =>
        puedeDarBaja && p.estado !== 'FALLECIDO' ? (
          <StatusToggleButton isActive={p.estado !== 'INACTIVO'} onToggle={() => cambiarEstado(p)} activeText="ACTIVO" inactiveText="INACTIVO" />
        ) : (
          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${p.estado === 'ACTIVO'
            ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
            : 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300'}`}>
            {p.estado}
          </span>
        ),
    },
    {
      header: 'Acciones',
      className: 'text-center',
      render: (p) => (
        <div className="flex justify-center">
          {p.estado !== 'INACTIVO' && <EditButton title="Editar persona" onClick={() => { setEditando(p); setFormAbierto(true); }} />}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="PERSONAS"
        description={`Fichas de feligreses y personas de las partidas (${total.toLocaleString('es-BO')} encontradas).`}
        icon={Users}
        action={
          <button
            onClick={() => { setEditando(null); setFormAbierto(true); }}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte text-white font-semibold text-sm flex items-center justify-center gap-2 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Registrar persona</span>
          </button>
        }
      />

      <FeatureSearchFilters
        searchTerm={searchTerm}
        onSearchTermChange={(v) => { setSearchTerm(v); pag.irAPrimera(); }}
        placeholder="BUSCAR POR NOMBRE O CI..."
        selectFilters={[{
          value: filtroTipo,
          onChange: (v) => { setFiltroTipo(v); pag.irAPrimera(); },
          placeholder: 'TODOS LOS TIPOS',
          options: Object.entries(TIPOS).map(([value, label]) => ({ label, value })),
        }, {
          value: filtroEstado,
          onChange: (v) => { setFiltroEstado(v); pag.irAPrimera(); },
          placeholder: 'TODOS LOS ESTADOS',
          options: [
            { label: 'ACTIVOS', value: 'ACTIVO' },
            { label: 'INACTIVOS', value: 'INACTIVO' },
            { label: 'FALLECIDOS', value: 'FALLECIDO' },
          ],
        }]}
      />

      <FeatureTable title="Personas" columns={columns} data={personas} loading={loading} emptyMessage="No se encontraron personas." serverPagination={pag.tabla} />

      {formAbierto && (
        <PersonaFormModal persona={editando} guardando={guardando} onClose={() => { setFormAbierto(false); setEditando(null); }} onSubmit={guardar} />
      )}
    </div>
  );
};

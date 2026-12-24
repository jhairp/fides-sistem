import React, { useCallback, useEffect, useState } from 'react';
import { Church, Plus, Save, Users } from 'lucide-react';
import type { Parroquia } from '../domain/types';
import { institucionService } from '../services/institucion';
import { mensajeErrorApi } from '../services/bautismos';
import { useActionAlert } from '../hooks/useActionAlert';
import { useAuth } from '../hooks/useAuth';
import ActionOverlay from '../components/common/ActionOverlay';
import TopAlert from '../components/common/TopAlert';
import { FeatureHeader } from '../components/common/FeatureHeader';
import { FeatureTable, type TableColumn } from '../components/common/FeatureTable';
import { EditButton, StatusToggleButton } from '../components/common/TableButtons';
import { inputCls, labelCls } from './partidas/utils';
import { SacerdotesParroquiaModal } from './parroquias/SacerdotesParroquiaModal';
import { puedeEnlazarPropios } from '../utils/cuenta';

// Solo ergonomía: el backend valida roles (y que el párroco edite solo su parroquia)
const ROLES_ADMIN = ['SUPERADMIN', 'ADMINISTRADOR'];

const ParroquiaModal: React.FC<{
  parroquia: Parroquia | null;
  guardando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (p: Partial<Parroquia>) => void;
}> = ({ parroquia, guardando, error, onClose, onSubmit }) => {
  const [d, setD] = useState({
    nombre: parroquia?.nombre || '',
    diocesis: parroquia?.diocesis || 'ARQUIDIÓCESIS DE LA PAZ',
    telefono: parroquia?.telefono || '',
    direccion: parroquia?.direccion || '',
  });
  const campo = (k: keyof typeof d, label: string, mayus = true, required = false) => (
    <div>
      <label className={labelCls}>{label}{required && ' *'}</label>
      <input required={required} value={d[k]} onChange={(e) => setD({ ...d, [k]: mayus ? e.target.value.toUpperCase() : e.target.value })} className={inputCls} />
    </div>
  );
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <form
        onSubmit={(e) => { e.preventDefault(); onSubmit({ id: parroquia?.id, ...d, telefono: d.telefono.trim() || undefined, direccion: d.direccion.trim() || undefined }); }}
        className="relative w-full max-w-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs uppercase font-bold"
      >
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <Church className="w-4 h-4 text-blue-600" /> {parroquia ? 'EDITAR PARROQUIA' : 'REGISTRAR PARROQUIA'}
        </h3>
        {error && <p className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300">{error}</p>}
        <div className="grid grid-cols-2 gap-3">
          {campo('nombre', 'NOMBRE', true, true)}
          {campo('diocesis', 'DIÓCESIS')}
          {campo('telefono', 'TELÉFONO', false)}
          {campo('direccion', 'DIRECCIÓN')}
        </div>
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
          <button type="submit" disabled={guardando} className="px-5 py-2 text-sm font-semibold rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white flex items-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" /> {guardando ? 'Guardando...' : 'Guardar'}
          </button>
        </div>
      </form>
    </div>
  );
};

export const ParroquiasFeature: React.FC = () => {
  const { user } = useAuth();
  const esAdmin = !!user && (user.is_superuser || ROLES_ADMIN.includes(user.role || ''));
  const puedeEditar = esAdmin || user?.role === 'PARROCO';

  const [parroquias, setParroquias] = useState<Parroquia[]>([]);
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState<{ parroquia: Parroquia | null } | null>(null);
  const [sacerdotesDe, setSacerdotesDe] = useState<Parroquia | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargar = useCallback(
    () =>
      institucionService.getParroquias()
        .then(setParroquias)
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS PARROQUIAS'), 3000))
        .finally(() => setLoading(false)),
    [triggerAlert]
  );
  useEffect(() => { cargar(); }, [cargar]);

  const guardar = async (p: Partial<Parroquia>) => {
    setGuardando(true);
    setError('');
    try {
      await institucionService.guardarParroquia(p);
      triggerAlert(p.id ? 'editado' : 'creado', p.id ? 'PARROQUIA ACTUALIZADA' : 'PARROQUIA REGISTRADA');
      setModal(null);
      cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR LA PARROQUIA'));
    } finally {
      setGuardando(false);
    }
  };

  const cambiarEstado = async (p: Parroquia) => {
    try {
      await institucionService.cambiarEstadoParroquia(p);
      const activa = p.estado === 'INACTIVA';
      triggerAlert(activa ? 'activo' : 'inactivo', `PARROQUIA ${activa ? 'ACTIVADA' : 'DADA DE BAJA'}`);
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CAMBIAR EL ESTADO'), 3500);
    }
  };

  const columns: TableColumn<Parroquia>[] = [
    { header: 'Nombre', render: (p) => <span className="text-xs font-bold uppercase">{p.nombre}</span> },
    { header: 'Diócesis', render: (p) => <span className="text-xs uppercase">{p.diocesis || '—'}</span> },
    { header: 'Teléfono', render: (p) => <span className="text-xs font-mono">{p.telefono || '—'}</span> },
    { header: 'Dirección', render: (p) => <span className="text-xs uppercase">{p.direccion || '—'}</span> },
    {
      header: 'Estado',
      className: 'text-center',
      render: (p) => esAdmin
        ? <StatusToggleButton isActive={p.estado === 'ACTIVA'} onToggle={() => cambiarEstado(p)} activeText="ACTIVA" inactiveText="INACTIVA" />
        : <span className="text-[10px] font-bold">{p.estado}</span>,
    },
    {
      header: 'Acciones',
      className: 'text-center',
      render: (p) => (
        <div className="flex justify-center items-center gap-1">
          {p.en_jurisdiccion && p.estado === 'ACTIVA' && (
            <button onClick={() => setSacerdotesDe(p)} title="Enlazar sacerdotes y agregar padres invitados"
              className="h-9 px-3 inline-flex items-center gap-2 rounded-lg text-sm font-semibold text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 transition-colors cursor-pointer">
              <Users className="w-4.5 h-4.5" /> Sacerdotes
            </button>
          )}
          {puedeEditar && p.en_jurisdiccion && <EditButton title="Editar parroquia" onClick={() => { setError(''); setModal({ parroquia: p }); }} />}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <FeatureHeader
        title="PARROQUIAS"
        description="Parroquias registradas y los sacerdotes de cada una."
        icon={Church}
        action={esAdmin ? (
          <button onClick={() => { setError(''); setModal({ parroquia: null }); }} className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte text-white font-semibold text-sm flex items-center gap-2 cursor-pointer">
            <Plus className="w-4 h-4" /> Nueva parroquia
          </button>
        ) : undefined}
      />
      <FeatureTable title="Parroquias" columns={columns} data={parroquias} loading={loading} emptyMessage="No hay parroquias registradas." defaultPageSize={20} />
      {modal && <ParroquiaModal parroquia={modal.parroquia} guardando={guardando} error={error} onClose={() => setModal(null)} onSubmit={guardar} />}
      {sacerdotesDe && (
        <SacerdotesParroquiaModal parroquia={sacerdotesDe} puedeEnlazarPropios={puedeEnlazarPropios(user)}
          onClose={() => setSacerdotesDe(null)} onCambio={triggerAlert} />
      )}
    </div>
  );
};

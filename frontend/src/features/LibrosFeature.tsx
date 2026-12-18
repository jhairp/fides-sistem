import React, { useCallback, useEffect, useState } from 'react';
import { BookMarked, Plus, Save } from 'lucide-react';
import type { Capilla, LibroSacramental } from '../domain/types';
import { institucionService } from '../services/institucion';
import { mensajeErrorApi } from '../services/bautismos';
import { useActionAlert } from '../hooks/useActionAlert';
import { useAuth } from '../hooks/useAuth';
import ActionOverlay from '../components/common/ActionOverlay';
import TopAlert from '../components/common/TopAlert';
import { FeatureHeader } from '../components/common/FeatureHeader';
import { FeatureSearchFilters } from '../components/common/FeatureSearchFilters';
import { FeatureTable, type TableColumn } from '../components/common/FeatureTable';
import { EditButton } from '../components/common/TableButtons';
import { SinCapillaAviso } from '../components/common/SinCapillaAviso';
import { fechaDMY, inputCls, labelCls } from './partidas/utils';
import { SelectBuscador } from '../components/common/SelectBuscador';

// Solo ergonomía: crear libros = roles de escritura en su capilla; editar/cerrar/archivar = gobierno
const ROLES_GOBIERNO = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];
const TIPOS = [{ label: 'BAUTISMO', value: 'BAUTISMO' }, { label: 'MATRIMONIO', value: 'MATRIMONIO' }];
const ESTADOS = [{ label: 'ABIERTO', value: 'ABIERTO' }, { label: 'CERRADO', value: 'CERRADO' }, { label: 'ARCHIVADO', value: 'ARCHIVADO' }];
const colorEstado: Record<string, string> = {
  ABIERTO: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
  CERRADO: 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300',
  ARCHIVADO: 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
};

const LibroModal: React.FC<{
  libro: LibroSacramental | null;
  capillas: Capilla[];
  guardando: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (l: Partial<LibroSacramental>) => void;
}> = ({ libro, capillas, guardando, error, onClose, onSubmit }) => {
  const [d, setD] = useState<Partial<LibroSacramental>>(
    libro
      ? { id: libro.id, estado: libro.estado, fecha_apertura: libro.fecha_apertura, fecha_cierre: libro.fecha_cierre || '' }
      : { capilla: capillas[0]?.id || '', tipo_sacramento: 'BAUTISMO', numero_libro: '', fecha_apertura: new Date().toISOString().slice(0, 10) }
  );
  const set = (k: keyof LibroSacramental, v: string) => setD((x) => ({ ...x, [k]: v }));
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <form
        onSubmit={(e) => { e.preventDefault(); onSubmit({ ...d, fecha_cierre: d.fecha_cierre || undefined }); }}
        className="relative w-full max-w-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs uppercase font-bold"
      >
        <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
          <BookMarked className="w-4 h-4 text-blue-600" />
          {libro ? `EDITAR LIBRO ${libro.numero_libro} · ${libro.tipo_sacramento} · ${libro.capilla_nombre}` : 'REGISTRAR LIBRO'}
        </h3>
        {error && <p className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300">{error}</p>}
        {!libro && (
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className={labelCls}>CAPILLA *</label>
              <SelectBuscador required value={d.capilla || ''} onChange={(v) => set('capilla', v)} className={inputCls} opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
            </div>
            <div>
              <label className={labelCls}>SACRAMENTO *</label>
              <select value={d.tipo_sacramento} onChange={(e) => set('tipo_sacramento', e.target.value)} className={inputCls}>
                {TIPOS.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
            </div>
            <div>
              <label className={labelCls}>N° DE LIBRO *</label>
              <input required value={d.numero_libro} onChange={(e) => set('numero_libro', e.target.value.toUpperCase())} className={inputCls} />
            </div>
          </div>
        )}
        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className={labelCls}>FECHA DE APERTURA *</label>
            <input type="date" required value={d.fecha_apertura || ''} onChange={(e) => set('fecha_apertura', e.target.value)} className={inputCls} />
          </div>
          {libro && (
            <>
              <div>
                <label className={labelCls}>FECHA DE CIERRE</label>
                <input type="date" value={d.fecha_cierre || ''} onChange={(e) => set('fecha_cierre', e.target.value)} className={inputCls} />
              </div>
              <div>
                <label className={labelCls}>ESTADO</label>
                <select value={d.estado} onChange={(e) => set('estado', e.target.value)} className={inputCls}>
                  {ESTADOS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
                </select>
              </div>
            </>
          )}
        </div>
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">CANCELAR</button>
          <button type="submit" disabled={guardando} className="px-5 py-2 text-sm font-bold rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white shadow-md flex items-center gap-2 cursor-pointer">
            <Save className="w-4 h-4" /> {guardando ? 'GUARDANDO...' : 'GUARDAR'}
          </button>
        </div>
      </form>
    </div>
  );
};

export const LibrosFeature: React.FC = () => {
  const { user } = useAuth();
  const esGobierno = !!user && (user.is_superuser || ROLES_GOBIERNO.includes(user.role || ''));

  const [libros, setLibros] = useState<LibroSacramental[]>([]);
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [loading, setLoading] = useState(true);
  const [filtroTipo, setFiltroTipo] = useState('');
  const [filtroEstado, setFiltroEstado] = useState('');
  const [filtroCapilla, setFiltroCapilla] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [modal, setModal] = useState<{ libro: LibroSacramental | null } | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargar = useCallback(
    () =>
      institucionService.getLibros({ tipo_sacramento: filtroTipo, estado: filtroEstado, capilla: filtroCapilla })
        .then(setLibros)
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LOS LIBROS'), 3000))
        .finally(() => setLoading(false)),
    [filtroTipo, filtroEstado, filtroCapilla, triggerAlert]
  );
  useEffect(() => { cargar(); }, [cargar]);
  useEffect(() => { institucionService.getCapillas().then((c) => setCapillas(c.filter((x) => x.estado === 'ACTIVA'))).catch(() => setCapillas([])); }, []);

  const guardar = async (l: Partial<LibroSacramental>) => {
    setGuardando(true);
    setError('');
    try {
      await institucionService.guardarLibro(l);
      triggerAlert(l.id ? 'editado' : 'creado', l.id ? 'LIBRO ACTUALIZADO' : 'LIBRO REGISTRADO');
      setModal(null);
      cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR EL LIBRO'));
    } finally {
      setGuardando(false);
    }
  };

  const q = searchTerm.trim().toUpperCase();
  const visibles = q ? libros.filter((l) => l.numero_libro.toUpperCase().includes(q)) : libros;

  const columns: TableColumn<LibroSacramental>[] = [
    { header: 'Capilla', render: (l) => <span className="text-xs font-bold uppercase">{l.capilla_nombre}</span> },
    { header: 'Sacramento', render: (l) => <span className="text-xs uppercase">{l.tipo_sacramento}</span> },
    { header: 'Libro', render: (l) => <span className="text-xs font-mono font-bold">LIBRO {l.numero_libro}</span> },
    { header: 'Apertura', render: (l) => <span className="text-xs font-mono">{fechaDMY(l.fecha_apertura) || '—'}</span> },
    { header: 'Cierre', render: (l) => <span className="text-xs font-mono">{fechaDMY(l.fecha_cierre) || '—'}</span> },
    { header: 'Partidas', className: 'text-center', render: (l) => <span className="text-xs font-mono">{(l.total_partidas ?? 0).toLocaleString('es-BO')}</span> },
    { header: 'Estado', className: 'text-center', render: (l) => <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${colorEstado[l.estado]}`}>{l.estado}</span> },
    {
      header: 'Acciones',
      className: 'text-center',
      render: (l) => <div className="flex justify-center">{esGobierno && <EditButton title="Editar libro" onClick={() => { setError(''); setModal({ libro: l }); }} />}</div>,
    },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <SinCapillaAviso />
      <FeatureHeader
        title="LIBROS SACRAMENTALES"
        description="Libros de las capillas de su jurisdicción. Cerrar o archivar un libro lo hacen párroco, rector o administración."
        icon={BookMarked}
        action={capillas.length ? (
          <button onClick={() => { setError(''); setModal({ libro: null }); }} className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs uppercase tracking-wider shadow-md flex items-center gap-2 cursor-pointer">
            <Plus className="w-4 h-4" /> NUEVO LIBRO
          </button>
        ) : undefined}
      />
      <FeatureSearchFilters
        searchTerm={searchTerm}
        onSearchTermChange={setSearchTerm}
        placeholder="BUSCAR POR NÚMERO DE LIBRO..."
        selectFilters={[
          { value: filtroCapilla, onChange: setFiltroCapilla, placeholder: 'TODAS LAS CAPILLAS', options: capillas.map((c) => ({ label: c.nombre, value: c.id })) },
          { value: filtroTipo, onChange: setFiltroTipo, placeholder: 'TODOS LOS SACRAMENTOS', options: TIPOS },
          { value: filtroEstado, onChange: setFiltroEstado, placeholder: 'TODOS LOS ESTADOS', options: ESTADOS },
        ]}
      />
      <FeatureTable title="Libros" columns={columns} data={visibles} loading={loading} emptyMessage="No hay libros en su jurisdicción." defaultPageSize={20} />
      {modal && <LibroModal libro={modal.libro} capillas={capillas} guardando={guardando} error={error} onClose={() => setModal(null)} onSubmit={guardar} />}
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { ClipboardList, User, Clock } from 'lucide-react';
import type { AuditLog } from '../domain/types';
import { apiClient } from '../services/api';
import { mensajeErrorApi } from '../services/bautismos';
import { useActionAlert } from '../hooks/useActionAlert';
import TopAlert from '../components/common/TopAlert';
import { FeatureHeader } from '../components/common/FeatureHeader';
import { FeatureTable, type TableColumn } from '../components/common/FeatureTable';
import { FeatureSearchFilters } from '../components/common/FeatureSearchFilters';

const accionColor: Record<string, string> = {
  CREACION: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
  MODIFICACION: 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300',
  RECTIFICACION: 'bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300',
  ANULACION: 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300',
};

// Pista de auditoría real (/sacramentos/auditorias/): el backend filtra por rol y jurisdicción
export const AuditoriaFeature: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [accion, setAccion] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  useEffect(() => {
    const t = setTimeout(() => {
      apiClient
        .get('/sacramentos/auditorias/', { params: { page_size: 100, search: searchTerm.trim() || undefined, accion: accion || undefined } })
        .then((r) => { setLogs(r.data.results || r.data); setTotal(r.data.count ?? 0); })
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CARGAR LA AUDITORÍA'), 3000))
        .finally(() => setLoading(false));
    }, 350);
    return () => clearTimeout(t);
  }, [searchTerm, accion, triggerAlert]);

  const columns: TableColumn<AuditLog>[] = [
    {
      header: 'Fecha y Hora',
      render: (log) => (
        <span className="text-slate-500 dark:text-slate-400 flex items-center gap-1.5 font-semibold text-xs">
          <Clock className="w-3.5 h-3.5 text-blue-600 flex-shrink-0" />
          {new Date(log.created_at).toLocaleString('es-BO')}
        </span>
      ),
    },
    {
      header: 'Usuario',
      render: (log) => (
        <span className="font-bold flex items-center gap-1.5 text-xs uppercase">
          <User className="w-3.5 h-3.5 text-blue-600 flex-shrink-0" />
          {log.usuario_username}
        </span>
      ),
    },
    {
      header: 'Acción',
      render: (log) => (
        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${accionColor[log.accion] || ''}`}>{log.accion}</span>
      ),
    },
    {
      header: 'Partida',
      render: (log) => (
        <span className="text-xs font-semibold uppercase">
          {log.tipo_sacramento} · {log.ubicacion}
        </span>
      ),
    },
    {
      header: 'Motivo',
      render: (log) => <span className="text-xs uppercase text-slate-600 dark:text-slate-300">{log.motivo_justificacion || '—'}</span>,
    },
  ];

  return (
    <div className="space-y-4">
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <FeatureHeader
        title="REGISTRO DE AUDITORÍA"
        description={`Historial inalterable de creación, modificación y anulación de partidas (${total.toLocaleString('es-BO')} registros). Se muestran los 100 más recientes.`}
        icon={ClipboardList}
      />

      <FeatureSearchFilters
        searchTerm={searchTerm}
        onSearchTermChange={setSearchTerm}
        placeholder="BUSCAR POR USUARIO, FOLIO, PARTIDA O MOTIVO..."
        selectFilters={[{
          value: accion,
          onChange: setAccion,
          placeholder: 'TODAS LAS ACCIONES',
          options: Object.keys(accionColor).map((a) => ({ label: a, value: a })),
        }]}
      />

      <FeatureTable
        title="Bitácora de Eventos"
        columns={columns}
        data={logs}
        loading={loading}
        emptyMessage="No hay registros de auditoría en su jurisdicción."
        defaultPageSize={20}
      />
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { ClipboardList, User, Clock, X } from 'lucide-react';
import type { AuditLog } from '../domain/types';
import { apiClient } from '../services/api';
import { mensajeErrorApi } from '../services/bautismos';
import { useActionAlert } from '../hooks/useActionAlert';
import TopAlert from '../components/common/TopAlert';
import { FeatureHeader } from '../components/common/FeatureHeader';
import { FeatureTable, type TableColumn } from '../components/common/FeatureTable';
import { usePaginacionServidor } from '../hooks/usePaginacionServidor';
import { FeatureSearchFilters } from '../components/common/FeatureSearchFilters';
import { btnIcono } from './partidas/utils';
import { oracion } from '../utils/texto';
import { Eye } from 'lucide-react';

const texto = (v: unknown): string => {
  if (v === null || v === undefined || v === '') return '—';
  if (typeof v === 'boolean') return v ? 'SÍ' : 'NO';
  if (Array.isArray(v) && v.every((x) => typeof x === 'string')) return v.join(', ') || '—';
  return typeof v === 'object' ? JSON.stringify(v) : String(v);
};

// Mismos nombres que MODULO_DE_TABLA en backend/apps/common/auditoria.py
const MODULOS = ['PARTIDAS', 'PERSONAS', 'SACERDOTES', 'EVENTOS Y RESERVAS', 'HORARIOS Y BLOQUEOS', 'TIPOS DE EVENTO Y PRECIOS',
  'CONTABILIDAD', 'LIBROS', 'CAPILLAS', 'CERTIFICADOS', 'USUARIOS Y ROLES'];

// Compara datos anteriores y nuevos campo por campo; resalta lo que cambió
const DetalleAuditoria: React.FC<{ log: AuditLog; onClose: () => void }> = ({ log, onClose }) => {
  const antes = log.datos_anteriores || {};
  const despues = log.datos_nuevos || {};
  const campos = [...new Set([...Object.keys(antes), ...Object.keys(despues)])].sort();
  const cambiados = campos.filter((c) => texto(antes[c]) !== texto(despues[c]));
  const [todos, setTodos] = useState(false);
  const lista = todos ? campos : cambiados;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <div className="relative w-full max-w-3xl max-h-[90vh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6 space-y-4 text-xs">
        <div className="flex items-start justify-between gap-3">
          <div className="uppercase font-bold">
            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${accionColor[log.accion] || ''}`}>{log.accion}</span>
            <p className="mt-1 text-slate-900 dark:text-slate-100">{log.elemento} · {log.ubicacion}</p>
            <p className="text-[10px] text-slate-500">{new Date(log.created_at).toLocaleString('es-BO')} · {log.usuario_username}{log.ip_origen ? ` · IP ${log.ip_origen}` : ''}</p>
            {log.motivo_justificacion && <p className="text-[11px] text-slate-600 dark:text-slate-300 mt-1">MOTIVO: {log.motivo_justificacion}</p>}
          </div>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-5 h-5" /></button>
        </div>
        {campos.length > cambiados.length && <label className="flex items-center gap-2 text-[11px] font-bold uppercase text-slate-500 cursor-pointer">
          <input type="checkbox" checked={todos} onChange={(e) => setTodos(e.target.checked)} className="accent-blue-600" />
          Mostrar también los campos sin cambios ({cambiados.length} de {campos.length} cambiaron)
        </label>}
        <table className="w-full border-collapse">
          <thead>
            <tr className="text-[10px] uppercase text-slate-500 text-left">
              <th className="p-2 border-b border-slate-200 dark:border-slate-800">Campo</th>
              <th className="p-2 border-b border-slate-200 dark:border-slate-800">Antes</th>
              <th className="p-2 border-b border-slate-200 dark:border-slate-800">Después</th>
            </tr>
          </thead>
          <tbody>
            {lista.length === 0 && <tr><td colSpan={3} className="p-4 text-center text-slate-400">Sin diferencias registradas.</td></tr>}
            {lista.map((c) => {
              const cambio = cambiados.includes(c);
              return (
                <tr key={c} className={cambio ? 'bg-amber-50/60 dark:bg-amber-950/20' : ''}>
                  <td className="p-2 border-b border-slate-100 dark:border-slate-800 font-bold">{oracion(c.replaceAll('_', ' ').toUpperCase())}</td>
                  <td className={`p-2 border-b border-slate-100 dark:border-slate-800 font-mono break-all ${cambio ? 'text-rose-700 dark:text-rose-300' : ''}`}>{texto(antes[c])}</td>
                  <td className={`p-2 border-b border-slate-100 dark:border-slate-800 font-mono break-all ${cambio ? 'text-emerald-700 dark:text-emerald-300' : ''}`}>{texto(despues[c])}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

const accionColor: Record<string, string> = {
  CREACION: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
  MODIFICACION: 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300',
  RECTIFICACION: 'bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300',
  ACTIVACION: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
  DESACTIVACION: 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
  ELIMINACION: 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300',
  ANULACION: 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300',
  IMPRESION: 'bg-violet-100 text-violet-700 dark:bg-violet-950 dark:text-violet-300',
};

// Pista de auditoría real (/sacramentos/auditorias/): el backend filtra por rol y jurisdicción
export const AuditoriaFeature: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [accion, setAccion] = useState('');
  const [modulo, setModulo] = useState('');
  const pag = usePaginacionServidor(20, () => setLoading(true));
  const { page, pageSize } = pag.tabla;
  const { setTotalItems } = pag;
  const [detalle, setDetalle] = useState<AuditLog | null>(null);
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  useEffect(() => {
    const t = setTimeout(() => {
      apiClient
        .get('/sacramentos/auditorias/', { params: { page, page_size: pageSize, search: searchTerm.trim() || undefined, accion: accion || undefined, modulo: modulo || undefined } })
        .then((r) => { setLogs(r.data.results || r.data); setTotal(r.data.count ?? 0); setTotalItems(r.data.count ?? 0); })
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CARGAR LA AUDITORÍA'), 3000))
        .finally(() => setLoading(false));
    }, 350);
    return () => clearTimeout(t);
  }, [searchTerm, accion, modulo, page, pageSize, triggerAlert, setTotalItems]);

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
      header: 'Módulo',
      render: (log) => <span className="text-xs font-semibold">{oracion(log.modulo)}</span>,
    },
    {
      header: 'Registro',
      render: (log) => (
        <div className="text-xs uppercase">
          <p className="font-semibold">{log.elemento} · {log.ubicacion}</p>
          {log.motivo_justificacion && <p className="mt-0.5 text-gris dark:text-slate-400">Motivo: {log.motivo_justificacion}</p>}
        </div>
      ),
    },
    {
      header: 'Detalle',
      className: 'text-center',
      render: (log) => (
        <div className="flex justify-center">
          <button onClick={() => setDetalle(log)} title="Ver detalle" className={btnIcono}><Eye className="w-4 h-4" /></button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <FeatureHeader
        title="Auditoría"
        description={`Todo lo que se agrega o cambia en el sistema: quién, cuándo y qué valor tenía antes (${total.toLocaleString('es-BO')} registros).`}
        icon={ClipboardList}
      />

      <FeatureSearchFilters
        searchTerm={searchTerm}
        onSearchTermChange={(v) => { setSearchTerm(v); pag.irAPrimera(); }}
        placeholder="BUSCAR POR USUARIO, REGISTRO, FOLIO O MOTIVO..."
        selectFilters={[{
          value: modulo,
          onChange: (v) => { setModulo(v); pag.irAPrimera(); },
          placeholder: 'TODOS LOS MÓDULOS',
          options: MODULOS.map((m) => ({ label: m, value: m })),
        }, {
          value: accion,
          onChange: (v) => { setAccion(v); pag.irAPrimera(); },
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
        serverPagination={pag.tabla}
      />
      {detalle && <DetalleAuditoria log={detalle} onClose={() => setDetalle(null)} />}
    </div>
  );
};

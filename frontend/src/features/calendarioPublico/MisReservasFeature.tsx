import React, { useCallback, useEffect, useState } from 'react';
import { Ban, Ticket } from 'lucide-react';
import type { Reserva } from '../../domain/types';
import { reservasService } from '../../services/eventos';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureTable, type TableColumn } from '../../components/common/FeatureTable';
import { bs, hora } from '../eventos/calendario';

const ESTADOS: Record<string, string> = {
  SOLICITADA: 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300',
  PAGO_PARCIAL: 'bg-sky-100 text-sky-700 dark:bg-sky-950 dark:text-sky-300',
  PAGADA: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
  CANCELADA: 'bg-slate-200 text-slate-500 dark:bg-slate-800',
};

/** Reservas del feligrés: estado y saldo propios; cancela las suyas que no tienen pagos. */
export const MisReservasFeature: React.FC = () => {
  const [reservas, setReservas] = useState<Reserva[]>([]);
  const [loading, setLoading] = useState(true);
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargar = useCallback(() => {
    reservasService.listar({})
      .then((r) => setReservas([...r].reverse()))
      .catch(() => setReservas([]))
      .finally(() => setLoading(false));
  }, []);
  useEffect(() => { cargar(); }, [cargar]);

  const cancelar = async (r: Reserva) => {
    try {
      await reservasService.cancelar(r.id, 'CANCELADA POR EL FELIGRÉS');
      triggerAlert('eliminado', 'RESERVA CANCELADA');
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CANCELAR'), 3000);
    }
  };

  const columns: TableColumn<Reserva>[] = [
    { header: 'FECHA', render: (r) => `${new Date(r.evento_inicio).toLocaleDateString('es-BO')} ${hora(r.evento_inicio)}` },
    { header: 'CAPILLA', render: (r) => r.capilla_nombre },
    { header: 'TIPO', render: (r) => `${r.tipo_nombre}${r.cantidad > 1 ? ` (${r.cantidad})` : ''}` },
    { header: 'INTENCIÓN', render: (r) => r.intencion || '-' },
    { header: 'ESTADO', render: (r) => <span className={`px-2 py-0.5 rounded-md text-[10px] font-black ${ESTADOS[r.estado] || ''}`}>{r.estado.replace('_', ' ')}</span> },
    { header: 'TOTAL', render: (r) => bs(r.monto_total) },
    { header: 'SALDO', render: (r) => bs(r.saldo) },
    {
      header: 'ACCIONES', className: 'text-center', render: (r) => (r.estado === 'SOLICITADA' ? (
        <button onClick={() => cancelar(r)} title="CANCELAR SOLICITUD"
          className="px-2 py-1 rounded-lg text-[10px] font-black text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 inline-flex items-center gap-1 cursor-pointer">
          <Ban className="w-3.5 h-3.5" /> CANCELAR
        </button>
      ) : '-'),
    },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <FeatureHeader title="MIS RESERVAS" icon={Ticket}
        description="Tus solicitudes se confirman al pagar en la capilla (QR o efectivo). Puedes cancelar las que aún no tienen pagos." />
      <FeatureTable title="RESERVAS" data={reservas} columns={columns} loading={loading} emptyMessage="TODAVÍA NO TIENES RESERVAS" />
    </div>
  );
};

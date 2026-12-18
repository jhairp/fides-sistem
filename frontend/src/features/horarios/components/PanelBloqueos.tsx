import React, { useCallback, useEffect, useState } from 'react';
import type { BloqueoCalendario } from '../../../domain/types';
import { horariosService } from '../../../services/eventos';
import { FeatureTable } from '../../../components/common/FeatureTable';
import type { TableColumn } from '../../../components/common/FeatureTable';
import { EditButton } from '../../../components/common/TableButtons';
import { inputCls, labelCls } from '../../partidas/utils';

interface Props {
  capilla: string;
  onEditar: (b: BloqueoCalendario) => void;
}

const fechaHora = (iso: string) => new Date(iso).toLocaleString('es-BO', { dateStyle: 'short', timeStyle: 'short' });

/** Lista de bloqueos activos de la capilla y de toda la parroquia (feriados incluidos) en un periodo. */
export const PanelBloqueos: React.FC<Props> = ({ capilla, onEditar }) => {
  const anio = new Date().getFullYear();
  const [desde, setDesde] = useState(`${anio}-01-01`);
  const [hasta, setHasta] = useState(`${anio + 1}-12-31`);
  const [filas, setFilas] = useState<BloqueoCalendario[]>([]);
  const [loading, setLoading] = useState(true);

  const cargar = useCallback(
    () => horariosService.bloqueos(desde, hasta, capilla).then(setFilas).catch(() => setFilas([])).finally(() => setLoading(false)),
    [capilla, desde, hasta]);
  useEffect(() => { cargar(); }, [cargar]);

  const columnas: TableColumn<BloqueoCalendario>[] = [
    { header: 'DESDE', render: (b) => fechaHora(b.inicio) },
    { header: 'HASTA', render: (b) => fechaHora(b.fin) },
    { header: 'MOTIVO', render: (b) => b.motivo },
    { header: 'DESCRIPCIÓN', render: (b) => b.descripcion || '—' },
    { header: 'ALCANCE', render: (b) => b.capilla_nombre || 'TODA LA PARROQUIA' },
    { header: 'ACCIONES', className: 'text-center', render: (b) => <div className="flex justify-center"><EditButton onClick={() => onEditar(b)} title="Editar o anular bloqueo" /></div> },
  ];

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-2">
        <div>
          <label className={labelCls}>DESDE</label>
          <input type="date" className={inputCls} value={desde} onChange={(e) => setDesde(e.target.value)} />
        </div>
        <div>
          <label className={labelCls}>HASTA</label>
          <input type="date" className={inputCls} value={hasta} onChange={(e) => setHasta(e.target.value)} />
        </div>
      </div>
      <FeatureTable title="BLOQUEOS ACTIVOS" data={filas} columns={columnas} loading={loading} emptyMessage="NO HAY BLOQUEOS EN ESTE PERIODO." />
    </div>
  );
};

import React, { useCallback, useEffect, useState } from 'react';
import { Plus, StickyNote } from 'lucide-react';
import type { NotaMarginal, NotaMarginalPayload, Persona } from '../../domain/types';
import { notasMarginalesService } from '../../services/notasMarginales';
import { partidasService } from '../../services/partidas';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureTable, type TableColumn } from '../../components/common/FeatureTable';
import { usePaginacionServidor } from '../../hooks/usePaginacionServidor';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { NotaMarginalFormModal } from './NotaMarginalFormModal';
import { SinCapillaAviso } from '../../components/common/SinCapillaAviso';
import { fechaDMY } from '../partidas/utils';

export const NotasMarginalesFeature: React.FC = () => {
  const [notas, setNotas] = useState<NotaMarginal[]>([]);
  const [sacerdotes, setSacerdotes] = useState<Persona[]>([]);
  const [loading, setLoading] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [formAbierto, setFormAbierto] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const pag = usePaginacionServidor(20, () => setLoading(true));
  const { page, pageSize } = pag.tabla;
  const { setTotalItems } = pag;
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargar = useCallback(
    (q: string, pagina: number, tamano: number) =>
      notasMarginalesService
        .listarNotas({ q: q || undefined, page: pagina, page_size: tamano })
        .then((r) => { setNotas(r.results); setTotalItems(r.count); })
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS NOTAS'), 3000))
        .finally(() => setLoading(false)),
    [triggerAlert, setTotalItems]
  );

  useEffect(() => {
    partidasService.getSacerdotes().then(setSacerdotes).catch(() => setSacerdotes([]));
  }, []);

  useEffect(() => {
    const t = setTimeout(() => cargar(searchTerm.trim(), page, pageSize), 350);
    return () => clearTimeout(t);
  }, [searchTerm, page, pageSize, cargar]);

  const guardar = async (datos: NotaMarginalPayload) => {
    setGuardando(true);
    try {
      await notasMarginalesService.createNota(datos);
      triggerAlert('creado', 'NOTA MARGINAL EMITIDA');
      setFormAbierto(false);
      setLoading(true);
      cargar(searchTerm.trim(), page, pageSize);
      partidasService.getSacerdotes().then(setSacerdotes).catch(() => undefined);
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL EMITIR LA NOTA'), 3500);
    } finally {
      setGuardando(false);
    }
  };

  const columns: TableColumn<NotaMarginal>[] = [
    {
      header: 'Bautizado / Partida',
      render: (n) => (
        <div className="space-y-0.5">
          <p className="font-bold text-slate-900 dark:text-slate-100 uppercase text-xs">{n.bautizado_nombre || '—'}</p>
          <p className="text-[10px] font-mono font-semibold text-slate-500">{n.ubicacion}</p>
        </div>
      ),
    },
    {
      header: 'Tipo',
      render: (n) => <span className="font-bold text-blue-700 dark:text-blue-400 text-xs">{n.tipo_anotacion.replace('_', ' ')}</span>,
    },
    { header: 'Descripción', render: (n) => <span className="text-xs uppercase">{n.descripcion}</span> },
    { header: 'Fecha Decreto', render: (n) => <span className="text-xs font-mono">{fechaDMY(n.fecha_decreto)}</span> },
    { header: 'Autorizado por', render: (n) => <span className="text-xs uppercase">{n.autorizado_por_nombre}</span> },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <SinCapillaAviso />

      <FeatureHeader
        title="NOTAS MARGINALES"
        description="Anotaciones formales sobre partidas de bautismo de su capilla. Son inmutables: para corregir, emita una rectificación."
        icon={StickyNote}
        action={
          <button
            onClick={() => setFormAbierto(true)}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs uppercase tracking-wider transition-all shadow-md shadow-blue-600/20 flex items-center justify-center gap-2 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>NUEVA NOTA MARGINAL</span>
          </button>
        }
      />

      <FeatureSearchFilters searchTerm={searchTerm} onSearchTermChange={(v) => { setSearchTerm(v); pag.irAPrimera(); }} placeholder="BUSCAR POR BAUTIZADO O DESCRIPCIÓN..." />

      <FeatureTable
        title="Notas emitidas"
        columns={columns}
        data={notas}
        loading={loading}
        emptyMessage="No hay notas marginales en su capilla."
        serverPagination={pag.tabla}
      />

      {formAbierto && (
        <NotaMarginalFormModal sacerdotes={sacerdotes} guardando={guardando} onClose={() => setFormAbierto(false)} onSubmit={guardar} />
      )}
    </div>
  );
};

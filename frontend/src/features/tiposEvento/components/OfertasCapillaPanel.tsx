import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Building2, Plus } from 'lucide-react';
import type { Capilla, TipoEvento, TipoEventoCapilla } from '../../../domain/types';
import { tiposEventoService } from '../../../services/eventos';
import { mensajeErrorApi } from '../../../services/bautismos';
import { FeatureTable } from '../../../components/common/FeatureTable';
import type { TableColumn } from '../../../components/common/FeatureTable';
import { StatusToggleButton } from '../../../components/common/TableButtons';
import { bs, estiloTipo } from '../../eventos/calendario';
import { inputCls } from '../../partidas/utils';
import { SelectBuscador } from '../../../components/common/SelectBuscador';

type Aviso = (tipo: 'creado' | 'editado' | 'activo' | 'inactivo' | 'error', mensaje: string, ms?: number) => void;

interface Props {
  capillas: Capilla[];
  tipos: TipoEvento[];
  avisar: Aviso;
}

/** Tipos de evento que ofrece una capilla: precio editable, activar/desactivar y habilitar tipos no ofrecidos. */
export const OfertasCapillaPanel: React.FC<Props> = ({ capillas, tipos, avisar }) => {
  const [capilla, setCapilla] = useState('');
  const [ofertas, setOfertas] = useState<TipoEventoCapilla[]>([]);
  const [precios, setPrecios] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [nuevoTipo, setNuevoTipo] = useState('');
  const capillaId = capilla || capillas[0]?.id || '';

  const cargar = useCallback(() => {
    if (!capillaId) return Promise.resolve();
    return tiposEventoService.ofertas(capillaId)
      .then((o) => { setOfertas(o); setPrecios(Object.fromEntries(o.map((x) => [x.id, x.precio]))); })
      .catch((err) => avisar('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LOS TIPOS DE LA CAPILLA'), 3000))
      .finally(() => setLoading(false));
  }, [capillaId, avisar]);
  useEffect(() => { cargar(); }, [cargar]);

  const noOfrecidos = useMemo(
    () => tipos.filter((t) => t.estado === 'ACTIVO' && !ofertas.some((o) => o.tipo_evento === t.id)),
    [tipos, ofertas]);

  const ejecutar = async (accion: () => Promise<unknown>, ok: Parameters<Aviso>[0], msg: string) => {
    try {
      await accion();
      avisar(ok, msg);
      cargar();
    } catch (err) {
      avisar('error', mensajeErrorApi(err, 'NO SE PUDO GUARDAR'), 3500);
    }
  };

  const guardarPrecio = (o: TipoEventoCapilla) => {
    const precio = precios[o.id];
    if (precio === undefined || Number(precio) === Number(o.precio)) return;
    ejecutar(() => tiposEventoService.editarOferta(o.id, { precio: String(precio || '0') }), 'editado', `PRECIO DE ${o.tipo_nombre} ACTUALIZADO`);
  };

  const habilitar = () => {
    const t = tipos.find((x) => x.id === nuevoTipo);
    if (!t) return;
    setNuevoTipo('');
    ejecutar(() => tiposEventoService.ofrecer(capillaId, t.id, t.precio_base), 'creado', `${t.nombre} HABILITADO EN LA CAPILLA`);
  };

  const columns: TableColumn<TipoEventoCapilla>[] = [
    {
      header: 'TIPO',
      render: (o) => (
        <span className={`inline-block px-2 py-0.5 rounded-md border text-[10px] font-black ${estiloTipo(o.tipo_codigo).chip}`}>{o.tipo_nombre}</span>
      ),
    },
    { header: 'CATEGORÍA', render: (o) => o.categoria },
    { header: 'ALCANCE', render: (o) => (o.es_comun ? 'COMÚN' : 'ESPECÍFICO') },
    { header: 'DURACIÓN', render: (o) => `${o.duracion_efectiva} MIN` },
    {
      header: 'PRECIO (BS)',
      render: (o) => (
        <input type="number" min={0} step="0.01" value={precios[o.id] ?? o.precio} title={`Actual: ${bs(o.precio)}`}
          onChange={(e) => setPrecios((p) => ({ ...p, [o.id]: e.target.value }))}
          onBlur={() => guardarPrecio(o)}
          onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur(); }}
          className={`${inputCls} w-28 p-1.5`} />
      ),
    },
    {
      header: 'ESTADO',
      className: 'text-center',
      render: (o) => (o.tipo_estado === 'INACTIVO' ? (
        <span className="text-[10px] font-bold text-slate-400" title="El tipo está dado de baja en el catálogo general">TIPO INACTIVO</span>
      ) : (
        <StatusToggleButton isActive={o.estado === 'ACTIVO'}
          onToggle={() => ejecutar(() => tiposEventoService.cambiarEstadoOferta(o), o.estado === 'ACTIVO' ? 'inactivo' : 'activo',
            `${o.tipo_nombre} ${o.estado === 'ACTIVO' ? 'DESACTIVADO' : 'ACTIVADO'} EN LA CAPILLA`)} />
      )),
    },
  ];

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <Building2 className="w-4 h-4 text-blue-600" />
        <div className="w-full max-w-md">
          <SelectBuscador value={capillaId} onChange={(v) => { setLoading(true); setCapilla(v); }} className={`${inputCls} text-xs font-bold uppercase`} opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
        </div>
        {noOfrecidos.length > 0 && (
          <div className="flex items-center gap-2 ml-auto">
            <select value={nuevoTipo} onChange={(e) => setNuevoTipo(e.target.value)} className={`${inputCls} text-xs font-bold uppercase`}>
              <option value="">HABILITAR OTRO TIPO...</option>
              {noOfrecidos.map((t) => <option key={t.id} value={t.id}>{t.nombre} ({bs(t.precio_base)})</option>)}
            </select>
            <button type="button" disabled={!nuevoTipo} onClick={habilitar}
              className="px-3 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white text-sm font-semibold flex items-center gap-1.5 cursor-pointer">
              <Plus className="w-4 h-4" /> Habilitar
            </button>
          </div>
        )}
      </div>
      <FeatureTable
        title="TIPOS OFRECIDOS POR LA CAPILLA"
        data={ofertas}
        columns={columns}
        loading={loading && !!capillaId}
        emptyMessage="ESTA CAPILLA NO OFRECE TIPOS DE EVENTO TODAVÍA."
      />
    </div>
  );
};

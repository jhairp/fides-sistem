import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Building2, Plus } from 'lucide-react';
import type { Capilla, TipoEvento, TipoEventoCapilla } from '../../../domain/types';
import { tiposEventoService } from '../../../services/eventos';
import { mensajeErrorApi } from '../../../services/bautismos';
import { FeatureTable } from '../../../components/common/FeatureTable';
import type { TableColumn } from '../../../components/common/FeatureTable';
import { EditButton, StatusToggleButton } from '../../../components/common/TableButtons';
import { bs, estiloTipo } from '../../eventos/calendario';
import { inputCls } from '../../partidas/utils';
import { Transicion } from '../../../components/common/Transicion';
import { TipoEventoFormModal } from '../modals/TipoEventoFormModal';
import { SelectBuscador } from '../../../components/common/SelectBuscador';

type Aviso = (tipo: 'creado' | 'editado' | 'activo' | 'inactivo' | 'error', mensaje: string, ms?: number) => void;

/** La oferta con la forma que edita el formulario de tipos: el precio y la duración son los de la capilla */
const comoTipo = (o: TipoEventoCapilla): TipoEvento => ({
  id: o.tipo_evento, codigo: o.tipo_codigo, nombre: o.tipo_nombre, categoria: o.categoria, es_comun: o.es_comun,
  duracion_minutos: o.duracion_efectiva, admite_varias_intenciones: o.admite_varias_intenciones,
  precio_base: o.precio, cuenta_contable: o.cuenta_contable, estado: o.tipo_estado,
});

const seOfrece = (o: TipoEventoCapilla) => o.estado === 'ACTIVO' && o.tipo_estado === 'ACTIVO';

interface Props {
  capillas: Capilla[];
  /** Catálogo general, para habilitar otros tipos; vacío para párroco y rector, que no lo ven */
  tipos: TipoEvento[];
  avisar: Aviso;
}

/** Tipos de evento de una capilla, activos e inactivos: precio, edición, tipos propios y habilitar los no ofrecidos. */
export const OfertasCapillaPanel: React.FC<Props> = ({ capillas, tipos, avisar }) => {
  const [capilla, setCapilla] = useState('');
  const [ofertas, setOfertas] = useState<TipoEventoCapilla[]>([]);
  const [precios, setPrecios] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [nuevoTipo, setNuevoTipo] = useState('');
  const [activas, setActivas] = useState(true);
  const [modal, setModal] = useState<{ oferta: TipoEventoCapilla | null } | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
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

  const guardarTipo = async (d: Partial<TipoEvento>) => {
    const o = modal?.oferta;
    setGuardando(true);
    setError('');
    try {
      if (!o) await tiposEventoService.crearEnCapilla(capillaId, d);
      else if (o.tipo_propio) await tiposEventoService.editarTipoPropio(o.id, d);
      else await tiposEventoService.editarOferta(o.id, { precio: d.precio_base, duracion_minutos: d.duracion_minutos });
      avisar(o ? 'editado' : 'creado', o ? 'TIPO DE EVENTO ACTUALIZADO' : 'TIPO DE EVENTO REGISTRADO EN LA CAPILLA');
      setModal(null);
      if (!o) setActivas(true);
      cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR EL TIPO DE EVENTO'));
    } finally {
      setGuardando(false);
    }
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
          className={`${inputCls} min-w-24 p-1.5`} />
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
    {
      header: 'ACCIONES',
      className: 'text-center',
      render: (o) => <EditButton onClick={() => { setError(''); setModal({ oferta: o }); }} title={`Editar ${o.tipo_nombre.toLowerCase()}`} />,
    },
  ];
  const visibles = ofertas.filter((o) => seOfrece(o) === activas);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <Building2 className="w-4 h-4 text-blue-600" />
        <div className="w-full max-w-md">
          <SelectBuscador value={capillaId} onChange={(v) => { setLoading(true); setCapilla(v); }} className={`${inputCls} text-xs font-bold uppercase`} opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
        </div>
        <button type="button" disabled={!capillaId} onClick={() => { setError(''); setModal({ oferta: null }); }}
          className="ml-auto px-3 py-2 rounded-lg bg-azul hover:bg-azul-fuerte disabled:opacity-50 text-white text-sm font-semibold flex items-center gap-1.5 cursor-pointer">
          <Plus className="w-4 h-4" /> Nuevo tipo en esta capilla
        </button>
        {noOfrecidos.length > 0 && (
          <div className="flex items-center gap-2">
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
      <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-0.5 w-fit">
        {([[true, 'Activas'], [false, 'Inactivas']] as [boolean, string][]).map(([v, label]) => (
          <button key={label} type="button" aria-pressed={activas === v} onClick={() => setActivas(v)}
            className={`px-4 py-1.5 rounded-lg text-sm font-semibold cursor-pointer transition-all ${activas === v ? 'bg-white dark:bg-slate-900 text-blue-700 dark:text-blue-300 shadow' : 'text-gris dark:text-slate-400'}`}>
            {label} ({ofertas.filter((o) => seOfrece(o) === v).length})
          </button>
        ))}
      </div>
      <Transicion clave={String(activas)}>
        <FeatureTable
          title={activas ? 'TIPOS QUE OFRECE LA CAPILLA' : 'TIPOS QUE LA CAPILLA NO OFRECE'}
          data={visibles}
          columns={columns}
          loading={loading && !!capillaId}
          emptyMessage={activas ? 'ESTA CAPILLA NO OFRECE TIPOS DE EVENTO TODAVÍA.' : 'NO HAY TIPOS INACTIVOS EN ESTA CAPILLA.'}
        />
      </Transicion>
      {modal && (
        <TipoEventoFormModal enCapilla tipo={modal.oferta && comoTipo(modal.oferta)} compartido={!!modal.oferta && !modal.oferta.tipo_propio}
          guardando={guardando} error={error} onClose={() => setModal(null)} onSubmit={guardarTipo} />
      )}
    </div>
  );
};

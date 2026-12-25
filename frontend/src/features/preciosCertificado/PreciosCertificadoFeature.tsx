import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Building2, Receipt } from 'lucide-react';
import type { Capilla, CuentaContable, PrecioCertificado, TipoPlantilla } from '../../domain/types';
import { preciosCertificadoService } from '../../services/preciosCertificado';
import { institucionService } from '../../services/institucion';
import { contabilidadService } from '../../services/contabilidad';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { FeatureTable, type TableColumn } from '../../components/common/FeatureTable';
import { StatusToggleButton } from '../../components/common/TableButtons';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { TIPOS_PLANTILLA, etiquetaTipo } from '../plantillas/lienzo';
import { bs } from '../eventos/calendario';
import { inputCls } from '../partidas/utils';
import { Transicion } from '../../components/common/Transicion';

const ROLES_GOBIERNO = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];
type Pestana = 'capilla' | 'general';
/** Fila de la capilla elegida: un sacramento con su precio (si ya tiene). */
type Fila = { tipo: TipoPlantilla; precio?: PrecioCertificado };

/**
 * Precios de los certificados por capilla. Al imprimir un certificado se cobra el precio activo de su capilla
 * y el ingreso se registra solo en contabilidad, en la cuenta indicada. Sin precio activo no se imprime.
 */
export const PreciosCertificadoFeature: React.FC = () => {
  const { user } = useAuth();
  const puedeEditar = !!user && (user.is_superuser || ROLES_GOBIERNO.includes(user.role || ''));
  const [pestana, setPestana] = useState<Pestana>('capilla');
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [capilla, setCapilla] = useState('');
  const [precios, setPrecios] = useState<PrecioCertificado[]>([]);
  const [cuentas, setCuentas] = useState<CuentaContable[]>([]);
  const [montos, setMontos] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filtroTipo, setFiltroTipo] = useState('');
  const [filtroEstado, setFiltroEstado] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();
  const capillaId = capilla || capillas[0]?.id || '';

  const cargar = useCallback(
    () => preciosCertificadoService.listar()
      .then((p) => { setPrecios(p); setMontos({}); })
      .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LOS PRECIOS'), 3000))
      .finally(() => setLoading(false)),
    [triggerAlert]);

  useEffect(() => { cargar(); }, [cargar]);
  useEffect(() => {
    institucionService.getCapillas()
      .then((c) => setCapillas(c.filter((x) => x.estado === 'ACTIVA').sort((a, b) => a.nombre.localeCompare(b.nombre))))
      .catch(() => setCapillas([]));
    contabilidadService.cuentas('INGRESO')
      .then((c) => setCuentas(c.filter((x) => x.estado === 'ACTIVA')))
      .catch(() => setCuentas([]));
  }, []);

  const filas: Fila[] = useMemo(
    () => TIPOS_PLANTILLA.map((t) => ({ tipo: t.value, precio: precios.find((p) => p.capilla === capillaId && p.tipo_sacramento === t.value) })),
    [precios, capillaId]);

  const ejecutar = async (accion: () => Promise<unknown>, ok: 'creado' | 'editado' | 'activo' | 'inactivo', msg: string) => {
    try {
      await accion();
      triggerAlert(ok, msg);
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO GUARDAR EL PRECIO'), 3500);
    } finally {
      cargar();
    }
  };

  const guardarMonto = (f: Fila) => {
    const monto = montos[f.tipo];
    if (monto === undefined || monto === '' || Number(monto) < 0) return;
    if (f.precio && Number(monto) === Number(f.precio.precio)) return;
    const nombre = etiquetaTipo(f.tipo);
    if (f.precio) {
      ejecutar(() => preciosCertificadoService.actualizar(f.precio!.id, { precio: monto }), 'editado', `PRECIO DEL CERTIFICADO DE ${nombre} ACTUALIZADO`);
    } else {
      ejecutar(() => preciosCertificadoService.crear({ capilla: capillaId, tipo_sacramento: f.tipo, precio: monto }), 'creado', `PRECIO DEL CERTIFICADO DE ${nombre} REGISTRADO`);
    }
  };

  const guardarCuenta = (f: Fila, cuenta: string) => {
    if (!f.precio) return;
    ejecutar(() => preciosCertificadoService.actualizar(f.precio!.id, { cuenta_contable: cuenta || null }), 'editado', 'CUENTA DE INGRESO ACTUALIZADA');
  };

  const cambiarEstado = (p: PrecioCertificado) => {
    const activar = p.estado === 'INACTIVO';
    ejecutar(() => preciosCertificadoService.actualizar(p.id, { estado: activar ? 'ACTIVO' : 'INACTIVO' }),
      activar ? 'activo' : 'inactivo', `PRECIO ${activar ? 'ACTIVADO' : 'DADO DE BAJA'}`);
  };

  const columnasCapilla: TableColumn<Fila>[] = [
    { header: 'CERTIFICADO', render: (f) => <span className="font-black text-xs">{etiquetaTipo(f.tipo)}</span> },
    {
      header: 'PRECIO (BS)',
      render: (f) => (puedeEditar ? (
        <input type="number" min={0} step="0.50" value={montos[f.tipo] ?? f.precio?.precio ?? ''} placeholder="SIN PRECIO"
          title={f.precio ? `Actual: ${bs(f.precio.precio)}` : 'Escriba el precio y presione Enter'}
          onChange={(e) => setMontos((m) => ({ ...m, [f.tipo]: e.target.value }))}
          onBlur={() => guardarMonto(f)}
          onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur(); }}
          className={`${inputCls.replace('w-full', '')} w-36 p-1.5`} />
      ) : (f.precio ? bs(f.precio.precio) : '—')),
    },
    {
      header: 'CUENTA DE INGRESO',
      render: (f) => (puedeEditar && f.precio ? (
        <select value={f.precio.cuenta_contable || ''} onChange={(e) => guardarCuenta(f, e.target.value)} className={`${inputCls.replace('w-full', '')} w-72 text-xs p-1.5`}>
          <option value="">1.1.14 DONACIÓN (POR DEFECTO)</option>
          {cuentas.map((c) => <option key={c.id} value={c.id}>{c.codigo} {c.nombre}</option>)}
        </select>
      ) : (f.precio ? <span className="text-xs">{f.precio.cuenta_codigo ? `${f.precio.cuenta_codigo} ${f.precio.cuenta_nombre}` : '1.1.14 DONACIÓN'}</span> : '—')),
    },
    {
      header: 'ESTADO',
      className: 'text-center',
      render: (f) => (!f.precio ? (
        <span className="text-[10px] font-bold text-amber-600" title="Sin precio activo no se puede imprimir este certificado en la capilla">SIN PRECIO</span>
      ) : puedeEditar ? (
        <div className="flex justify-center"><StatusToggleButton isActive={f.precio.estado === 'ACTIVO'} onToggle={() => cambiarEstado(f.precio!)} /></div>
      ) : f.precio.estado),
    },
  ];

  const generales = useMemo(() => {
    const q = searchTerm.trim().toUpperCase();
    return precios.filter((p) =>
      (!filtroTipo || p.tipo_sacramento === filtroTipo) &&
      (!filtroEstado || p.estado === filtroEstado) &&
      (!q || (p.capilla_nombre || '').toUpperCase().includes(q)));
  }, [precios, searchTerm, filtroTipo, filtroEstado]);

  const columnasGeneral: TableColumn<PrecioCertificado>[] = [
    { header: 'CAPILLA', render: (p) => <span className="text-xs font-bold uppercase">{p.capilla_nombre}</span> },
    { header: 'CERTIFICADO', render: (p) => etiquetaTipo(p.tipo_sacramento) },
    { header: 'PRECIO', render: (p) => <span className="font-black">{bs(p.precio)}</span> },
    { header: 'CUENTA', render: (p) => <span className="text-xs">{p.cuenta_codigo ? `${p.cuenta_codigo} ${p.cuenta_nombre}` : '1.1.14 DONACIÓN'}</span> },
    { header: 'ESTADO', render: (p) => <span className={`text-[10px] font-black ${p.estado === 'ACTIVO' ? 'text-emerald-600' : 'text-slate-400'}`}>{p.estado}</span> },
  ];

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="PRECIOS DE CERTIFICADOS"
        description="Lo que cobra cada capilla por certificado. Al imprimir, el ingreso se registra solo en contabilidad."
        icon={Receipt}
      />

      <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-0.5 w-fit">
        {([['capilla', 'POR CAPILLA'], ['general', 'VISTA GENERAL']] as [Pestana, string][]).map(([p, label]) => (
          <button key={p} onClick={() => setPestana(p)}
            className={`px-3 py-1.5 rounded-lg text-[10px] font-black uppercase cursor-pointer transition-all ${pestana === p ? 'bg-white dark:bg-slate-900 text-blue-700 dark:text-blue-300 shadow' : 'text-slate-500'}`}>
            {label}
          </button>
        ))}
      </div>

      <Transicion clave={pestana} className="space-y-4">
      {pestana === 'capilla' ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2 p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
            <Building2 className="w-4 h-4 text-blue-600" />
            <div className="w-full max-w-md">
              <SelectBuscador value={capillaId} onChange={setCapilla} className={`${inputCls} text-xs font-bold uppercase`}
                opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
            </div>
            <p className="text-[10px] text-slate-500 font-semibold ml-auto">Escriba el precio y presione Enter. Precio 0 = certificado gratuito.</p>
          </div>
          <FeatureTable
            title="CERTIFICADOS DE LA CAPILLA"
            data={filas}
            columns={columnasCapilla}
            loading={loading && !!capillaId}
            emptyMessage="ELIJA UNA CAPILLA."
          />
        </div>
      ) : (
        <>
          <FeatureSearchFilters
            searchTerm={searchTerm}
            onSearchTermChange={setSearchTerm}
            placeholder="BUSCAR POR CAPILLA..."
            selectFilters={[
              {
                value: filtroTipo,
                onChange: setFiltroTipo,
                placeholder: 'TODOS LOS CERTIFICADOS',
                options: TIPOS_PLANTILLA.map((t) => ({ label: t.label, value: t.value })),
              },
              {
                value: filtroEstado,
                onChange: setFiltroEstado,
                placeholder: 'TODOS LOS ESTADOS',
                options: [{ label: 'ACTIVOS', value: 'ACTIVO' }, { label: 'INACTIVOS', value: 'INACTIVO' }],
              },
            ]}
          />
          <FeatureTable
            title="PRECIOS REGISTRADOS"
            data={generales}
            columns={columnasGeneral}
            loading={loading}
            emptyMessage="NO HAY PRECIOS REGISTRADOS QUE COINCIDAN."
          />
        </>
      )}
      </Transicion>
    </div>
  );
};

import React, { useCallback, useEffect, useState } from 'react';
import { Download, FileSpreadsheet, Landmark, Plus } from 'lucide-react';
import type { Capilla, CuentaContable, MovimientoContable, MovimientoPayload } from '../../domain/types';
import { contabilidadService } from '../../services/contabilidad';
import { institucionService } from '../../services/institucion';
import { mensajeErrorApi } from '../../services/bautismos';
import { useAuth } from '../../hooks/useAuth';
import { useActionAlert } from '../../hooks/useActionAlert';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { MESES, ymd } from '../eventos/calendario';
import { inputCls } from '../partidas/utils';
import { LibroDiario } from './components/LibroDiario';
import { Anticipos, CuentasMensuales, IngresosPorTipo, ResumenAnual } from './components/Informes';
import { MovimientoModal } from './modals/MovimientoModal';
import { descargarCsv, num } from './csv';
import { Transicion } from '../../components/common/Transicion';

type Vista = 'diario' | 'mensual' | 'anual' | 'tipo' | 'anticipos';
const VISTAS: [Vista, string][] = [['diario', 'LIBRO DIARIO'], ['mensual', 'CUENTAS MENSUALES'], ['anual', 'RESUMEN ANUAL'], ['tipo', 'POR TIPO DE EVENTO'], ['anticipos', 'ANTICIPOS']];
const ROLES_ADMIN = ['SUPERADMIN', 'ADMINISTRADOR'];
const ROLES_GOBIERNO = [...ROLES_ADMIN, 'PARROCO', 'RECTOR'];
const filtroCls = 'p-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-[11px] font-bold uppercase';

/**
 * Contabilidad por capilla: libro diario, ingresos/egresos manuales, cuentas mensuales con cierre de mes, resumen anual,
 * ingresos por tipo de evento y anticipos. Solo ergonomía: el backend aplica roles y jurisdicción.
 */
export const ContabilidadFeature: React.FC = () => {
  const { user } = useAuth();
  const rol = user?.role || '';
  const esAdmin = !!user && (user.is_superuser || ROLES_ADMIN.includes(rol));
  const gobierno = !!user && (user.is_superuser || ROLES_GOBIERNO.includes(rol));
  const hoy = new Date();
  const [vista, setVista] = useState<Vista>('diario');
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [capilla, setCapilla] = useState('');
  const [desde, setDesde] = useState(ymd(new Date(hoy.getFullYear(), hoy.getMonth(), 1)));
  const [hasta, setHasta] = useState(ymd(hoy));
  const [anio, setAnio] = useState(hoy.getFullYear());
  const [mes, setMes] = useState(hoy.getMonth() + 1);
  const [cuentas, setCuentas] = useState<CuentaContable[]>([]);
  const [movimientos, setMovimientos] = useState<MovimientoContable[]>([]);
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const [version, setVersion] = useState(0);
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  useEffect(() => {
    const mias = new Set((user?.capillas || []).map((c) => c.id));
    institucionService.getCapillas()
      .then((c) => {
        const visibles = c.filter((x) => x.estado === 'ACTIVA' && (esAdmin || mias.has(x.id))).sort((a, b) => a.nombre.localeCompare(b.nombre));
        setCapillas(visibles);
        if (visibles.length === 1) setCapilla(visibles[0].id);
      })
      .catch(() => setCapillas([]));
    contabilidadService.cuentas().then(setCuentas).catch(() => setCuentas([]));
  }, [user, esAdmin]);

  const cargarDiario = useCallback(() => {
    if (vista !== 'diario') return;
    contabilidadService.movimientos(capilla, desde, hasta)
      .then(setMovimientos)
      .catch((err) => { setMovimientos([]); triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CARGAR EL LIBRO DIARIO'), 3000); })
      .finally(() => setLoading(false));
  }, [vista, capilla, desde, hasta, triggerAlert]);
  useEffect(() => { cargarDiario(); }, [cargarDiario, version]);

  const registrar = async (m: MovimientoPayload) => {
    setGuardando(true);
    setError('');
    try {
      await contabilidadService.registrar(m);
      setModal(false);
      triggerAlert('creado', 'MOVIMIENTO REGISTRADO');
      setVersion((v) => v + 1);
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO REGISTRAR EL MOVIMIENTO'));
    } finally {
      setGuardando(false);
    }
  };

  const anular = async (m: MovimientoContable, motivo: string) => {
    try {
      await contabilidadService.anular(m.id, motivo);
      triggerAlert('eliminado', 'MOVIMIENTO ANULADO');
      setVersion((v) => v + 1);
      return true;
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO ANULAR'), 3000);
      return false;
    }
  };

  const cierre = async (accion: 'cerrar' | 'reabrir') => {
    try {
      await contabilidadService[accion](capilla, anio, mes);
      triggerAlert(accion === 'cerrar' ? 'inactivo' : 'activo', accion === 'cerrar' ? `${MESES[mes - 1]} ${anio} CERRADO` : `${MESES[mes - 1]} ${anio} REABIERTO`);
      setVersion((v) => v + 1);
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO COMPLETAR'), 3000);
    }
  };

  const exportarDiario = () => descargarCsv(`libro_diario_${desde}_${hasta}`, [
    ['FECHA', 'CAPILLA', 'CUENTA', 'DETALLE', 'GLOSA', 'COMPROBANTE', 'INGRESO', 'EGRESO', 'ORIGEN', 'ESTADO'],
    ...movimientos.map((m) => [m.fecha, m.capilla_nombre, `${m.cuenta_codigo} ${m.cuenta_nombre}`, m.detalle, m.glosa, m.nro_comprobante,
      m.tipo === 'INGRESO' ? num(m.monto) : '', m.tipo === 'EGRESO' ? num(m.monto) : '', m.origen, m.estado]),
  ]);

  const porRango = vista === 'diario' || vista === 'tipo';
  const porMes = vista === 'mensual';

  const [exportando, setExportando] = useState(false);
  const exportarExcel = async () => {
    setExportando(true);
    try {
      // Libro diario: el año de "desde"; cuentas mensuales: solo ese mes; si no, el año completo
      await contabilidadService.exportarExcel(capilla, porRango ? Number(desde.slice(0, 4)) : anio, porMes ? mes : undefined);
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO EXPORTAR EL EXCEL'), 3000);
    } finally {
      setExportando(false);
    }
  };
  const anios = Array.from({ length: 6 }, (_, i) => hoy.getFullYear() - i);

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="CONTABILIDAD"
        icon={Landmark}
        description="Libro diario, ingresos y egresos, cuentas mensuales con cierre de mes e informes por capilla."
        action={(
          <button onClick={() => { setError(''); setModal(true); }} disabled={!capillas.length}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold text-sm flex items-center gap-2 cursor-pointer">
            <Plus className="w-4 h-4" /> Registrar movimiento
          </button>
        )}
      />

      <div className="flex flex-wrap items-center gap-2 p-2 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <div className="flex flex-wrap rounded-xl bg-slate-100 dark:bg-slate-800 p-0.5">
          {VISTAS.map(([v, t]) => (
            <button key={v} onClick={() => setVista(v)} className={`px-3 py-1.5 rounded-lg text-[10px] font-black uppercase cursor-pointer transition-all ${vista === v ? 'bg-white dark:bg-slate-900 text-blue-700 dark:text-blue-300 shadow' : 'text-slate-500'}`}>{t}</button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2 ml-auto">
          {porRango && (
            <>
              <input type="date" className={filtroCls} value={desde} onChange={(e) => setDesde(e.target.value)} title="Desde" />
              <input type="date" className={filtroCls} value={hasta} onChange={(e) => setHasta(e.target.value)} title="Hasta" />
            </>
          )}
          {porMes && (
            <select className={filtroCls} value={mes} onChange={(e) => setMes(Number(e.target.value))}>
              {MESES.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
            </select>
          )}
          {(porMes || vista === 'anual') && (
            <select className={filtroCls} value={anio} onChange={(e) => setAnio(Number(e.target.value))}>
              {anios.map((a) => <option key={a} value={a}>{a}</option>)}
            </select>
          )}
          {vista === 'diario' && (
            <button onClick={exportarDiario} className="px-3 py-1.5 rounded-xl text-[11px] font-black text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center gap-1.5 cursor-pointer">
              <Download className="w-4 h-4" /> CSV
            </button>
          )}
          <button onClick={exportarExcel} disabled={!capilla || exportando}
            title={capilla ? 'Libro diario en Excel (una hoja por mes)' : 'Elija una capilla para exportar'}
            className="px-3 py-1.5 rounded-xl text-[11px] font-black text-emerald-700 dark:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-950/40 disabled:opacity-40 flex items-center gap-1.5 cursor-pointer">
            <FileSpreadsheet className="w-4 h-4" /> {exportando ? 'Exportando...' : 'Exportar Excel'}
          </button>
          <div className="min-w-56">
            <SelectBuscador value={capilla} onChange={setCapilla} className={`w-full ${inputCls}`} placeholder="TODAS LAS CAPILLAS"
              opciones={[...(capillas.length > 1 ? [{ value: '', label: 'TODAS LAS CAPILLAS' }] : []), ...capillas.map((c) => ({ value: c.id, label: c.nombre }))]} />
          </div>
        </div>
      </div>

      <Transicion clave={vista}>
      {vista === 'diario' && <LibroDiario movimientos={movimientos} loading={loading} variasCapillas={!capilla} puedeAnular={gobierno} onAnular={anular} />}
      {vista === 'mensual' && <CuentasMensuales capilla={capilla} anio={anio} mes={mes} version={version} puedeCerrar={gobierno} puedeReabrir={esAdmin} onCierre={cierre} />}
      {vista === 'anual' && <ResumenAnual capilla={capilla} anio={anio} version={version} />}
      {vista === 'tipo' && <IngresosPorTipo capilla={capilla} desde={desde} hasta={hasta} version={version} />}
      {vista === 'anticipos' && <Anticipos capilla={capilla} version={version} />}
      </Transicion>

      {modal && <MovimientoModal capillas={capillas} capilla={capilla} cuentas={cuentas} guardando={guardando} error={error} onClose={() => setModal(false)} onSubmit={registrar} />}
    </div>
  );
};

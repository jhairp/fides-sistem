import { apiClient } from './api';
import type {
  CierreMensual, CuentaContable, InformeAnual, InformeMensual, InformePorTipo, MovimientoContable, MovimientoPayload, TipoCuenta,
} from '../domain/types';

const BASE = '/contabilidad';
// Sin capilla: todas las de la jurisdicción del usuario (lo filtra el backend)
const conCapilla = (capilla: string, p: Record<string, string | number | undefined> = {}) => ({ params: { capilla: capilla || undefined, ...p } });

export const contabilidadService = {
  cuentas: async (tipo?: TipoCuenta): Promise<CuentaContable[]> => (await apiClient.get(`${BASE}/cuentas/`, { params: { tipo } })).data,
  movimientos: async (capilla: string, desde: string, hasta: string): Promise<MovimientoContable[]> =>
    (await apiClient.get(`${BASE}/movimientos/`, conCapilla(capilla, { desde, hasta }))).data,
  registrar: async (m: MovimientoPayload): Promise<MovimientoContable> => (await apiClient.post(`${BASE}/movimientos/`, m)).data,
  anular: async (id: string, motivo: string): Promise<MovimientoContable> =>
    (await apiClient.delete(`${BASE}/movimientos/${id}/`, { data: { motivo } })).data,
  mensual: async (capilla: string, anio: number, mes: number): Promise<InformeMensual> =>
    (await apiClient.get(`${BASE}/informes/mensual/`, conCapilla(capilla, { anio, mes }))).data,
  anual: async (capilla: string, anio: number): Promise<InformeAnual> =>
    (await apiClient.get(`${BASE}/informes/anual/`, conCapilla(capilla, { anio }))).data,
  porTipo: async (capilla: string, desde: string, hasta: string): Promise<InformePorTipo> =>
    (await apiClient.get(`${BASE}/informes/por-tipo/`, conCapilla(capilla, { desde, hasta }))).data,
  cerrar: async (capilla: string, anio: number, mes: number): Promise<CierreMensual> =>
    (await apiClient.post(`${BASE}/cierres/cerrar/`, { capilla, anio, mes })).data,
  reabrir: async (capilla: string, anio: number, mes: number): Promise<CierreMensual> =>
    (await apiClient.post(`${BASE}/cierres/reabrir/`, { capilla, anio, mes })).data,
};

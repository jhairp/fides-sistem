import { apiClient } from './api';
import type { EventoLiturgico, EventoPayload, TipoEvento, TipoEventoCapilla } from '../domain/types';

const BASE = '/liturgia/eventos/';

export const eventosService = {
  // Rango en fechas locales YYYY-MM-DD (máx. 100 días)
  listar: async (desde: string, hasta: string, capilla?: string): Promise<EventoLiturgico[]> =>
    (await apiClient.get(BASE, { params: { desde, hasta, capilla: capilla || undefined } })).data,
  crear: async (p: EventoPayload): Promise<EventoLiturgico> => (await apiClient.post(BASE, p)).data,
  editar: async (id: string, p: Partial<EventoPayload>): Promise<EventoLiturgico> =>
    (await apiClient.patch(`${BASE}${id}/`, p)).data,
  cancelar: async (id: string, motivo: string): Promise<EventoLiturgico> =>
    (await apiClient.post(`${BASE}${id}/cancelar/`, { motivo })).data,
};

const TIPOS = '/liturgia/tipos-evento/';
const OFERTAS = '/liturgia/tipos-evento-capilla/';

// Catálogo de tipos de evento y precios por capilla (escritura: solo SUPERADMIN/ADMINISTRADOR, lo valida el backend)
export const tiposEventoService = {
  listar: async (): Promise<TipoEvento[]> => (await apiClient.get(TIPOS)).data,
  guardar: async (t: Partial<TipoEvento>, id?: string): Promise<TipoEvento> =>
    id ? (await apiClient.patch(`${TIPOS}${id}/`, t)).data : (await apiClient.post(TIPOS, t)).data,
  // Baja lógica con DELETE; reactivar con PATCH
  cambiarEstado: async (t: TipoEvento) =>
    t.estado === 'INACTIVO' ? apiClient.patch(`${TIPOS}${t.id}/`, { estado: 'ACTIVO' }) : apiClient.delete(`${TIPOS}${t.id}/`),

  ofertas: async (capilla: string, soloActivas = false): Promise<TipoEventoCapilla[]> =>
    (await apiClient.get(OFERTAS, { params: { capilla, estado: soloActivas ? 'ACTIVO' : undefined } })).data,
  ofrecer: async (capilla: string, tipo_evento: string, precio: string): Promise<TipoEventoCapilla> =>
    (await apiClient.post(OFERTAS, { capilla, tipo_evento, precio })).data,
  editarOferta: async (id: string, datos: Partial<Pick<TipoEventoCapilla, 'precio' | 'duracion_minutos'>>): Promise<TipoEventoCapilla> =>
    (await apiClient.patch(`${OFERTAS}${id}/`, datos)).data,
  cambiarEstadoOferta: async (o: TipoEventoCapilla) =>
    o.estado === 'INACTIVO' ? apiClient.patch(`${OFERTAS}${o.id}/`, { estado: 'ACTIVO' }) : apiClient.delete(`${OFERTAS}${o.id}/`),
};

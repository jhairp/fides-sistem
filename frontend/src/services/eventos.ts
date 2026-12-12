import { apiClient } from './api';
import type { EventoLiturgico, EventoPayload } from '../domain/types';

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

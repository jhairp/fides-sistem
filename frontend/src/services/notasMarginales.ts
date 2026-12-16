import { apiClient } from './api';
import type { NotaMarginal, NotaMarginalPayload } from '../domain/types';
import { sacerdoteUpper, up } from './partidas';

export const notasMarginalesService = {
  /** Una página de notas (?page, ?page_size, ?q). */
  listarNotas: async (params: Record<string, string | number | undefined>): Promise<{ count: number; results: NotaMarginal[] }> =>
    (await apiClient.get('/sacramentos/notas-marginales/', { params })).data,
  /** Notas de la capilla del usuario; filtros opcionales por partida de bautismo o texto. */
  getNotas: async (filtros: { q?: string; partida_bautismo?: string } = {}): Promise<NotaMarginal[]> => {
    const res = await apiClient.get('/sacramentos/notas-marginales/', {
      params: { page_size: 100, q: filtros.q || undefined, partida_bautismo: filtros.partida_bautismo },
    });
    return res.data.results || res.data;
  },
  createNota: async (d: NotaMarginalPayload): Promise<NotaMarginal> => {
    const res = await apiClient.post('/sacramentos/notas-marginales/', {
      ...d,
      descripcion: up(d.descripcion),
      autorizado_por: sacerdoteUpper(d.autorizado_por),
    });
    return res.data;
  },
};

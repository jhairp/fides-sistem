import { apiClient } from './api';
import type { PartidaSimple, PartidaSimplePayload, TipoSacramentoSimple, TitularSimple } from '../domain/types';
import { motivoUpper, nombreUpper, sacerdoteUpper, up } from './partidas';

/** Ruta del API y nombre del titular de cada sacramento simple (primera comunión, confirmación). */
export const CONFIG_SIMPLE: Record<TipoSacramentoSimple, { ruta: string; titular: TitularSimple }> = {
  COMUNION: { ruta: 'comuniones', titular: 'comulgante' },
  CONFIRMACION: { ruta: 'confirmaciones', titular: 'confirmado' },
};

const toPayload = (tipo: TipoSacramentoSimple, d: PartidaSimplePayload) => {
  const { titular, ...resto } = d;
  return {
    ...resto,
    numero_folio: up(d.numero_folio),
    numero_partida: up(d.numero_partida),
    observaciones: up(d.observaciones),
    nota_interna: up(d.nota_interna),
    sacerdote_celebrante: sacerdoteUpper(d.sacerdote_celebrante),
    sacerdote_certificador: sacerdoteUpper(d.sacerdote_certificador),
    [CONFIG_SIMPLE[tipo].titular]: {
      ...titular,
      nombres: up(titular.nombres),
      apellido_paterno: up(titular.apellido_paterno),
      apellido_materno: up(titular.apellido_materno),
      ci: up(titular.ci),
      fecha_nacimiento: titular.fecha_nacimiento || null,
      lugar_nacimiento: up(titular.lugar_nacimiento),
    },
    padre: nombreUpper(d.padre),
    madre: nombreUpper(d.madre),
    padrino: nombreUpper(d.padrino),
    madrina: nombreUpper(d.madrina),
    capilla_bautismo: d.capilla_bautismo || null,
    motivo_edicion: motivoUpper(d.motivo_edicion),
  };
};

export const sacramentosSimplesService = {
  listar: async (tipo: TipoSacramentoSimple, params: Record<string, string | number>): Promise<{ count: number; results: PartidaSimple[] }> =>
    (await apiClient.get(`/sacramentos/${CONFIG_SIMPLE[tipo].ruta}/`, { params })).data,
  crear: async (tipo: TipoSacramentoSimple, data: PartidaSimplePayload): Promise<PartidaSimple> =>
    (await apiClient.post(`/sacramentos/${CONFIG_SIMPLE[tipo].ruta}/`, toPayload(tipo, data))).data,
  actualizar: async (tipo: TipoSacramentoSimple, partidaId: string, data: PartidaSimplePayload): Promise<PartidaSimple> =>
    (await apiClient.put(`/sacramentos/${CONFIG_SIMPLE[tipo].ruta}/${partidaId}/`, toPayload(tipo, data))).data,
};

import { apiClient } from './api';
import type { ContrayenteDatos, MatrimonioPayload, PartidaMatrimonio } from '../domain/types';
import { motivoUpper, nombreUpper, sacerdoteUpper, up } from './partidas';

const contrayenteUpper = (c: ContrayenteDatos): ContrayenteDatos => ({
  nombres: up(c.nombres),
  apellido_paterno: up(c.apellido_paterno),
  apellido_materno: up(c.apellido_materno),
  ci: up(c.ci),
  fecha_nacimiento: c.fecha_nacimiento,
  lugar_nacimiento: up(c.lugar_nacimiento),
});

const toUpperPayload = (d: MatrimonioPayload) => ({
  ...d,
  numero_folio: up(d.numero_folio),
  numero_partida: up(d.numero_partida),
  observaciones: up(d.observaciones),
  nota_interna: up(d.nota_interna),
  sacerdote_celebrante: sacerdoteUpper(d.sacerdote_celebrante),
  sacerdote_certificador: sacerdoteUpper(d.sacerdote_certificador),
  novio: contrayenteUpper(d.novio),
  novia: contrayenteUpper(d.novia),
  padrino: nombreUpper(d.padrino),
  madrina: nombreUpper(d.madrina),
  testigo_1: nombreUpper(d.testigo_1),
  testigo_2: nombreUpper(d.testigo_2),
  reg_civil_oficialia: up(d.reg_civil_oficialia),
  reg_civil_libro: up(d.reg_civil_libro),
  reg_civil_partida: up(d.reg_civil_partida),
  reg_civil_fecha: d.reg_civil_fecha || null,
  reg_civil_lugar: up(d.reg_civil_lugar),
  padre_novio: nombreUpper(d.padre_novio),
  madre_novio: nombreUpper(d.madre_novio),
  padre_novia: nombreUpper(d.padre_novia),
  madre_novia: nombreUpper(d.madre_novia),
  capilla_bautismo_novio: d.capilla_bautismo_novio || null,
  capilla_bautismo_novia: d.capilla_bautismo_novia || null,
  motivo_edicion: motivoUpper(d.motivo_edicion),
});

export const matrimoniosService = {
  /** Una página del listado (paginación y filtros de Búsqueda de Sacramentos en el backend). */
  listarMatrimonios: async (params: Record<string, string | number>): Promise<{ count: number; results: PartidaMatrimonio[] }> =>
    (await apiClient.get('/sacramentos/matrimonios/', { params })).data,
  /** Partidas de la capilla del usuario (búsqueda ?q= en nombres y CI de los contrayentes). */
  getMatrimonios: async (q?: string): Promise<PartidaMatrimonio[]> => {
    const res = await apiClient.get('/sacramentos/matrimonios/', { params: { page_size: 100, q: q || undefined } });
    return res.data.results || res.data;
  },
  createMatrimonio: async (data: MatrimonioPayload): Promise<PartidaMatrimonio> => {
    const res = await apiClient.post('/sacramentos/matrimonios/', toUpperPayload(data));
    return res.data;
  },
  updateMatrimonio: async (partidaId: string, data: MatrimonioPayload): Promise<PartidaMatrimonio> => {
    const res = await apiClient.put(`/sacramentos/matrimonios/${partidaId}/`, toUpperPayload(data));
    return res.data;
  },
};

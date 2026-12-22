import { apiClient } from './api';
import type { CapillaOpcion, ImpresionCertificado, PrecioCertificadoVigente, LibroSacramental, MotivoEdicion, Persona, PersonaNombre, SacerdoteRef } from '../domain/types';

export const up = (v?: string | null) => (v ? v.trim().toUpperCase() : '');

export const nombreUpper = (p?: PersonaNombre | null): PersonaNombre | null =>
  p && p.nombres.trim()
    ? { nombres: up(p.nombres), apellido_paterno: up(p.apellido_paterno), apellido_materno: up(p.apellido_materno) }
    : null;

export const sacerdoteUpper = (ref?: SacerdoteRef | null): SacerdoteRef | null => {
  if (!ref) return null;
  if ('id' in ref) return { id: ref.id };
  const n = nombreUpper(ref.nueva);
  return n ? { nueva: n } : null;
};

export const motivoUpper = (m?: MotivoEdicion | null): MotivoEdicion | null =>
  m ? { tipo: m.tipo, detalle: up(m.detalle) } : null;

export type TipoLibro = 'BAUTISMO' | 'MATRIMONIO' | 'COMUNION' | 'CONFIRMACION';
export type NuevoLibro = { capilla: string; numero_libro: string; fecha_apertura: string };

/** Operaciones comunes a las partidas escritas por casos de uso (ruta: 'bautismos' | 'matrimonios'). */
export const partidasService = {
  getLibros: async (tipo: TipoLibro): Promise<LibroSacramental[]> => {
    const res = await apiClient.get('/sacramentos/libros/', { params: { tipo_sacramento: tipo, all: 'true' } });
    return res.data.results || res.data;
  },
  createLibro: async (tipo: TipoLibro, data: NuevoLibro): Promise<LibroSacramental> => {
    const res = await apiClient.post('/sacramentos/libros/', { ...data, numero_libro: up(data.numero_libro), tipo_sacramento: tipo });
    return res.data;
  },
  getSacerdotes: async (): Promise<Persona[]> => {
    // La API entrega 100 por página como máximo y hay más sacerdotes que eso
    const pagina = async (page: number) =>
      (await apiClient.get('/sacramentos/personas/', { params: { tipo_persona: 'SACERDOTE', page, page_size: 100 } })).data;
    const primera = await pagina(1);
    if (!primera.results) return primera;
    const paginas = Math.ceil(primera.count / 100);
    const resto = await Promise.all(Array.from({ length: Math.max(paginas - 1, 0) }, (_, i) => pagina(i + 2)));
    return [primera, ...resto].flatMap((p) => p.results);
  },
  anular: async (ruta: string, partidaId: string, motivo: string): Promise<void> => {
    await apiClient.post(`/sacramentos/${ruta}/${partidaId}/anular/`, { motivo: motivo.trim().toUpperCase() });
  },
  reactivar: async (ruta: string, partidaId: string, motivo: string): Promise<void> => {
    await apiClient.post(`/sacramentos/${ruta}/${partidaId}/reactivar/`, { motivo: motivo.trim().toUpperCase() });
  },
  /** PDF del certificado (cuerpo para la hoja membretada, con la plantilla de la capilla). */
  obtenerCertificado: async (ruta: string, partidaId: string): Promise<Blob> => {
    const res = await apiClient.get(`/sacramentos/${ruta}/${partidaId}/certificado/`, { responseType: 'blob' });
    return res.data;
  },
  getImpresiones: async (ruta: string, partidaId: string): Promise<ImpresionCertificado[]> =>
    (await apiClient.get(`/sacramentos/${ruta}/${partidaId}/impresiones/`)).data,
  /** Precio vigente del certificado en la capilla de la partida. */
  getPrecioCertificado: async (ruta: string, partidaId: string): Promise<PrecioCertificadoVigente> =>
    (await apiClient.get(`/sacramentos/${ruta}/${partidaId}/precio-certificado/`)).data,
  /**
   * Registra la impresión con el Nº del papel membretado (el backend rechaza números repetidos) y el Nº de recibo;
   * el backend registra el ingreso en contabilidad y la impresión en la auditoría.
   */
  registrarImpresion: async (ruta: string, partidaId: string, numeroPapel: string, numeroRecibo: string): Promise<ImpresionCertificado> =>
    (await apiClient.post(`/sacramentos/${ruta}/${partidaId}/impresiones/`, {
      numero_papel: numeroPapel.trim().toUpperCase(), numero_recibo: numeroRecibo.trim().toUpperCase(),
    })).data,
  /** Lugar de bautismo: todas las capillas activas (de cualquier parroquia). */
  getCapillasBautismo: async (): Promise<CapillaOpcion[]> =>
    (await apiClient.get('/sacramentos/capillas/opciones_bautismo/')).data,
  /** Crea una capilla solo con el nombre (o devuelve la existente con ese nombre). */
  crearCapillaRapida: async (nombre: string): Promise<CapillaOpcion> =>
    (await apiClient.post('/sacramentos/capillas/registro_rapido/', { nombre: up(nombre) })).data,
};

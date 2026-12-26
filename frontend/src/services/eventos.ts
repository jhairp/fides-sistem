import { apiClient } from './api';
import type {
  AvisosSacerdote, BloqueoCalendario, DestinoIntercambio, Disponibilidad, EventoAsignado, EventoLiturgico, PagoPayload, PagoReserva, Reserva, ReservaPayload, EventoPayload, HorarioAtencion, HorarioMisa, TipoEvento, TipoEventoCapilla,
} from '../domain/types';

const BASE = '/liturgia/eventos/';

export const eventosService = {
  // Rango en fechas locales YYYY-MM-DD (máx. 100 días)
  listar: async (desde: string, hasta: string, capilla?: string): Promise<EventoLiturgico[]> =>
    (await apiClient.get(BASE, { params: { desde, hasta, capilla: capilla || undefined } })).data,
  /** Los que celebra el sacerdote de la cuenta */
  asignados: async (desde: string, hasta: string): Promise<EventoAsignado[]> =>
    (await apiClient.get('/liturgia/eventos-asignados/', { params: { desde, hasta } })).data,
  destinosIntercambio: async (evento: string): Promise<DestinoIntercambio[]> =>
    (await apiClient.get(`/liturgia/eventos-asignados/${evento}/sacerdotes/`)).data,
  pedirIntercambio: async (evento: string, sacerdote: string, mensaje: string): Promise<void> => {
    await apiClient.post(`/liturgia/eventos-asignados/${evento}/intercambiar/`, { sacerdote, mensaje });
  },
  /** Lo que muestra la campana del sacerdote */
  intercambios: async (): Promise<AvisosSacerdote> =>
    (await apiClient.get('/liturgia/intercambios/')).data,
  responderIntercambio: async (id: string, accion: 'aceptar' | 'rechazar' | 'retirar'): Promise<void> => {
    await apiClient.post(`/liturgia/intercambios/${id}/${accion}/`);
  },
  intercambiosVistos: async (): Promise<void> => { await apiClient.post('/liturgia/intercambios/vistos/'); },
  eventosVistos: async (eventos: string[]): Promise<void> => { await apiClient.post('/liturgia/intercambios/eventos-vistos/', { eventos }); },
  crear: async (p: EventoPayload): Promise<EventoLiturgico> => (await apiClient.post(BASE, p)).data,
  editar: async (id: string, p: Partial<EventoPayload>): Promise<EventoLiturgico> =>
    (await apiClient.patch(`${BASE}${id}/`, p)).data,
  cancelar: async (id: string, motivo: string): Promise<EventoLiturgico> =>
    (await apiClient.post(`${BASE}${id}/cancelar/`, { motivo })).data,
};

const TIPOS = '/liturgia/tipos-evento/';
const OFERTAS = '/liturgia/tipos-evento-capilla/';

// Catálogo general: solo SUPERADMIN/ADMINISTRADOR. Tipos y precios de una capilla: también su PARROCO o RECTOR (lo valida el backend)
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
  /** Tipo nuevo que solo ofrece esa capilla */
  crearEnCapilla: async (capilla: string, t: Partial<TipoEvento>): Promise<TipoEventoCapilla> =>
    (await apiClient.post(`${OFERTAS}nuevo-tipo/`, { ...t, capilla })).data,
  /** Cambia un tipo propio de la capilla (`tipo_propio`) */
  editarTipoPropio: async (oferta: string, t: Partial<TipoEvento>): Promise<TipoEventoCapilla> =>
    (await apiClient.patch(`${OFERTAS}${oferta}/tipo/`, t)).data,
  cambiarEstadoOferta: async (o: TipoEventoCapilla) =>
    o.estado === 'INACTIVO' ? apiClient.patch(`${OFERTAS}${o.id}/`, { estado: 'ACTIVO' }) : apiClient.delete(`${OFERTAS}${o.id}/`),
};

const ATENCION = '/liturgia/horarios-atencion/';
const MISAS = '/liturgia/horarios-misa/';
const BLOQUEOS = '/liturgia/bloqueos/';

// Horarios, grilla de misas y bloqueos (escritura: administración y párroco/rector en sus capillas, lo valida el backend)
export const horariosService = {
  atencion: async (capilla: string): Promise<HorarioAtencion[]> => (await apiClient.get(ATENCION, { params: { capilla } })).data,
  guardarAtencion: async (h: Partial<HorarioAtencion>, id?: string): Promise<HorarioAtencion> =>
    (id ? await apiClient.patch(`${ATENCION}${id}/`, h) : await apiClient.post(ATENCION, h)).data,
  cambiarEstadoAtencion: async (h: HorarioAtencion) =>
    h.estado === 'INACTIVO' ? apiClient.patch(`${ATENCION}${h.id}/`, { estado: 'ACTIVO' }) : apiClient.delete(`${ATENCION}${h.id}/`),

  misas: async (capilla: string): Promise<HorarioMisa[]> => (await apiClient.get(MISAS, { params: { capilla } })).data,
  guardarMisa: async (m: Partial<HorarioMisa>, id?: string): Promise<HorarioMisa> =>
    (id ? await apiClient.patch(`${MISAS}${id}/`, m) : await apiClient.post(MISAS, m)).data,
  cambiarEstadoMisa: async (m: HorarioMisa) =>
    m.estado === 'INACTIVO' ? apiClient.patch(`${MISAS}${m.id}/`, { estado: 'ACTIVO' }) : apiClient.delete(`${MISAS}${m.id}/`),

  // Rango en fechas locales YYYY-MM-DD; con capilla incluye los de toda la parroquia
  bloqueos: async (desde: string, hasta: string, capilla?: string, estado = 'ACTIVO'): Promise<BloqueoCalendario[]> =>
    (await apiClient.get(BLOQUEOS, { params: { desde, hasta, capilla: capilla || undefined, estado: estado || undefined } })).data,
  guardarBloqueo: async (b: Partial<BloqueoCalendario>, id?: string): Promise<BloqueoCalendario> =>
    (id ? await apiClient.patch(`${BLOQUEOS}${id}/`, b) : await apiClient.post(BLOQUEOS, b)).data,
  anularBloqueo: async (id: string) => apiClient.delete(`${BLOQUEOS}${id}/`),

  // Libres, misas fijas, descansos y bloqueos de una capilla (desde/hasta YYYY-MM-DD, máx. 31 días)
  disponibilidad: async (capilla: string, desde: string, hasta: string): Promise<Disponibilidad> =>
    (await apiClient.get('/liturgia/disponibilidad/', { params: { capilla, desde, hasta } })).data,
};

const RESERVAS = '/liturgia/reservas/';

// Reservas (intenciones/solicitudes) y pagos: método QR o EFECTIVO obligatorio; anular pagos es de gobierno
export const reservasService = {
  listar: async (params: { evento?: string; estado?: string; capilla?: string; desde?: string }): Promise<Reserva[]> =>
    (await apiClient.get(RESERVAS, { params })).data,
  crear: async (p: ReservaPayload): Promise<Reserva> => (await apiClient.post(RESERVAS, p)).data,
  cancelar: async (id: string, motivo = ''): Promise<Reserva> => (await apiClient.delete(`${RESERVAS}${id}/`, { data: { motivo } })).data,
  pagos: async (id: string): Promise<PagoReserva[]> => (await apiClient.get(`${RESERVAS}${id}/pagos/`)).data,
  pagar: async (id: string, p: PagoPayload): Promise<{ pago: PagoReserva; reserva: Reserva }> =>
    (await apiClient.post(`${RESERVAS}${id}/pagos/`, p)).data,
  anularPago: async (pagoId: string, motivo: string) => (await apiClient.post(`/liturgia/pagos/${pagoId}/anular/`, { motivo })).data,
};

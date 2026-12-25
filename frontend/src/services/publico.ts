import { apiClient } from './api';
import type { CapillaPublica, RegistroFeligresPayload, SemanaPublica } from '../domain/types';
import type { SolicitudPublica } from '../features/calendarioPublico/modals/ReservaPublicaModal';

const BASE = '/liturgia/publico/capillas/';

// Calendario público: se consulta sin sesión (solo lectura); reservar exige cuenta de feligrés
export const publicoService = {
  capillas: async (): Promise<CapillaPublica[]> => (await apiClient.get(BASE)).data,
  semana: async (capilla: string, desde: string, hasta: string): Promise<SemanaPublica> =>
    (await apiClient.get(`${BASE}${capilla}/semana/`, { params: { desde, hasta } })).data,
  /** Solicitud del feligrés (el backend la marca WEB, o WHATSAPP si se envía por WhatsApp) */
  solicitar: async ({ origen, ...s }: SolicitudPublica): Promise<void> => {
    await apiClient.post('/liturgia/reservas/', { ...s, origen: origen === 'WHATSAPP' ? 'WHATSAPP' : undefined });
  },
  registrarse: async (d: RegistroFeligresPayload): Promise<void> => {
    await apiClient.post('/auth/registro/', d);
  },
};

/** Espacio elegido antes de iniciar sesión: se retoma al volver al calendario */
export interface ReservaPendiente {
  capilla: string;
  inicio: string;
  tipo_evento_capilla?: string;
  evento?: string;
}
const CLAVE = 'reserva_pendiente';
export const guardarPendiente = (p: ReservaPendiente) => sessionStorage.setItem(CLAVE, JSON.stringify(p));
export const verPendiente = (): ReservaPendiente | null => JSON.parse(sessionStorage.getItem(CLAVE) || 'null');
export const tomarPendiente = (): ReservaPendiente | null => {
  const p = verPendiente();
  sessionStorage.removeItem(CLAVE);
  return p;
};

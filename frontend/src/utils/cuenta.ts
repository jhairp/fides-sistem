import type { UserRole } from './navigationConfig';
import { nombrePropio } from './texto';

export const NOMBRE_ROL: Record<UserRole, string> = {
  SUPERADMIN: 'Superadministrador',
  ADMINISTRADOR: 'Administrador',
  PARROCO: 'Párroco',
  RECTOR: 'Rector',
  SACERDOTE: 'Sacerdote',
  SECRETARIO: 'Secretario',
  FELIGRES: 'Feligrés',
};

/** Capillas para mostrar en pantalla. Solo informativo: la jurisdicción la aplica el backend. */
export const capillasVisibles = (role: UserRole, capillas?: { nombre: string }[]): string[] => {
  if (role === 'FELIGRES') return [];
  if (capillas?.length) return capillas.map((c) => nombrePropio(c.nombre));
  return [role === 'SUPERADMIN' || role === 'ADMINISTRADOR' ? 'Todas las capillas' : 'Sin capilla asignada'];
};

/** Enlazar sacerdotes propios de una parroquia (solo ergonomía: el backend lo valida). */
export const puedeEnlazarPropios = (user?: { is_superuser?: boolean; role?: string } | null): boolean =>
  !!user && (!!user.is_superuser || ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO'].includes(user.role || ''));

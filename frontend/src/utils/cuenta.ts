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

/** Capillas (o la parroquia, si es sacerdote) para mostrar en pantalla. Solo informativo: la jurisdicción la aplica el backend. */
export const capillasVisibles = (
  role: UserRole, user?: { capillas?: { nombre: string }[]; parroquia?: { nombre: string } | null } | null,
): string[] => {
  if (role === 'FELIGRES') return [];
  if (role === 'SACERDOTE') return [user?.parroquia ? nombrePropio(user.parroquia.nombre) : 'Sin parroquia asignada'];
  const capillas = user?.capillas;
  if (capillas?.length) return capillas.map((c) => nombrePropio(c.nombre));
  return [role === 'SUPERADMIN' || role === 'ADMINISTRADOR' ? 'Todas las capillas' : 'Sin capilla asignada'];
};

/** Enlazar sacerdotes propios de una parroquia (solo ergonomía: el backend lo valida). */
export const puedeEnlazarPropios = (user?: { is_superuser?: boolean; role?: string } | null): boolean =>
  !!user && (!!user.is_superuser || ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO'].includes(user.role || ''));

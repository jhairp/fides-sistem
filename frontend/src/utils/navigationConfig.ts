import type { LucideIcon } from 'lucide-react';
import {
  House,
  Clock,
  Contact,
  Search,
  Droplet,
  Heart,
  FileText,
  ScanLine,
  Building2,
  Church,
  BookMarked,
  Users,
  ShieldCheck,
  Calendar,
  CalendarCheck,
  UserRound,
  ClipboardList,
  Tags,
  Landmark,
  CalendarDays,
  Ticket,
  Wine,
  Flame,
  FileCog,
  Receipt
} from 'lucide-react';

export type UserRole =
  | 'SUPERADMIN'
  | 'ADMINISTRADOR'
  | 'PARROCO'
  | 'RECTOR'
  | 'SACERDOTE'
  | 'SECRETARIO'
  | 'FELIGRES';

export interface NavItem {
  id: string;
  path: string;
  label: string;
  icon: LucideIcon;
  roles: UserRole[];
}

export interface NavSection {
  /** Sin rótulo, las opciones van sueltas en el menú. */
  label?: string;
  /** Con ícono, el grupo es plegable. */
  icon?: LucideIcon;
  items: NavItem[];
}

// Grupos canónicos de roles
const ALL_STAFF: UserRole[] = [
  'SUPERADMIN',
  'ADMINISTRADOR',
  'PARROCO',
  'RECTOR',
  'SACERDOTE',
  'SECRETARIO'
];

// Información interna de una capilla (agenda, reservas). El sacerdote pertenece a la parroquia y no la ve.
const CAPILLA_STAFF: UserRole[] = ALL_STAFF.filter((r) => r !== 'SACERDOTE');

const CLERGY_AND_ADMIN: UserRole[] = [
  'SUPERADMIN',
  'ADMINISTRADOR',
  'PARROCO',
  'RECTOR',
  'SACERDOTE'
];

const USER_MANAGERS: UserRole[] = [
  'SUPERADMIN',
  'ADMINISTRADOR',
  'PARROCO',
  'RECTOR'
];

export const NAV_SECTIONS: NavSection[] = [
  {
    items: [
      {
        id: 'dashboard',
        path: '/dashboard',
        label: 'Inicio',
        icon: House,
        roles: ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR']
      },
      {
        id: 'busqueda-sacramentos',
        path: '/busqueda-sacramentos',
        label: 'Buscar partidas',
        icon: Search,
        roles: ALL_STAFF
      },
      {
        id: 'personas',
        path: '/personas',
        label: 'Personas',
        icon: Contact,
        roles: ALL_STAFF
      },
      {
        id: 'sacerdotes',
        path: '/sacerdotes',
        label: 'Sacerdotes',
        icon: UserRound,
        roles: ALL_STAFF
      }
    ]
  },
  {
    label: 'Sacramentos',
    items: [
      {
        id: 'bautismos',
        path: '/bautismos',
        label: 'Bautismos',
        icon: Droplet,
        roles: ALL_STAFF
      },
      {
        id: 'comuniones',
        path: '/comuniones',
        label: 'Primera comunión',
        icon: Wine,
        roles: ALL_STAFF
      },
      {
        id: 'confirmaciones',
        path: '/confirmaciones',
        label: 'Confirmación',
        icon: Flame,
        roles: ALL_STAFF
      },
      {
        id: 'matrimonios',
        path: '/matrimonios',
        label: 'Matrimonios',
        icon: Heart,
        roles: ALL_STAFF
      },
      {
        id: 'notas',
        path: '/notas',
        label: 'Notas marginales',
        icon: FileText,
        roles: ALL_STAFF
      }
    ]
  },
  {
    label: 'Agenda',
    icon: CalendarDays,
    items: [
      {
        id: 'eventos-asignados',
        path: '/eventos-asignados',
        label: 'Eventos asignados',
        icon: CalendarCheck,
        roles: ['PARROCO', 'RECTOR', 'SACERDOTE']
      },
      {
        id: 'eventos',
        path: '/eventos',
        label: 'Eventos y misas',
        icon: Calendar,
        roles: CAPILLA_STAFF
      },
      {
        id: 'calendario',
        path: '/calendario',
        label: 'Capillas y misas',
        icon: CalendarDays,
        roles: [...ALL_STAFF, 'FELIGRES']
      },
      {
        id: 'mis-reservas',
        path: '/mis-reservas',
        label: 'Mis reservas',
        icon: Ticket,
        roles: ['FELIGRES']
      },
      {
        id: 'horarios',
        path: '/horarios',
        label: 'Horarios y bloqueos',
        icon: Clock,
        roles: ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR']
      },
      {
        id: 'tipos-evento',
        path: '/tipos-evento',
        label: 'Tipos de evento',
        icon: Tags,
        roles: ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR']
      }
    ]
  },
  {
    items: [
      {
        id: 'contabilidad',
        path: '/contabilidad',
        label: 'Contabilidad',
        icon: Landmark,
        roles: ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR', 'SECRETARIO']
      }
    ]
  },
  {
    label: 'Archivo',
    icon: BookMarked,
    items: [
      {
        id: 'libros',
        path: '/libros',
        label: 'Libros',
        icon: BookMarked,
        roles: ALL_STAFF
      },
      {
        id: 'capillas',
        path: '/capillas',
        label: 'Capillas',
        icon: Building2,
        roles: ALL_STAFF
      },
      {
        id: 'parroquias',
        path: '/parroquias',
        label: 'Parroquias',
        icon: Church,
        roles: ALL_STAFF
      },
      {
        id: 'ocr',
        path: '/ocr',
        label: 'Leer acta con foto',
        icon: ScanLine,
        roles: CLERGY_AND_ADMIN
      },
      {
        id: 'plantillas-certificado',
        path: '/plantillas-certificado',
        label: 'Plantillas de certificado',
        icon: FileCog,
        roles: ALL_STAFF
      },
      {
        id: 'precios-certificado',
        path: '/precios-certificado',
        label: 'Precios de certificados',
        icon: Receipt,
        roles: ALL_STAFF
      }
    ]
  },
  {
    label: 'Administración',
    icon: Users,
    items: [
      {
        id: 'usuarios',
        path: '/usuarios',
        label: 'Usuarios',
        icon: Users,
        roles: USER_MANAGERS
      },
      {
        id: 'roles',
        path: '/roles',
        label: 'Roles y permisos',
        icon: ShieldCheck,
        roles: ['SUPERADMIN']
      },
      {
        id: 'auditoria',
        path: '/auditoria',
        label: 'Auditoría',
        icon: ClipboardList,
        roles: ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR']
      }
    ]
  }
];

// Mapeo plano para resolución inmediata de permisos por ruta o identificador
export const ROUTE_ROLES_MAP: Record<string, UserRole[]> = (() => {
  const map: Record<string, UserRole[]> = {};
  for (const section of NAV_SECTIONS) {
    for (const item of section.items) {
      map[item.path] = item.roles;
      map[item.id] = item.roles;
    }
  }
  return map;
})();

export const getRouteRoles = (pathOrId: string): UserRole[] => {
  return ROUTE_ROLES_MAP[pathOrId] ?? [];
};

export const getDefaultPathForRole = (role?: string): string => {
  if (role === 'SECRETARIO' || role === 'SACERDOTE') {
    return '/busqueda-sacramentos';
  }
  // El feligrés no tiene dashboard: entra directo al calendario
  if (role === 'FELIGRES') {
    return '/calendario';
  }
  return '/dashboard';
};

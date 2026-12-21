import type { LucideIcon } from 'lucide-react';
import {
  LayoutDashboard,
  Clock,
  Contact,
  BookOpenCheck,
  BookOpen,
  Heart,
  FileText,
  ScanLine,
  Building2,
  Church,
  BookMarked,
  Users,
  ShieldCheck,
  Calendar,
  ClipboardList,
  Tags,
  Landmark,
  CalendarDays,
  Ticket,
  BookHeart,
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
  label: string;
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
    label: 'SACRAMENTOS',
    items: [
      {
        id: 'dashboard',
        path: '/dashboard',
        label: 'Dashboard',
        icon: LayoutDashboard,
        roles: ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR', 'SACERDOTE']
      },
      {
        id: 'personas',
        path: '/personas',
        label: 'Personas',
        icon: Contact,
        roles: ALL_STAFF
      },
      {
        id: 'busqueda-sacramentos',
        path: '/busqueda-sacramentos',
        label: 'Búsqueda Sacramentos',
        icon: BookOpenCheck,
        roles: ALL_STAFF
      },
      {
        id: 'bautismos',
        path: '/bautismos',
        label: 'Bautismos',
        icon: BookOpen,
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
        id: 'comuniones',
        path: '/comuniones',
        label: 'Primera Comunión',
        icon: BookHeart,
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
        id: 'notas',
        path: '/notas',
        label: 'Notas Marginales',
        icon: FileText,
        roles: ALL_STAFF
      }
    ]
  },
  {
    label: 'HERRAMIENTAS',
    items: [
      {
        id: 'ocr',
        path: '/ocr',
        label: 'OCR (IA)',
        icon: ScanLine,
        roles: CLERGY_AND_ADMIN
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
        roles: ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO']
      },
      {
        id: 'plantillas-certificado',
        path: '/plantillas-certificado',
        label: 'Plantillas de Certificado',
        icon: FileCog,
        roles: ALL_STAFF
      },
      {
        id: 'precios-certificado',
        path: '/precios-certificado',
        label: 'Precios de Certificados',
        icon: Receipt,
        roles: ALL_STAFF
      },
      {
        id: 'libros',
        path: '/libros',
        label: 'Libros',
        icon: BookMarked,
        roles: ALL_STAFF
      },
      {
        id: 'eventos',
        path: '/eventos',
        label: 'Eventos y Misas',
        icon: Calendar,
        roles: ALL_STAFF
      },
      {
        id: 'calendario',
        path: '/calendario',
        label: 'Horarios de Misas',
        icon: CalendarDays,
        roles: [...ALL_STAFF, 'FELIGRES']
      },
      {
        id: 'mis-reservas',
        path: '/mis-reservas',
        label: 'Mis Reservas',
        icon: Ticket,
        roles: ['FELIGRES']
      },
      {
        id: 'tipos-evento',
        path: '/tipos-evento',
        label: 'Tipos de Evento',
        icon: Tags,
        roles: ['SUPERADMIN', 'ADMINISTRADOR']
      },
      {
        id: 'horarios',
        path: '/horarios',
        label: 'Horarios y Bloqueos',
        icon: Clock,
        roles: ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR']
      },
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
    label: 'ADMINISTRACIÓN',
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
        label: 'Roles y Permisos',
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
  if (role === 'SECRETARIO') {
    return '/busqueda-sacramentos';
  }
  // El feligrés no tiene dashboard: entra directo al calendario
  if (role === 'FELIGRES') {
    return '/calendario';
  }
  return '/dashboard';
};

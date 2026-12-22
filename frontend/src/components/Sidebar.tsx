import React, { useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { ChevronDown, LogOut, Moon, Sun, X } from 'lucide-react';

import { useAuth } from '../hooks/useAuth';
import { useTheme } from '../hooks/useTheme';
import { NAV_SECTIONS, type NavItem, type UserRole } from '../utils/navigationConfig';
import { capillasVisibles, NOMBRE_ROL } from '../utils/cuenta';
import { nombrePropio } from '../utils/texto';
import { Logo } from './common/Logo';
import { UserProfileModal } from './UserProfileModal';

interface SidebarProps {
  isMobileMenuOpen: boolean;
  setIsMobileMenuOpen: (open: boolean) => void;
}

const filaCls = 'w-full min-h-10 lg:min-h-9 px-3 flex items-center gap-2.5 rounded-lg text-base font-medium text-left transition-colors cursor-pointer';
const reposoCls = 'text-texto dark:text-slate-300 hover:bg-azul-suave dark:hover:bg-slate-800';
const botonPieCls = 'w-11 h-11 grid place-items-center rounded-lg text-texto dark:text-slate-200 hover:bg-azul-suave dark:hover:bg-slate-800 transition-colors cursor-pointer';

export const Sidebar: React.FC<SidebarProps> = ({ isMobileMenuOpen, setIsMobileMenuOpen }) => {
  const { pathname } = useLocation();
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [perfilAbierto, setPerfilAbierto] = useState(false);
  // Solo guarda los grupos que la persona abrió o cerró; el de la página actual se abre solo
  const [abiertos, setAbiertos] = useState<Record<string, boolean>>({});

  const role = (user?.role || 'FELIGRES') as UserRole;
  const secciones = NAV_SECTIONS
    .map((seccion) => ({ ...seccion, items: seccion.items.filter((item) => item.roles.includes(role)) }))
    .filter((seccion) => seccion.items.length > 0);

  const capillas = capillasVisibles(role, user?.capillas);

  const enlace = ({ id, path, label, icon: Icono }: NavItem, dentroDeGrupo = false) => (
    <NavLink
      key={id}
      to={path}
      onClick={() => setIsMobileMenuOpen(false)}
      className={({ isActive }) => `${filaCls} ${dentroDeGrupo ? 'pl-10' : ''} ${isActive ? 'bg-azul text-white' : reposoCls}`}
    >
      {!dentroDeGrupo && <Icono className="w-4.5 h-4.5 shrink-0" />}
      <span className="min-w-0">{label}</span>
    </NavLink>
  );

  const contenido = (
    <div className="flex flex-col min-h-full px-3 py-4">
      <div className="lg:hidden flex items-center gap-2 -mt-2">
        <button
          onClick={() => setIsMobileMenuOpen(false)}
          aria-label="Cerrar menú"
          className="w-10 h-10 -ml-1 grid place-items-center rounded-lg text-azul dark:text-slate-100 hover:bg-azul-suave dark:hover:bg-slate-800 cursor-pointer"
        >
          <X className="w-6 h-6" />
        </button>
        <Link to="/" onClick={() => setIsMobileMenuOpen(false)} aria-label="Confé, ir al inicio" className="py-1 rounded-lg">
          <Logo alt="" className="w-24 -mt-1" />
        </Link>
      </div>

      {capillas.length > 0 && (
        <ul className="lg:hidden mt-4 px-2.5 text-sm text-gris dark:text-slate-400">
          {capillas.slice(0, 3).map((nombre) => <li key={nombre}>{nombre}</li>)}
          {capillas.length > 3 && <li title={capillas.slice(3).join(', ')}>y {capillas.length - 3} más</li>}
        </ul>
      )}

      <nav aria-label="Principal" className="mt-4 pt-4 border-t border-linea dark:border-slate-800 lg:mt-0 lg:pt-0 lg:border-t-0 space-y-0.5">
        {secciones.map(({ label, icon: IconoGrupo, items }, i) => {
          if (!label) return <div key={i} className="space-y-0.5">{items.map((item) => enlace(item))}</div>;
          // Un grupo sin ícono no se pliega; el feligrés solo tiene dos opciones y las ve siempre
          if (!IconoGrupo || role === 'FELIGRES') {
            return (
              <div key={label} className="space-y-0.5 py-3">
                <p className="px-3 pb-1 text-sm text-gris dark:text-slate-400">{label}</p>
                {items.map((item) => enlace(item))}
              </div>
            );
          }
          const abierto = abiertos[label] ?? items.some((item) => item.path === pathname);
          return (
            <div key={label} className="space-y-0.5">
              <button
                onClick={() => setAbiertos((a) => ({ ...a, [label]: !abierto }))}
                aria-expanded={abierto}
                className={`${filaCls} ${reposoCls}`}
              >
                <IconoGrupo className="w-4.5 h-4.5 shrink-0" />
                <span className="flex-1">{label}</span>
                <ChevronDown className={`w-4 h-4 transition-transform ${abierto ? 'rotate-180' : ''}`} />
              </button>
              {abierto && items.map((item) => enlace(item, true))}
            </div>
          );
        })}
      </nav>

      {/* En escritorio, la cuenta está en la barra superior */}
      <div className="lg:hidden mt-auto pt-6">
        <div className="pt-3 border-t border-linea dark:border-slate-800">
          <button onClick={() => setPerfilAbierto(true)} title="Ver mi perfil" className={`${filaCls} ${reposoCls} py-1.5 px-2.5`}>
            <span className="min-w-0 leading-tight">
              <span className="block font-semibold truncate">{nombrePropio(user?.persona?.nombre_completo) || user?.username}</span>
              <span className="block text-sm text-gris dark:text-slate-400">{NOMBRE_ROL[role] ?? role}</span>
            </span>
          </button>
          <div className="mt-1 flex items-center gap-1">
            <button
              onClick={toggleTheme}
              className={botonPieCls}
              title={`Cambiar a modo ${theme === 'light' ? 'oscuro' : 'claro'}`}
              aria-label={`Cambiar a modo ${theme === 'light' ? 'oscuro' : 'claro'}`}
            >
              {theme === 'light' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
            </button>
            {/* Cerrar sesión: visible siempre que haya sesión, para todos los roles */}
            <button onClick={logout} className={`${botonPieCls} ml-auto`} title="Cerrar sesión" aria-label="Cerrar sesión">
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block w-56 shrink-0 sticky top-15 h-[calc(100vh-3.75rem)] overflow-y-auto bg-menu dark:bg-slate-900">
        {contenido}
      </aside>

      {isMobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-950/50" onClick={() => setIsMobileMenuOpen(false)} />
          <div className="relative w-72 max-w-[85vw] h-full overflow-y-auto bg-menu dark:bg-slate-900 shadow-xl">
            {contenido}
          </div>
        </div>
      )}

      <UserProfileModal isOpen={perfilAbierto} onClose={() => setPerfilAbierto(false)} />
    </>
  );
};

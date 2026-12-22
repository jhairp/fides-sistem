import React, { useState } from 'react';
import { LogOut, Menu, Moon, Sun, X } from 'lucide-react';

import { useAuth } from '../hooks/useAuth';
import { useTheme } from '../hooks/useTheme';
import { capillasVisibles, NOMBRE_ROL } from '../utils/cuenta';
import type { UserRole } from '../utils/navigationConfig';
import { nombrePropio } from '../utils/texto';
import { Logo } from './common/Logo';
import { NotificationCenter } from './NotificationCenter';
import { UserProfileModal } from './UserProfileModal';

interface NavbarProps {
  isMobileMenuOpen: boolean;
  setIsMobileMenuOpen: (open: boolean) => void;
}

const botonCls = 'w-10 h-10 place-items-center rounded-lg text-texto dark:text-slate-200 hover:bg-cielo dark:hover:bg-slate-800 transition-colors cursor-pointer';

/** Barra superior. En escritorio lleva la capilla y la cuenta; en teléfono, esas opciones van dentro del menú. */
export const Navbar: React.FC<NavbarProps> = ({ isMobileMenuOpen, setIsMobileMenuOpen }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [perfilAbierto, setPerfilAbierto] = useState(false);

  const role = (user?.role || 'FELIGRES') as UserRole;
  const capillas = capillasVisibles(role, user?.capillas);
  const nombre = nombrePropio(user?.persona?.nombre_completo) || user?.username || '';
  const textoTema = `Cambiar a modo ${theme === 'light' ? 'oscuro' : 'claro'}`;

  return (
    <>
      <header className="sticky top-0 z-30 h-15 flex items-center gap-4 px-4 lg:px-6 bg-white dark:bg-slate-900 border-b border-linea dark:border-slate-800">
        <Logo className="w-24 lg:w-26 shrink-0" />

        {capillas.length > 0 && (
          <p title={capillas.join(', ')} className="hidden lg:block min-w-0 truncate ml-24 text-sm text-gris dark:text-slate-400">
            {capillas.slice(0, 2).join(', ')}
            {capillas.length > 2 && ` y ${capillas.length - 2} más`}
          </p>
        )}

        <div className="ml-auto flex items-center gap-1 shrink-0">
          <NotificationCenter />
          <button onClick={toggleTheme} className={`${botonCls} hidden lg:grid`} title={textoTema} aria-label={textoTema}>
            {theme === 'light' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
          </button>
          <button
            onClick={() => setPerfilAbierto(true)}
            title="Ver mi perfil"
            className="hidden lg:flex items-center gap-2.5 h-11 ml-2 px-2 rounded-lg text-left hover:bg-cielo dark:hover:bg-slate-800 transition-colors cursor-pointer"
          >
            <span aria-hidden="true" className="w-8 h-8 grid place-items-center rounded-full bg-azul text-white text-sm font-semibold">
              {nombre.charAt(0).toUpperCase()}
            </span>
            <span className="leading-tight">
              <span className="block max-w-48 truncate text-sm font-semibold">{nombre}</span>
              <span className="block text-xs text-gris dark:text-slate-400">{NOMBRE_ROL[role] ?? role}</span>
            </span>
          </button>
          {/* Cerrar sesión: visible siempre que haya sesión, para todos los roles (en teléfono, dentro del menú) */}
          <button onClick={logout} className={`${botonCls} hidden lg:grid`} title="Cerrar sesión" aria-label="Cerrar sesión">
            <LogOut className="w-5 h-5" />
          </button>
          <button
            onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            aria-label={isMobileMenuOpen ? 'Cerrar menú' : 'Abrir menú'}
            aria-expanded={isMobileMenuOpen}
            className="lg:hidden w-11 h-11 grid place-items-center rounded-lg text-azul dark:text-slate-100 hover:bg-cielo dark:hover:bg-slate-800 transition-colors cursor-pointer"
          >
            {isMobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </header>

      <UserProfileModal isOpen={perfilAbierto} onClose={() => setPerfilAbierto(false)} />
    </>
  );
};

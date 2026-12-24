import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { LogOut, Menu, Moon, Sun, X } from 'lucide-react';

import { useAuth } from '../hooks/useAuth';
import { useTheme } from '../hooks/useTheme';
import { capillasVisibles, NOMBRE_ROL } from '../utils/cuenta';
import type { UserRole } from '../utils/navigationConfig';
import { nombrePropio } from '../utils/texto';
import { Avatar } from './common/Avatar';
import { Logo } from './common/Logo';
import { CapillasBarra } from './CapillasBarra';
import { NotificationCenter } from './NotificationCenter';
import { UserProfileModal } from './UserProfileModal';

interface NavbarProps {
  isMobileMenuOpen: boolean;
  setIsMobileMenuOpen: (open: boolean) => void;
}

const botonCls = 'w-10 h-10 place-items-center rounded-lg text-white hover:bg-white/15 transition-colors cursor-pointer';

/** Barra superior: logo, capilla al centro y cuenta. En teléfono, la capilla y la cuenta van dentro del menú. */
export const Navbar: React.FC<NavbarProps> = ({ isMobileMenuOpen, setIsMobileMenuOpen }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [perfilAbierto, setPerfilAbierto] = useState(false);

  const role = (user?.role || 'FELIGRES') as UserRole;
  const nombre = nombrePropio(user?.persona?.nombre_completo) || user?.username || '';
  const textoTema = `Cambiar a modo ${theme === 'light' ? 'oscuro' : 'claro'}`;

  return (
    <>
      <header className="barra-marca sticky top-0 z-30 h-15 grid grid-cols-[1fr_auto] lg:grid-cols-[1fr_minmax(0,auto)_1fr] items-center gap-4 px-4 lg:px-6 bg-azul dark:bg-azul-fuerte text-white">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            aria-label={isMobileMenuOpen ? 'Cerrar menú' : 'Abrir menú'}
            aria-expanded={isMobileMenuOpen}
            className={`${botonCls} grid lg:hidden -ml-2`}
          >
            {isMobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
          {/* La raíz lleva a la página de inicio de cada rol: el feligrés no tiene panel */}
          <Link to="/" onClick={() => setIsMobileMenuOpen(false)} aria-label="Confé, ir al inicio" className="py-1 rounded-lg">
            <Logo tono="blanco" alt="" className="w-24 lg:w-28 -mt-1" />
          </Link>
        </div>

        <div className="hidden lg:block min-w-0">
          <CapillasBarra capillas={capillasVisibles(role, user)} />
        </div>

        <div className="justify-self-end flex items-center gap-1">
          <NotificationCenter />
          <button onClick={toggleTheme} className={`${botonCls} hidden lg:grid`} title={textoTema} aria-label={textoTema}>
            {theme === 'light' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
          </button>
          <button
            onClick={() => setPerfilAbierto(true)}
            title="Ver mi perfil"
            className="hidden lg:flex items-center gap-2.5 h-11 ml-2 pl-1.5 pr-3 rounded-full text-left hover:bg-white/15 transition-colors cursor-pointer"
          >
            <Avatar nombre={nombre} foto={user?.foto_url} className="w-9 h-9 rounded-full bg-white text-azul text-sm" />
            <span className="leading-tight">
              <span className="block max-w-44 truncate text-sm font-semibold">{nombre}</span>
              <span className="block text-xs text-blue-100">{NOMBRE_ROL[role] ?? role}</span>
            </span>
          </button>
          {/* Cerrar sesión: visible siempre que haya sesión, para todos los roles (en teléfono, dentro del menú) */}
          <button onClick={logout} className={`${botonCls} hidden lg:grid`} title="Cerrar sesión" aria-label="Cerrar sesión">
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </header>

      <UserProfileModal isOpen={perfilAbierto} onClose={() => setPerfilAbierto(false)} />
    </>
  );
};

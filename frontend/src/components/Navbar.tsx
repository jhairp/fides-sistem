import React from 'react';
import { Menu, X } from 'lucide-react';
import { Logo } from './common/Logo';
import { NotificationCenter } from './NotificationCenter';

interface NavbarProps {
  isMobileMenuOpen: boolean;
  setIsMobileMenuOpen: (open: boolean) => void;
}

/** Barra superior del teléfono. En escritorio, el logo y la cuenta viven en el menú lateral. */
export const Navbar: React.FC<NavbarProps> = ({ isMobileMenuOpen, setIsMobileMenuOpen }) => {
  return (
    <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between gap-2 px-4 py-2 bg-menu dark:bg-slate-900 border-b border-linea dark:border-slate-800">
      <Logo className="w-28" />
      <div className="flex items-center gap-1">
        <NotificationCenter />
        <button
          onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
          aria-label={isMobileMenuOpen ? 'Cerrar menú' : 'Abrir menú'}
          aria-expanded={isMobileMenuOpen}
          className="w-11 h-11 grid place-items-center rounded-lg text-azul dark:text-slate-100 hover:bg-azul-suave dark:hover:bg-slate-800 transition-colors cursor-pointer"
        >
          {isMobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
        </button>
      </div>
    </header>
  );
};

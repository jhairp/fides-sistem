import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Moon, Sun } from 'lucide-react';
import { Logo } from '../../components/common/Logo';
import { useTheme } from '../../hooks/useTheme';
import { Transicion } from '../../components/common/Transicion';

const botonCls = 'min-h-11 px-3 sm:px-4 inline-flex items-center rounded-lg text-sm sm:text-base font-semibold whitespace-nowrap transition-colors';

/** Marco del calendario público para visitantes sin sesión. */
export const CalendarioPublicoLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { theme, toggleTheme } = useTheme();
  const { pathname } = useLocation();
  const textoTema = `Cambiar a modo ${theme === 'light' ? 'oscuro' : 'claro'}`;

  return (
    <div className="min-h-screen bg-bruma dark:bg-slate-950 text-texto dark:text-slate-100">
      <header className="sticky top-0 z-40 bg-azul-suave dark:bg-slate-900">
        <div className="max-w-[1600px] mx-auto px-4 sm:px-6 py-2.5 flex items-center justify-between gap-2 sm:gap-4">
          <div className="flex items-center gap-4 min-w-0">
            <Link to="/calendario" aria-label="Confé, ver todas las capillas">
              <Logo variante="simbolo" className="w-9 sm:hidden" alt="" />
              <Logo className="w-28 hidden sm:block" alt="" />
            </Link>
            <p className="hidden md:block text-base">Misas y reservas de todas las capillas</p>
          </div>
          <div className="flex items-center gap-1.5 sm:gap-2.5 shrink-0">
            <button
              type="button"
              onClick={toggleTheme}
              title={textoTema}
              aria-label={textoTema}
              className="w-11 h-11 grid place-items-center rounded-lg text-azul-fuerte dark:text-blue-300 hover:bg-white/60 dark:hover:bg-slate-800 transition-colors cursor-pointer"
            >
              {theme === 'light' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
            </button>
            <Link to="/login" className={`${botonCls} border border-azul dark:border-blue-300 text-azul-fuerte dark:text-blue-300 hover:bg-white/60 dark:hover:bg-slate-800`}>
              Iniciar sesión
            </Link>
            <Link to="/registro" className={`${botonCls} bg-azul hover:bg-azul-fuerte text-white`}>
              Registrarse
            </Link>
          </div>
        </div>
      </header>
      <main className="max-w-[1600px] mx-auto px-4 sm:px-6 py-6"><Transicion clave={pathname}>{children}</Transicion></main>
    </div>
  );
};

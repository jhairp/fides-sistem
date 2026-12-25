import React from 'react';
import { Moon, Sun } from 'lucide-react';
import { useTheme } from '../../hooks/useTheme';

/** Cambio entre modo claro y oscuro en las pantallas sin sesión. */
export const BotonTema: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const texto = `Cambiar a modo ${theme === 'light' ? 'oscuro' : 'claro'}`;
  return (
    <button
      type="button"
      onClick={toggleTheme}
      title={texto}
      aria-label={texto}
      className="w-11 h-11 shrink-0 grid place-items-center rounded-lg text-azul-fuerte dark:text-blue-300 hover:bg-azul/10 dark:hover:bg-slate-800 transition-colors cursor-pointer"
    >
      {theme === 'light' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
    </button>
  );
};

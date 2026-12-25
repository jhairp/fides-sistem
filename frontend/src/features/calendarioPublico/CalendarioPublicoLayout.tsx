import React from 'react';
import { Link } from 'react-router-dom';
import { Logo } from '../../components/common/Logo';

/** Marco del calendario público para visitantes sin sesión. */
export const CalendarioPublicoLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="min-h-screen bg-bruma dark:bg-slate-950 text-texto dark:text-slate-100">
      <header className="sticky top-0 z-40 bg-azul-suave dark:bg-slate-900">
        <div className="max-w-[1600px] mx-auto px-4 sm:px-6 py-2.5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-4 min-w-0">
            <Link to="/calendario" aria-label="Confé, ver todas las capillas"><Logo className="w-28" alt="" /></Link>
            <p className="hidden sm:block text-base">Misas y reservas de todas las capillas</p>
          </div>
          <Link to="/login" className="min-h-11 inline-flex items-center font-semibold text-azul-fuerte dark:text-blue-300 underline underline-offset-4">
            Ingresar
          </Link>
        </div>
      </header>
      <main className="max-w-[1600px] mx-auto px-4 sm:px-6 py-6">{children}</main>
    </div>
  );
};

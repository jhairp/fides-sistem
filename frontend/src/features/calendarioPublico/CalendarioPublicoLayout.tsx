import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Church, LogIn } from 'lucide-react';

/** Marco del calendario público para visitantes sin sesión. */
export const CalendarioPublicoLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const navigate = useNavigate();
  return (
    <div className="min-h-screen bg-[#E0EBFF] dark:bg-slate-950 text-slate-900 dark:text-slate-100 font-sans">
      <header className="sticky top-0 z-40 bg-white/90 dark:bg-slate-900/90 backdrop-blur border-b border-blue-100 dark:border-slate-800">
        <div className="max-w-[1600px] mx-auto px-4 py-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="w-9 h-9 rounded-xl bg-blue-600 text-white flex items-center justify-center"><Church className="w-5 h-5" /></span>
            <div>
              <p className="text-sm font-black uppercase leading-none">FIDES<span className="text-blue-600">SYSTEM</span></p>
              <p className="text-[10px] font-bold uppercase text-slate-500">PARROQUIA SANTÍSIMA TRINIDAD</p>
            </div>
          </div>
          <button onClick={() => navigate('/login')}
            className="px-3 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-black uppercase flex items-center gap-1.5 cursor-pointer">
            <LogIn className="w-4 h-4" /> INICIAR SESIÓN
          </button>
        </div>
      </header>
      <main className="max-w-[1600px] mx-auto p-3 sm:p-4">{children}</main>
    </div>
  );
};

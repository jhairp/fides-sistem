import React from 'react';
import { Logo } from './Logo';

/** Espera de datos: la paloma del logo aletea hasta que llega la información. */
export const Cargando: React.FC<{ texto?: string; className?: string }> = ({ texto = 'Cargando…', className = 'pt-24 pb-12' }) => (
  <div role="status" className={`flex flex-col items-center justify-center gap-3 text-center text-base text-gris dark:text-slate-400 normal-case font-medium animate-aparecer ${className}`}>
    <Logo variante="simbolo" alt="" aleteo className="w-14" />
    <p>{texto}</p>
  </div>
);

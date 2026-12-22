import React from 'react';
import { oracion } from '../../utils/texto';

interface FeatureHeaderProps {
  title: string;
  description: string;
  /** El encabezado ya no dibuja el ícono; se acepta para no tocar las pantallas que lo envían. */
  icon?: React.ComponentType<{ className?: string }>;
  action?: React.ReactNode;
}

export const FeatureHeader: React.FC<FeatureHeaderProps> = ({ title, description, action }) => {
  return (
    <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 pb-2">
      <div className="min-w-0">
        <h1 className="font-titulo text-2xl lg:text-[28px] leading-tight font-extrabold tracking-tight text-texto dark:text-slate-100 text-balance">
          {oracion(title)}
        </h1>
        <p className="text-base text-gris dark:text-slate-400 mt-1 max-w-[75ch]">
          {description}
        </p>
      </div>

      {action && (
        <div className="flex flex-wrap items-center gap-2 shrink-0">
          {action}
        </div>
      )}
    </div>
  );
};

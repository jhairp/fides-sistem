import React from 'react';
import { Pencil } from 'lucide-react';
import { oracion } from '../../utils/texto';

interface StatusToggleProps {
  isActive: boolean;
  onToggle: () => void;
  activeText?: string;
  inactiveText?: string;
  /** Motivo por el que no se puede cambiar: el botón queda bloqueado y lo muestra. */
  bloqueado?: string;
}

export const StatusToggleButton: React.FC<StatusToggleProps> = ({
  isActive,
  onToggle,
  activeText = 'ACTIVO',
  inactiveText = 'INACTIVO',
  bloqueado,
}) => {
  return (
    <button
      onClick={onToggle}
      disabled={!!bloqueado}
      title={bloqueado || (isActive ? `Cambiar a ${inactiveText.toLowerCase()}` : `Cambiar a ${activeText.toLowerCase()}`)}
      className={`px-2.5 py-1 rounded-md text-sm font-semibold transition-colors cursor-pointer disabled:cursor-not-allowed disabled:opacity-60 ${
        isActive
          ? 'bg-cielo text-azul-fuerte hover:bg-azul-suave dark:bg-blue-950 dark:text-blue-200 dark:hover:bg-blue-900'
          : 'bg-white text-gris ring-1 ring-inset ring-borde-campo hover:bg-bruma dark:bg-slate-800 dark:text-slate-400 dark:ring-slate-600'
      }`}
    >
      {oracion(isActive ? activeText : inactiveText)}
    </button>
  );
};

interface EditButtonProps {
  onClick: () => void;
  title?: string;
}

export const EditButton: React.FC<EditButtonProps> = ({ onClick, title = 'Editar' }) => {
  return (
    <button
      onClick={onClick}
      title={title}
      aria-label={title}
      className="w-9 h-9 inline-flex items-center justify-center rounded-lg text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 transition-colors cursor-pointer"
    >
      <Pencil className="w-4.5 h-4.5" />
    </button>
  );
};

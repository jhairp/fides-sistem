import React from 'react';
import { AlertTriangle } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';

// Aviso cuando el usuario no tiene capillas: el backend le devuelve listas vacías por jurisdicción
export const SinCapillaAviso: React.FC = () => {
  const { user } = useAuth();
  if (!user || user.is_superuser || user.role === 'SUPERADMIN' || user.role === 'ADMINISTRADOR' || user.capillas?.length) return null;
  return (
    <p className="flex items-center gap-2 p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-300 text-xs font-bold uppercase">
      <AlertTriangle className="w-4 h-4 flex-shrink-0" />
      Su usuario no tiene capilla asignada. Pida al párroco que le asigne una para ver y registrar datos.
    </p>
  );
};

import React from 'react';

interface AvatarProps {
  nombre: string;
  foto?: string;
  /** Tamaño, forma y colores. */
  className?: string;
}

const FOTO_POR_DEFECTO = '/media/fotos_perfil/default.jpg';

/** Foto de la persona o, si no tiene, las iniciales de sus dos primeros nombres. */
export const Avatar: React.FC<AvatarProps> = ({ nombre, foto, className = '' }) => {
  const iniciales = nombre.split(/\s+/).slice(0, 2).map((p) => p.charAt(0)).join('').toUpperCase();
  return (
    <span aria-hidden="true" className={`grid place-items-center shrink-0 overflow-hidden font-semibold ${className}`}>
      {foto && foto !== FOTO_POR_DEFECTO ? <img src={foto} alt="" className="w-full h-full object-cover" /> : iniciales}
    </span>
  );
};

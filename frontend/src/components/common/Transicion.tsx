import React, { useLayoutEffect, useRef } from 'react';
import { esperar } from '../../utils/pantallaCarga';

interface TransicionProps {
  /** Página o pestaña que se muestra: al cambiar, sale la pantalla de carga en el mismo instante. */
  clave: string;
  className?: string;
  children: React.ReactNode;
}

/** Cambio de página o pestaña. No sale la primera vez que se muestra. */
export const Transicion: React.FC<TransicionProps> = ({ clave, className = '', children }) => {
  const previa = useRef(clave);
  useLayoutEffect(() => {
    if (previa.current === clave) return;
    previa.current = clave;
    esperar()(); // dura el mínimo, o hasta que lleguen los datos si la página usa `Cargando`
  }, [clave]);

  return <div key={clave} className={`relative ${className}`}>{children}</div>;
};

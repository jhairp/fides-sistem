import React, { useState } from 'react';
import { Logo } from './Logo';

interface TransicionProps {
  /** Página o pestaña que se muestra: al cambiar, la paloma cruza por arriba y el contenido aparece. */
  clave: string;
  className?: string;
  children: React.ReactNode;
}

/** Cambio de página o pestaña. No bloquea los clics y no se anima la primera vez que se muestra. */
export const Transicion: React.FC<TransicionProps> = ({ clave, className = '', children }) => {
  const [previa, setPrevia] = useState(clave);
  const [vuelos, setVuelos] = useState(0);
  if (previa !== clave) {
    setPrevia(clave);
    setVuelos(vuelos + 1);
  }

  return (
    <div className="relative">
      {vuelos > 0 && (
        <div key={vuelos} onAnimationEnd={() => setVuelos(0)} aria-hidden="true" className="absolute inset-x-0 top-0 z-20 h-20 overflow-hidden pointer-events-none motion-reduce:hidden [body:has([data-carga])_&]:invisible">
          <div className="pt-5 animate-cruce">
            <Logo variante="simbolo" alt="" aleteo className="w-11" />
          </div>
        </div>
      )}
      {/* Solo cambia la opacidad: con `transform`, los modales fijos quedarían atrapados dentro de este bloque */}
      <div key={clave} className={`${vuelos > 0 ? 'animate-aparecer' : ''} ${className}`}>{children}</div>
    </div>
  );
};

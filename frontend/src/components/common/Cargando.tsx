import React, { useLayoutEffect, useSyncExternalStore } from 'react';
import { createPortal } from 'react-dom';
import { AnimatePresence, motion } from 'framer-motion';
import { esperar, suscribirCarga, textoCarga } from '../../utils/pantallaCarga';
import { Logo } from './Logo';

/** Espera de datos: mientras está montado, `PantallaCarga` oscurece todo. Solo reserva el espacio del contenido. */
export const Cargando: React.FC<{ texto?: string; className?: string }> = ({ texto, className = 'pt-24 pb-12' }) => {
  // Layout effect: la pantalla se oscurece en el mismo cuadro en que cambia el contenido
  useLayoutEffect(() => esperar(texto), [texto]);
  return <div className={className} />;
};

/** Pantalla de carga: oscurece todo y la paloma aletea al centro; el texto es solo para lectores de pantalla. Va una sola vez, en `App.tsx`. */
export const PantallaCarga: React.FC = () => {
  const texto = useSyncExternalStore(suscribirCarga, textoCarga);

  // Aparece de golpe y se va con un fundido. No bloquea los clics: si el servidor no responde, se puede cerrar el modal o ir a otra página
  return createPortal(
    <AnimatePresence>
      {texto && (
        <motion.div
          role="status"
          initial={false}
          animate={{ opacity: 1, transition: { duration: 0 } }}
          exit={{ opacity: 0, transition: { duration: 0.2 } }}
          className="fixed inset-0 z-[9000] flex items-center justify-center bg-blue-950/85 dark:bg-black/80 pointer-events-none"
        >
          <Logo variante="simbolo" alt="" tono="blanco" aleteo className="w-28 sm:w-36" />
          <span className="sr-only">{texto}</span>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body,
  );
};

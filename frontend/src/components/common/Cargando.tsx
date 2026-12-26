import React, { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { createPortal } from 'react-dom';
import { AnimatePresence, motion } from 'framer-motion';
import { Logo } from './Logo';

// Esperas en curso. Varias a la vez comparten una sola pantalla
let esperas: { texto: string }[] = [];
const oyentes = new Set<() => void>();
const cambiar = (nuevas: typeof esperas) => {
  esperas = nuevas;
  oyentes.forEach((avisar) => avisar());
};
const suscribir = (avisar: () => void) => {
  oyentes.add(avisar);
  return () => { oyentes.delete(avisar); };
};

/** Espera de datos: mientras está montado, `PantallaCarga` oscurece todo. Solo reserva el espacio del contenido. */
export const Cargando: React.FC<{ texto?: string; className?: string }> = ({ texto = 'Cargando…', className = 'pt-24 pb-12' }) => {
  useEffect(() => {
    const espera = { texto };
    cambiar([...esperas, espera]);
    return () => cambiar(esperas.filter((e) => e !== espera));
  }, [texto]);
  return <div className={className} />;
};

const RETRASO_MS = 100; // las esperas más cortas no llegan a oscurecer la pantalla
const MINIMO_MS = 700; // una vez visible, un aleteo completo: evita el parpadeo

/** Pantalla de carga: oscurece todo y la paloma aletea al centro; el texto es solo para lectores de pantalla. Va una sola vez, en `App.tsx`. */
export const PantallaCarga: React.FC = () => {
  const texto = useSyncExternalStore(suscribir, () => esperas.at(-1)?.texto);
  const [visible, setVisible] = useState<string>();
  const desde = useRef(0);

  useEffect(() => {
    const abierta = desde.current > 0;
    const demora = texto ? (abierta ? 0 : RETRASO_MS) : Math.max(0, desde.current + MINIMO_MS - Date.now());
    const t = setTimeout(() => {
      if (!texto) desde.current = 0;
      else if (!abierta) desde.current = Date.now();
      setVisible(texto);
    }, demora);
    return () => clearTimeout(t);
  }, [texto]);

  // No bloquea los clics: si el servidor no responde, se puede cerrar el modal o ir a otra página
  return createPortal(
    <AnimatePresence>
      {visible && (
        <motion.div
          role="status"
          data-carga // `Transicion` esconde su paloma mientras esta pantalla está abierta
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
          className="fixed inset-0 z-[9000] flex items-center justify-center bg-blue-950/85 dark:bg-black/80 pointer-events-none"
        >
          <Logo variante="simbolo" alt="" tono="blanco" aleteo className="w-28 sm:w-36" />
          <span className="sr-only">{visible}</span>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body,
  );
};

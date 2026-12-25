import React, { useEffect, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, X } from 'lucide-react';
import { urlFoto } from '../../../services/api';

interface Props {
  fotos: string[];
  nombre: string;
  inicial: number;
  onClose: () => void;
}

const btnCls = 'absolute w-11 h-11 grid place-items-center rounded-full bg-black/60 hover:bg-black/80 text-white cursor-pointer focus-visible:outline-white!';

/** Foto completa, sin recortar y a su tamaño (o al de la pantalla si es más grande). Escape o tocar fuera la cierra. */
export const VisorFotos: React.FC<Props> = ({ fotos, nombre, inicial, onClose }) => {
  const dialogo = useRef<HTMLDialogElement>(null);
  const [i, setI] = useState(inicial);
  const mover = (n: number) => setI((x) => (x + n + fotos.length) % fotos.length);
  useEffect(() => {
    const d = dialogo.current;
    d?.showModal();
    return () => d?.close();
  }, []);

  return (
    <dialog
      ref={dialogo}
      aria-label={`Fotos de ${nombre}`}
      onCancel={(e) => { e.preventDefault(); onClose(); }}
      onClick={(e) => { if (!(e.target as HTMLElement).closest('img, button')) onClose(); }}
      onKeyDown={(e) => { if (e.key === 'ArrowLeft') mover(-1); if (e.key === 'ArrowRight') mover(1); }}
      className="w-screen h-dvh max-w-none max-h-none bg-black/90 text-white"
    >
      <div className="w-full h-full grid place-items-center">
        <img src={urlFoto(fotos[i])} alt={`${nombre}, foto ${i + 1} de ${fotos.length}`} className="max-w-full max-h-dvh object-contain" />
      </div>
      <button type="button" onClick={onClose} aria-label="Cerrar" className={`${btnCls} top-3 right-3`}><X className="w-6 h-6" /></button>
      {fotos.length > 1 && (
        <>
          <button type="button" onClick={() => mover(-1)} aria-label="Foto anterior" className={`${btnCls} left-3 top-1/2 -translate-y-1/2`}><ChevronLeft className="w-6 h-6" /></button>
          <button type="button" onClick={() => mover(1)} aria-label="Foto siguiente" className={`${btnCls} right-3 top-1/2 -translate-y-1/2`}><ChevronRight className="w-6 h-6" /></button>
          <p className="absolute bottom-4 left-1/2 -translate-x-1/2 px-3 py-1 rounded-full bg-black/60 text-base">{i + 1} de {fotos.length}</p>
        </>
      )}
    </dialog>
  );
};

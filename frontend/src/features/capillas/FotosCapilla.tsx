import React, { useState } from 'react';
import { ImagePlus, X } from 'lucide-react';
import { urlFoto } from '../../services/api';

export interface FotoNueva {
  archivo: File;
  url: string; // vista previa local
}

const TIPOS = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_FOTOS = 10; // los mismos límites que valida el backend
const MAX_MB = 10;

interface Props {
  guardadas: string[]; // ids
  nuevas: FotoNueva[];
  onAgregar: (f: FotoNueva[]) => void;
  onQuitarGuardada: (id: string) => void;
  onQuitarNueva: (f: FotoNueva) => void;
}

/** Fotos de la capilla: se eligen o se arrastran, y se envían recién al guardar el formulario. */
export const FotosCapilla: React.FC<Props> = ({ guardadas, nuevas, onAgregar, onQuitarGuardada, onQuitarNueva }) => {
  const [encima, setEncima] = useState(false);
  const [aviso, setAviso] = useState('');
  const total = guardadas.length + nuevas.length;

  const agregar = (archivos: File[]) => {
    const imagenes = archivos.filter((f) => TIPOS.includes(f.type));
    const livianas = imagenes.filter((f) => f.size <= MAX_MB * 1024 * 1024);
    const caben = livianas.slice(0, MAX_FOTOS - total);
    setAviso([
      imagenes.length < archivos.length && 'Solo se pueden subir imágenes JPG, PNG o WEBP.',
      livianas.length < imagenes.length && `Cada imagen puede pesar hasta ${MAX_MB} MB.`,
      caben.length < livianas.length && `Cada capilla puede tener hasta ${MAX_FOTOS} fotos.`,
    ].filter(Boolean).join(' '));
    onAgregar(caben.map((archivo) => ({ archivo, url: URL.createObjectURL(archivo) })));
  };

  const miniatura = (clave: string, src: string, quitar: () => void) => (
    <li key={clave} className="relative aspect-square rounded-lg overflow-hidden bg-cielo dark:bg-slate-800">
      <img src={src} alt="Foto de la capilla" className="w-full h-full object-cover" />
      <button type="button" onClick={quitar} aria-label="Quitar foto" title="Quitar foto"
        className="absolute top-1 right-1 w-8 h-8 grid place-items-center rounded-full bg-black/60 hover:bg-black/80 text-white cursor-pointer">
        <X className="w-4 h-4" />
      </button>
    </li>
  );

  return (
    <div className="space-y-2 normal-case font-medium">
      <p className="text-xs text-texto dark:text-slate-300">Fotos de la capilla</p>
      <label
        onDragOver={(e) => { e.preventDefault(); setEncima(true); }}
        onDragLeave={() => setEncima(false)}
        onDrop={(e) => { e.preventDefault(); setEncima(false); agregar([...e.dataTransfer.files]); }}
        className={`flex flex-col items-center gap-1 p-5 rounded-xl border-2 border-dashed text-center cursor-pointer focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-azul-fuerte ${encima
          ? 'border-azul bg-cielo dark:bg-slate-800'
          : 'border-borde-campo dark:border-slate-600 hover:bg-bruma dark:hover:bg-slate-800/60'}`}
      >
        <ImagePlus className="w-6 h-6 text-azul dark:text-blue-300" />
        <span className="text-base font-semibold text-texto dark:text-slate-100">Arrastra las fotos aquí o haz clic para elegirlas</span>
        <span className="text-xs text-gris dark:text-slate-400">Solo imágenes JPG, PNG o WEBP, de hasta {MAX_MB} MB. La primera es la portada.</span>
        <input type="file" accept={TIPOS.join(',')} multiple className="sr-only"
          onChange={(e) => { agregar([...(e.target.files || [])]); e.target.value = ''; }} />
      </label>
      {aviso && <p role="alert" className="text-sm font-semibold text-anulada dark:text-rose-300">{aviso}</p>}
      {total > 0 && (
        <ul className="grid grid-cols-3 sm:grid-cols-5 gap-2">
          {guardadas.map((id) => miniatura(id, urlFoto(id), () => onQuitarGuardada(id)))}
          {nuevas.map((f) => miniatura(f.url, f.url, () => onQuitarNueva(f)))}
        </ul>
      )}
    </div>
  );
};

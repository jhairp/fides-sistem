import React, { useEffect, useState } from 'react';
import { Search, X } from 'lucide-react';
import type { PartidaBautismo } from '../../domain/types';
import { bautismosService } from '../../services/bautismos';
import { inputCls, labelCls, nombreDe } from './utils';

const etiqueta = (b: PartidaBautismo) => {
  const p = b.partida_detalle;
  return `${nombreDe(b.bautizado_detalle)} · L.${p?.libro_numero} F.${p?.numero_folio} P.${p?.numero_partida}`;
};

/** Busca una partida de bautismo de la capilla del usuario (mín. 3 letras) y devuelve su id. */
export const BautismoBuscador: React.FC<{
  label: string;
  required?: boolean;
  value: string | null;
  onChange: (id: string | null, bautismo?: PartidaBautismo) => void;
}> = ({ label, required, value, onChange }) => {
  const [texto, setTexto] = useState('');
  const [resultados, setResultados] = useState<PartidaBautismo[]>([]);
  const [elegido, setElegido] = useState('');

  useEffect(() => {
    if (texto.trim().length < 3) return;
    const t = setTimeout(() => {
      bautismosService.getBautismos(texto.trim())
        .then((rs) => setResultados(rs.filter((b) => b.partida_detalle?.estado_partida !== 'ANULADA').slice(0, 8)))
        .catch(() => setResultados([]));
    }, 350);
    return () => clearTimeout(t);
  }, [texto]);

  if (value) {
    return (
      <div>
        <label className={labelCls}>{label}{required && ' *'}</label>
        <div className={`${inputCls} flex items-center justify-between`}>
          <span>{elegido || 'PARTIDA SELECCIONADA'}</span>
          <button type="button" onClick={() => { onChange(null); setElegido(''); }} className="text-slate-400 cursor-pointer" title="Quitar">
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="relative">
      <label className={labelCls}>{label}{required && ' *'}</label>
      <div className="relative">
        <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
        <input
          required={required}
          value={texto}
          onChange={(e) => {
            setTexto(e.target.value.toUpperCase());
            if (e.target.value.trim().length < 3) setResultados([]);
          }}
          placeholder="NOMBRE O CI DEL BAUTIZADO (MÍN. 3 LETRAS)"
          className={`${inputCls} pl-9`}
        />
      </div>
      {resultados.length > 0 && (
        <ul className="absolute z-10 mt-1 w-full max-h-56 overflow-y-auto rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 shadow-xl">
          {resultados.map((b) => (
            <li key={b.partida}>
              <button
                type="button"
                onClick={() => { onChange(b.partida, b); setElegido(etiqueta(b)); setTexto(''); setResultados([]); }}
                className="w-full text-left px-3 py-2 hover:bg-blue-50 dark:hover:bg-slate-800 cursor-pointer"
              >
                {etiqueta(b)}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

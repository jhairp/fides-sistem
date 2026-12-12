import React from 'react';
import { motion } from 'framer-motion';

export interface FilaAnio { anio: number; BAUTISMO?: number; MATRIMONIO?: number }

// Barras agrupadas en SVG (sin librerías): bautismos y matrimonios por año
export const GraficoAnios: React.FC<{ datos: FilaAnio[] }> = ({ datos }) => {
  if (!datos.length) return <p className="py-10 text-center text-[11px] text-slate-400">Sin partidas registradas.</p>;
  const max = Math.max(1, ...datos.flatMap((d) => [d.BAUTISMO || 0, d.MATRIMONIO || 0]));
  const W = 640, H = 200, base = 170, alto = 150;
  const paso = W / datos.length;
  const ancho = Math.min(18, paso / 3);
  return (
    <div>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-52" role="img" aria-label="Partidas por año">
        {[0.25, 0.5, 0.75, 1].map((f) => (
          <line key={f} x1={0} x2={W} y1={base - alto * f} y2={base - alto * f} className="stroke-slate-200 dark:stroke-slate-800" strokeDasharray="3 4" />
        ))}
        {datos.map((d, i) => {
          const x = i * paso + paso / 2;
          const barras: [number, string, string][] = [
            [d.BAUTISMO || 0, 'fill-blue-500', 'BAUTISMOS'],
            [d.MATRIMONIO || 0, 'fill-rose-500', 'MATRIMONIOS'],
          ];
          return (
            <g key={d.anio}>
              {barras.map(([v, cls, nombre], j) => {
                const h = (v / max) * alto;
                return (
                  <motion.rect
                    key={nombre}
                    x={x - ancho - 1 + j * (ancho + 2)}
                    width={ancho}
                    rx={3}
                    className={cls}
                    initial={{ y: base, height: 0 }}
                    animate={{ y: base - h, height: h }}
                    transition={{ duration: 0.6, delay: i * 0.04 }}
                  >
                    <title>{`${d.anio} · ${nombre}: ${v.toLocaleString('es-BO')}`}</title>
                  </motion.rect>
                );
              })}
              <text x={x} y={base + 18} textAnchor="middle" className="fill-slate-500 text-[11px] font-bold">{d.anio}</text>
            </g>
          );
        })}
      </svg>
      <div className="flex justify-center gap-4 text-[10px] font-bold text-slate-500 uppercase">
        <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-sm bg-blue-500" />Bautismos</span>
        <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-sm bg-rose-500" />Matrimonios</span>
      </div>
    </div>
  );
};

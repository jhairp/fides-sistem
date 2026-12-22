import React, { useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';

export interface FilaAnio { anio: number; BAUTISMO?: number; MATRIMONIO?: number }

const SERIES = [
  { clave: 'BAUTISMO', nombre: 'Bautismos', barra: 'fill-azul dark:fill-blue-400', muestra: 'bg-azul dark:bg-blue-400' },
  { clave: 'MATRIMONIO', nombre: 'Matrimonios', barra: 'fill-celeste dark:fill-teal-600', muestra: 'bg-celeste dark:bg-teal-600' },
] as const;

const fmt = (n: number) => n.toLocaleString('es-BO');

/** Tope redondo del eje (1, 2 o 5 por una potencia de 10) para que las cuatro marcas sean números fáciles de leer. */
const topeEje = (max: number) => {
  const paso = Math.max(1, max / 4);
  const potencia = 10 ** Math.floor(Math.log10(paso));
  return ([1, 2, 5, 10].find((m) => m * potencia >= paso) ?? 10) * potencia * 4;
};

// Barras agrupadas en SVG (sin librerías): bautismos y matrimonios por año
export const GraficoAnios: React.FC<{ datos: FilaAnio[] }> = ({ datos }) => {
  const sinMovimiento = useReducedMotion();
  const [elegido, setElegido] = useState<number | null>(null);
  if (!datos.length) return <p className="py-10 text-center text-base text-gris dark:text-slate-400">Sin partidas registradas.</p>;

  const tope = topeEje(Math.max(1, ...datos.flatMap((d) => SERIES.map((s) => d[s.clave] || 0))));
  const W = 640, H = 220, izq = 44, base = 190, alto = 175;
  const paso = (W - izq) / datos.length;
  const ancho = Math.min(22, paso / 3);
  const activo = datos.find((d) => d.anio === elegido) ?? datos[datos.length - 1];

  return (
    <div>
      {/* La leyenda muestra las cifras del año señalado; sin señalar, las del último */}
      <p aria-live="polite" className="flex flex-wrap items-baseline gap-x-5 gap-y-1 text-base">
        <span className="font-titulo text-lg font-extrabold lining-nums">{activo.anio}</span>
        {SERIES.map((s) => (
          <span key={s.clave} className="inline-flex items-center gap-2 text-gris dark:text-slate-400">
            <span className={`w-3 h-3 rounded-sm ${s.muestra}`} />
            {s.nombre}
            <strong className="font-semibold text-texto dark:text-slate-100">{fmt(activo[s.clave] || 0)}</strong>
          </span>
        ))}
      </p>

      <svg viewBox={`0 0 ${W} ${H}`} className="mt-3 w-full h-auto" role="group" aria-label="Partidas por año" onMouseLeave={() => setElegido(null)}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <g key={f}>
            <line x1={izq} x2={W} y1={base - alto * f} y2={base - alto * f} className="stroke-cielo dark:stroke-slate-800" />
            <text x={izq - 8} y={base - alto * f + 4} textAnchor="end" className="fill-gris dark:fill-slate-400 text-[11px]">{fmt(tope * f)}</text>
          </g>
        ))}
        {datos.map((d, i) => {
          const x = izq + i * paso + paso / 2;
          return (
            <g
              key={d.anio}
              tabIndex={0}
              role="img"
              aria-label={`${d.anio}: ${SERIES.map((s) => `${fmt(d[s.clave] || 0)} ${s.nombre.toLowerCase()}`).join(', ')}`}
              onMouseEnter={() => setElegido(d.anio)}
              onFocus={() => setElegido(d.anio)}
              onBlur={() => setElegido(null)}
            >
              <rect x={izq + i * paso + 2} y={base - alto} width={paso - 4} height={alto} rx={6} className={elegido === d.anio ? 'fill-menu dark:fill-slate-800' : 'fill-transparent'} />
              {SERIES.map((s, j) => {
                const h = ((d[s.clave] || 0) / tope) * alto;
                const x0 = x - ancho - 1 + j * (ancho + 2);
                const r = Math.min(4, h);
                return (
                  <motion.path
                    key={s.clave}
                    d={`M${x0} ${base}v${r - h}q0 ${-r} ${r} ${-r}h${ancho - 2 * r}q${r} 0 ${r} ${r}v${h - r}z`}
                    className={`${s.barra} origin-bottom [transform-box:fill-box]`}
                    initial={sinMovimiento ? false : { scaleY: 0 }}
                    animate={{ scaleY: 1 }}
                    transition={{ duration: 0.5, ease: 'easeOut' }}
                  />
                );
              })}
              <text x={x} y={base + 20} textAnchor="middle" className="fill-gris dark:fill-slate-400 text-[12px] font-medium">{d.anio}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
};

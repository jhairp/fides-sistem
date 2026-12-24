import React, { useEffect, useRef, useState } from 'react';
import { COLOR, fmt, type Serie } from './estilos';

const fmtEje = (n: number) => (n >= 10000 ? `${fmt(n / 1000)} mil` : fmt(n));
const MES = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
const vacioCls = 'py-10 text-center text-base text-gris dark:text-slate-400';
const ejeCls = 'fill-gris dark:fill-slate-400 text-xs';
const rejillaCls = 'stroke-cielo dark:stroke-slate-800';

/** Tope redondo del eje (un dígito por una potencia de 10) para que las cuatro marcas sean enteros fáciles de leer. */
const topeEje = (max: number) => {
  const paso = Math.max(1, max / 4);
  const potencia = 10 ** Math.floor(Math.log10(paso));
  return ([1, 2, 3, 4, 5, 6, 8, 10].find((m) => m * potencia >= paso) ?? 10) * potencia * 4;
};

/** Ancho real del contenedor: el gráfico se dibuja en píxeles y el texto no se encoge en el teléfono. */
const useAncho = () => {
  const ref = useRef<HTMLDivElement>(null);
  const [ancho, setAncho] = useState(0);
  useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver(([e]) => setAncho(Math.floor(e.contentRect.width)));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, ancho] as const;
};

const Rejilla: React.FC<{ tope: number; izq: number; ancho: number; base: number; alto: number }> = ({ tope, izq, ancho, base, alto }) => (
  <>
    {[0, 0.25, 0.5, 0.75, 1].map((f) => (
      <g key={f}>
        <line x1={izq} x2={ancho} y1={base - alto * f} y2={base - alto * f} className={rejillaCls} />
        <text x={izq - 8} y={base - alto * f + 4} textAnchor="end" className={ejeCls}>{fmtEje(tope * f)}</text>
      </g>
    ))}
  </>
);

const Lectura: React.FC<{ titulo: string; filas: { nombre: string; valor: string; muestra?: string }[] }> = ({ titulo, filas }) => (
  <p aria-live="polite" className="flex flex-wrap items-baseline gap-x-5 gap-y-1 text-base">
    <span className="font-titulo text-lg font-extrabold lining-nums">{titulo}</span>
    {filas.map((f) => (
      <span key={f.nombre} className="inline-flex items-center gap-2 text-gris dark:text-slate-400">
        {f.muestra && <span className={`w-3 h-3 rounded-sm ${f.muestra}`} />}
        {f.nombre}
        <strong className="font-semibold text-texto dark:text-slate-100">{f.valor}</strong>
      </span>
    ))}
  </p>
);

/** Dona de partes de un total. La leyenda lleva todas las cifras, así que el color nunca es el único dato. */
export const Dona: React.FC<{ partes: (Serie & { valor: number })[]; formato?: (n: number) => string; vacio: string }> = ({ partes, formato = fmt, vacio }) => {
  const [elegida, setElegida] = useState<string | null>(null);
  const total = partes.reduce((s, p) => s + p.valor, 0);
  if (!total) return <p className={vacioCls}>{vacio}</p>;

  const R = 40, vuelta = 2 * Math.PI * R;
  const visibles = partes.filter((p) => p.valor > 0);
  const hueco = visibles.length > 1 ? 2 : 0;
  const arcos = visibles.map((p, i) => ({
    ...p,
    inicio: (visibles.slice(0, i).reduce((s, x) => s + x.valor, 0) / total) * vuelta,
    largo: Math.max(1, (p.valor / total) * vuelta - hueco),
  }));
  const pct = (v: number) => {
    const x = (v / total) * 100;
    return x > 0 && x < 1 ? '<1 %' : `${Math.round(x)} %`;
  };
  const activa = visibles.find((p) => p.clave === elegida) ?? visibles.reduce((a, b) => (b.valor > a.valor ? b : a));

  return (
    <div className="flex flex-col items-center gap-4">
      <div className="relative w-36 h-36 shrink-0">
        <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90" aria-hidden="true">
          {arcos.map((a) => (
            <circle
              key={a.clave} cx={50} cy={50} r={R} fill="none" strokeWidth={a.clave === elegida ? 17 : 14}
              strokeDasharray={`${a.largo} ${vuelta - a.largo}`} strokeDashoffset={-a.inicio}
              className={`${a.trazo} transition-[stroke-width]`}
              onMouseEnter={() => setElegida(a.clave)} onMouseLeave={() => setElegida(null)}
            />
          ))}
        </svg>
        <span className="absolute inset-0 grid place-content-center text-center pointer-events-none">
          <span className="font-titulo text-2xl leading-none font-extrabold lining-nums">{pct(activa.valor)}</span>
          <span className="mt-1 max-w-20 text-xs leading-tight text-gris dark:text-slate-400">{activa.nombre}</span>
        </span>
      </div>
      <ul className="w-full space-y-1 text-sm">
        {partes.map((p) => (
          <li key={p.clave} onMouseEnter={() => setElegida(p.clave)} onMouseLeave={() => setElegida(null)} className="flex items-center gap-2">
            <span className={`w-3 h-3 shrink-0 rounded-sm ${p.muestra}`} />
            <span className="min-w-0 text-gris dark:text-slate-400">{p.nombre}</span>
            <span className="ml-auto shrink-0 font-semibold tabular-nums">{formato(p.valor)}</span>
            <span className="w-11 shrink-0 text-right text-gris dark:text-slate-400 tabular-nums">{pct(p.valor)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
};

type FilaMes = { mes: number } & Record<string, number>;

/** Barras por mes, agrupadas o apiladas. Sin señalar un mes, la leyenda muestra el total del año. */
export const BarrasMes: React.FC<{
  titulo: string; anio: number; filas: FilaMes[]; series: Serie[]; apiladas?: boolean; formato?: (n: number) => string; vacio: string;
}> = ({ titulo, anio, filas, series, apiladas, formato = fmt, vacio }) => {
  const [ref, W] = useAncho();
  const [elegido, setElegido] = useState<number | null>(null);
  const total = (clave: string) => filas.reduce((s, f) => s + f[clave], 0);
  const suma = (f: FilaMes) => series.reduce((s, x) => s + f[x.clave], 0);
  const sinDatos = filas.every((f) => suma(f) === 0);

  const tope = topeEje(Math.max(1, ...filas.map((f) => (apiladas ? suma(f) : Math.max(...series.map((s) => f[s.clave]))))));
  const izq = 48, base = 196, alto = 184;
  const paso = Math.max(0, W - izq) / 12;
  const ancho = apiladas ? Math.min(24, paso * 0.5) : Math.min(18, paso * 0.34);
  const mes = elegido === null ? undefined : filas[elegido];

  /** Rectángulos de un mes: apilados desde la base o uno al lado del otro. */
  const barras = (f: FilaMes, centro: number) => {
    const conValor = series.filter((s) => f[s.clave] > 0);
    return conValor.map((s, i) => {
      const h = (f[s.clave] / tope) * alto;
      const debajo = apiladas ? (conValor.slice(0, i).reduce((t, x) => t + f[x.clave], 0) / tope) * alto : 0;
      const x = apiladas ? centro - ancho / 2 : centro - ancho - 1 + series.indexOf(s) * (ancho + 2);
      const esTope = !apiladas || i === conValor.length - 1;
      return { s, x, y: base - debajo, h: Math.max(1, h - (esTope ? 0 : 2)), r: esTope ? Math.min(4, h, ancho / 2) : 0 };
    });
  };

  return (
    <div ref={ref}>
      <Lectura
        titulo={mes ? `${MES[mes.mes - 1]} ${anio}` : `Total ${anio}`}
        filas={series.map((s) => ({ nombre: s.nombre, muestra: s.muestra, valor: formato(mes ? mes[s.clave] : total(s.clave)) }))}
      />
      {sinDatos ? <p className={vacioCls}>{vacio}</p> : W > 0 && (
        <svg width={W} height={222} className="mt-3 block" role="group" aria-label={`${titulo}, ${anio}`} onMouseLeave={() => setElegido(null)}>
          <Rejilla tope={tope} izq={izq} ancho={W} base={base} alto={alto} />
          {filas.map((f, i) => (
            <g
              key={f.mes} tabIndex={0} role="img"
              aria-label={`${MES[f.mes - 1]} ${anio}: ${series.map((s) => `${s.nombre} ${formato(f[s.clave])}`).join(', ')}`}
              onMouseEnter={() => setElegido(i)} onFocus={() => setElegido(i)} onBlur={() => setElegido(null)}
            >
              <rect x={izq + i * paso + 1} y={base - alto} width={Math.max(0, paso - 2)} height={alto} rx={6} className={elegido === i ? 'fill-menu dark:fill-slate-800' : 'fill-transparent'} />
              {barras(f, izq + i * paso + paso / 2).map(({ s, x, y, h, r }) => (
                <path
                  key={s.clave}
                  d={`M${x} ${y}v${r - h}q0 ${-r} ${r} ${-r}h${ancho - 2 * r}q${r} 0 ${r} ${r}v${h - r}z`}
                  className={s.relleno}
                />
              ))}
              <text x={izq + i * paso + paso / 2} y={base + 20} textAnchor="middle" className={ejeCls}>{paso < 28 ? MES[f.mes - 1][0] : MES[f.mes - 1]}</text>
            </g>
          ))}
        </svg>
      )}
    </div>
  );
};

export type FilaAnio = { anio: number } & Record<string, number | undefined>;

/** Línea de partidas por año de todo el archivo. Se recorre con el puntero o con las flechas del teclado. */
export const LineaAnios: React.FC<{ datos: FilaAnio[]; series: Serie[] }> = ({ datos, series }) => {
  const [ref, W] = useAncho();
  const [elegido, setElegido] = useState<number | null>(null);
  const porAnio = new Map(datos.map((d) => [d.anio, d]));
  const primero = datos[0]?.anio ?? 0;
  // Un año sin partidas vale cero: la línea no lo salta
  const filas = datos.length
    ? Array.from({ length: datos[datos.length - 1].anio - primero + 1 }, (_, i) => {
        const d = porAnio.get(primero + i);
        return { anio: primero + i, d, total: series.reduce((s, x) => s + (d?.[x.clave] ?? 0), 0) };
      })
    : [];
  const mayor = filas.reduce((m, f, i) => (f.total > filas[m].total ? i : m), 0);
  const tope = topeEje(Math.max(1, filas[mayor]?.total ?? 1));
  const izq = 48, der = 12, base = 196, alto = 184;
  const px = (i: number) => izq + (filas.length < 2 ? 0 : (i / (filas.length - 1)) * (W - izq - der));
  const py = (n: number) => base - (n / tope) * alto;
  const i = Math.min(elegido ?? mayor, Math.max(0, filas.length - 1));
  const fila = filas[i];
  const linea = filas.map((f, k) => `${k ? 'L' : 'M'}${px(k).toFixed(1)} ${py(f.total).toFixed(1)}`).join('');
  const cada = [1, 2, 5, 10, 20, 50].find((c) => (filas.length / c) * 48 < W - izq) ?? 100;

  const señalar = (e: React.PointerEvent<SVGSVGElement>) => {
    const x = e.clientX - e.currentTarget.getBoundingClientRect().left;
    const k = Math.round(((x - izq) / (W - izq - der)) * (filas.length - 1));
    setElegido(Math.max(0, Math.min(filas.length - 1, k)));
  };
  const tecla = (e: React.KeyboardEvent) => {
    const salto = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0;
    if (!salto) return;
    e.preventDefault();
    setElegido(Math.max(0, Math.min(filas.length - 1, i + salto)));
  };

  return (
    <div ref={ref}>
      {!fila ? <p className={vacioCls}>Sin partidas registradas.</p> : (
        <>
          <Lectura
            titulo={elegido === null ? `${fila.anio}, el año con más partidas` : String(fila.anio)}
            filas={[{ nombre: 'Total', valor: fmt(fila.total) }, ...series.filter((s) => fila.d?.[s.clave]).map((s) => ({ nombre: s.nombre, valor: fmt(fila.d?.[s.clave] ?? 0) }))]}
          />
          {W > 0 && (
            <svg
              width={W} height={222} className="mt-3 block touch-pan-y" tabIndex={0} role="img"
              aria-label={`Partidas por año, de ${primero} a ${filas[filas.length - 1].anio}. Use las flechas para recorrer los años.`}
              onPointerMove={señalar} onPointerLeave={() => setElegido(null)} onKeyDown={tecla} onBlur={() => setElegido(null)}
            >
              <Rejilla tope={tope} izq={izq} ancho={W} base={base} alto={alto} />
              <path d={`${linea}L${px(filas.length - 1)} ${base}L${izq} ${base}z`} className="fill-azul/10 dark:fill-blue-400/10" />
              <path d={linea} fill="none" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" className={COLOR.azul.trazo} />
              {elegido !== null && <line x1={px(i)} x2={px(i)} y1={base - alto} y2={base} className="stroke-borde-campo dark:stroke-slate-500" />}
              <circle cx={px(i)} cy={py(fila.total)} r={5} strokeWidth={2} className="fill-azul dark:fill-blue-400 stroke-white dark:stroke-slate-900" />
              {filas.map((f, k) => f.anio % cada === 0 && (
                <text key={f.anio} x={px(k)} y={base + 20} textAnchor="middle" className={ejeCls}>{f.anio}</text>
              ))}
            </svg>
          )}
        </>
      )}
    </div>
  );
};

/** Barras horizontales ordenadas de mayor a menor. */
export const BarrasOrden: React.FC<{ filas: { nombre: string; valor: number }[]; vacio: string }> = ({ filas, vacio }) => {
  if (!filas.length) return <p className={vacioCls}>{vacio}</p>;
  const max = Math.max(...filas.map((f) => f.valor));
  return (
    <ul className="space-y-3">
      {filas.map((f) => (
        <li key={f.nombre}>
          <span className="flex justify-between gap-3 text-base">
            <span className="min-w-0 truncate" title={f.nombre}>{f.nombre}</span>
            <strong className="shrink-0 font-semibold tabular-nums">{fmt(f.valor)}</strong>
          </span>
          {/* Barra en SVG: el ancho sale del dato y los estilos en línea no se usan en el proyecto */}
          <svg aria-hidden="true" className="mt-1 block w-full h-2">
            <rect width="100%" height="8" rx="4" className="fill-cielo dark:fill-slate-800" />
            <rect width={`${(f.valor / max) * 100}%`} height="8" rx="4" className={COLOR.azul.relleno} />
          </svg>
        </li>
      ))}
    </ul>
  );
};

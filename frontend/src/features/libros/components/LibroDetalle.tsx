import React, { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, Pencil } from 'lucide-react';
import type { LibroSacramental, PaginasDeLibro, SugerenciaCapacidad } from '../../../domain/types';
import { institucionService } from '../../../services/institucion';
import { mensajeErrorApi } from '../../../services/bautismos';
import { Button } from '../../../components/common/Button';
import { Cargando } from '../../../components/common/Cargando';
import { nombrePropio, oracion } from '../../../utils/texto';
import { fechaDMY } from '../../partidas/utils';
import { capacidad, contar, estaCompleto, numero, rangos, sacramentoDe, vacios } from '../utils';

interface Props {
  id: string;
  /** Cambia al guardar el libro, para volver a pedir sus páginas. */
  version: number;
  sugerencia?: SugerenciaCapacidad;
  puedeEditar: boolean;
  onVolver: () => void;
  onEditar: (l: LibroSacramental) => void;
  onAjustar: (s: SugerenciaCapacidad) => void;
}

const panel = 'p-4 sm:p-5 rounded-xl bg-white dark:bg-slate-900';
const titulo = 'font-titulo text-xl font-extrabold text-texto dark:text-slate-100';

export const LibroDetalle: React.FC<Props> = ({ id, version, sugerencia, puedeEditar, onVolver, onEditar, onAjustar }) => {
  const [datos, setDatos] = useState<PaginasDeLibro | null>(null);
  const [error, setError] = useState('');
  const [soloFaltantes, setSoloFaltantes] = useState(false);
  const [elegida, setElegida] = useState<number | null>(null);

  useEffect(() => {
    let vigente = true;
    institucionService.getPaginasLibro(id)
      .then((d) => { if (vigente) { setDatos(d); setError(''); } })
      .catch((err) => { if (vigente) setError(mensajeErrorApi(err, 'No se pudo abrir el libro.')); });
    return () => { vigente = false; };
  }, [id, version]);

  const porPagina = useMemo(() => new Map(datos?.registros.map((r) => [r.pagina, r.partidas])), [datos]);

  const volver = (
    <button type="button" onClick={onVolver} className="min-h-9 inline-flex items-center gap-2 text-sm font-semibold text-azul dark:text-blue-300 hover:underline underline-offset-4 cursor-pointer">
      <ArrowLeft className="w-4 h-4" /> Volver a la biblioteca
    </button>
  );
  if (error) return <div className="space-y-4">{volver}<p role="alert" className="text-base text-anulada dark:text-rose-300">{error}</p></div>;
  if (!datos) return <Cargando texto="Abriendo el libro…" />;

  const { libro, fuera } = datos;
  const k = libro.partidas_por_pagina;
  const { nombre, color, fondo } = sacramentoDe(libro.tipo_sacramento);
  const paginas = Array.from({ length: libro.paginas }, (_, i) => {
    const registradas = porPagina.get(i + 1)?.length ?? 0;
    return { pagina: i + 1, registradas, faltan: Math.max(0, k - registradas) };
  });
  const sinNada = paginas.filter((p) => p.registradas === 0);
  const aMedias = paginas.filter((p) => p.registradas > 0 && p.faltan > 0);
  const actual = elegida ? paginas[elegida - 1] : undefined;

  return (
    <div className="space-y-5">
      {volver}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div className="flex items-stretch gap-4">
          <span className={`w-3 rounded-sm shrink-0 ${fondo}`} />
          <div>
            <h1 className="font-titulo text-2xl lg:text-[28px] leading-tight font-extrabold text-texto dark:text-slate-100">Libro {libro.numero_libro} de {nombre}</h1>
            <p className="text-base text-gris dark:text-slate-400">{nombrePropio(libro.capilla_nombre)}</p>
          </div>
        </div>
        {puedeEditar && <Button variant="secondary" onClick={() => onEditar(libro)}><Pencil className="w-4 h-4" /> Editar libro</Button>}
      </div>

      {puedeEditar && sugerencia && (
        <div className={`${panel} flex flex-col sm:flex-row sm:items-center justify-between gap-3`}>
          <p className="text-base text-texto dark:text-slate-100">
            Por sus registros, este libro parece tener {numero(sugerencia.paginas)} páginas con {contar(sugerencia.partidas_por_pagina, 'partida')} en cada una.
          </p>
          <Button variant="secondary" className="shrink-0" onClick={() => onAjustar(sugerencia)}>Usar esa capacidad</Button>
        </div>
      )}

      <div className={`${panel} space-y-3`}>
        <h2 className={titulo}>
          {estaCompleto(libro) ? 'Libro completo' : `Faltan ${contar(vacios(libro), 'partida')} en ${contar(sinNada.length + aMedias.length, 'página')}`}
        </h2>
        <dl className="flex flex-wrap gap-x-8 gap-y-2 text-base text-texto dark:text-slate-100 [&_dt]:text-sm [&_dt]:text-gris dark:[&_dt]:text-slate-400">
          <div><dt>Capacidad</dt><dd>{contar(libro.paginas, 'página')} de {contar(k, 'partida')}</dd></div>
          <div><dt>Lugares ocupados</dt><dd>{numero(capacidad(libro) - vacios(libro))} de {numero(capacidad(libro))}</dd></div>
          <div><dt>Apertura</dt><dd>{fechaDMY(libro.fecha_apertura) || '—'}</dd></div>
          {libro.fecha_cierre && <div><dt>Cierre</dt><dd>{fechaDMY(libro.fecha_cierre)}</dd></div>}
          <div><dt>Estado</dt><dd>{oracion(libro.estado)}</dd></div>
        </dl>
        {sinNada.length > 0 && (
          <div className="text-base text-texto dark:text-slate-100">
            <h3 className="font-semibold">Páginas sin ninguna partida ({numero(sinNada.length)})</h3>
            <p className="max-h-32 overflow-y-auto max-w-[80ch]">{rangos(sinNada.map((p) => p.pagina))}</p>
          </div>
        )}
        {aMedias.length > 0 && (
          <div className="text-base text-texto dark:text-slate-100">
            <h3 className="font-semibold">Páginas a medias ({numero(aMedias.length)})</h3>
            <p className="max-h-32 overflow-y-auto max-w-[80ch]">{rangos(aMedias.map((p) => p.pagina))}</p>
          </div>
        )}
      </div>

      <div className={`${panel} space-y-4`}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className={titulo}>Páginas del libro</h2>
          <label className="min-h-9 flex items-center gap-2 text-base text-texto dark:text-slate-100 cursor-pointer">
            <input type="checkbox" checked={soloFaltantes} onChange={(e) => setSoloFaltantes(e.target.checked)} className="w-4 h-4 accent-azul" />
            Ver solo las que tienen faltantes
          </label>
        </div>
        <p aria-live="polite" className="sticky top-16 z-10 px-3 py-2 rounded-lg bg-cielo dark:bg-slate-800 text-base text-texto dark:text-slate-100">
          {actual ? (
            <>
              <strong>Página {actual.pagina}.</strong>{' '}
              {actual.registradas ? `Partidas ${porPagina.get(actual.pagina)!.map((r) => r.partida + (r.folio === String(actual.pagina) ? '' : ` (folio ${r.folio})`)).join(', ')}.` : 'Sin partidas registradas.'}{' '}
              {actual.faltan > 0 && `Falta${actual.faltan === 1 ? '' : 'n'} ${actual.faltan}.`}
              {actual.registradas > k && `Tiene ${actual.registradas - k} de más: revise si alguna es de otra página.`}
            </>
          ) : 'Cada raya de color es una partida registrada y cada raya clara, una que falta. Toque una página para ver sus partidas.'}
        </p>
        <div className="grid grid-cols-[repeat(auto-fill,minmax(2.75rem,1fr))] gap-1.5">
          {paginas.filter((p) => !soloFaltantes || p.faltan > 0).map((p) => (
            <button key={p.pagina} type="button" onClick={() => setElegida(p.pagina)} aria-pressed={elegida === p.pagina}
              aria-label={`Página ${p.pagina}: ${p.faltan ? `faltan ${p.faltan}` : 'completa'}${p.registradas > k ? `, ${p.registradas - k} de más` : ''}`}
              className={`h-16 p-1 flex flex-col rounded-sm border cursor-pointer ${elegida === p.pagina ? 'border-azul dark:border-blue-300 ring-2 ring-azul dark:ring-blue-300' : 'border-linea dark:border-slate-700 hover:border-borde-campo'}`}>
              <span className="w-full flex justify-between text-xs leading-4 tabular-nums text-texto dark:text-slate-200">
                {p.pagina}{p.registradas > k && <span className="font-bold">+{p.registradas - k}</span>}
              </span>
              <span className={`flex-1 w-full flex flex-col ${k > 6 ? '' : 'gap-0.5'} ${color}`}>
                {Array.from({ length: k }, (_, i) => (
                  <span key={i} className={`flex-1 rounded-[1px] ${i < p.registradas ? 'bg-current' : 'bg-azul-suave/60 dark:bg-slate-700/70'}`} />
                ))}
              </span>
            </button>
          ))}
        </div>
      </div>

      {fuera.length > 0 && (
        <div className={`${panel} space-y-2`}>
          <h2 className={titulo}>Registros fuera del libro</h2>
          <p className="text-base text-gris dark:text-slate-400 max-w-[75ch]">
            Su folio no es ninguna de las {numero(libro.paginas)} páginas. Puede estar mal escrito, o el libro tiene más páginas.
          </p>
          <ul className="max-h-60 overflow-y-auto flex flex-wrap gap-x-6 gap-y-1 text-base text-texto dark:text-slate-100">
            {fuera.map((r) => <li key={`${r.folio}/${r.partida}`}>Folio {r.folio}, partida {r.partida}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
};

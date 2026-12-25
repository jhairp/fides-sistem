import React, { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CalendarPlus, MapPin, MessageCircle, Phone } from 'lucide-react';
import { CarruselFotos } from '../../components/common/CarruselFotos';
import { urlFoto } from '../../services/api';
import { nombrePropio, oracion } from '../../utils/texto';
import { bs } from '../eventos/calendario';
import { VisorFotos } from './components/VisorFotos';
import { useCapillasPublicas } from './useCapillasPublicas';
import { direccionLegible, horariosPorDias, urlMapa } from './textos';
import { Cargando } from '../../components/common/Cargando';

const EN_MOSAICO = 5;
/** Lugar de cada foto en la cuadrícula de 4 × 2, según cuántas hay (la portada ocupa la mitad, o todo si es la única). */
const lugar = (i: number, n: number) => {
  if (n === 1) return 'col-span-4 row-span-2';
  if (i === 0 || n === 2) return 'col-span-2 row-span-2';
  return n === 3 || (n === 4 && i === 1) ? 'col-span-2' : '';
};

const Reservar: React.FC<{ id: string }> = ({ id }) => (
  <Link to={`/calendario/${id}/reservar`}
    className="w-full min-h-14 inline-flex items-center justify-center gap-2.5 rounded-xl bg-azul hover:bg-azul-fuerte text-white text-xl font-bold transition-colors">
    <CalendarPlus className="w-6 h-6" /> Reservar misa
  </Link>
);

const datoCls = 'min-h-11 flex items-center gap-3 text-base font-medium hover:underline underline-offset-4';

/** Página de una capilla para los feligreses: fotos, horarios, precios, contacto y el botón para reservar. */
export const CapillaPublicaFeature: React.FC = () => {
  const { id } = useParams();
  const { capillas, fallo } = useCapillasPublicas();
  const [foto, setFoto] = useState<number | null>(null);
  const c = capillas?.find((x) => x.id === id);

  const volver = (
    <Link to="/calendario" className="min-h-11 inline-flex items-center gap-2 text-base font-semibold text-azul dark:text-blue-300 hover:underline underline-offset-4">
      <ArrowLeft className="w-5 h-5" /> Todas las capillas
    </Link>
  );
  if (!c) {
    return (
      <div className="max-w-6xl mx-auto space-y-3">
        {volver}
        {!capillas ? <Cargando texto="Cargando capilla…" /> : <p role="status" className="text-base text-gris dark:text-slate-400">
          {fallo ? 'No se pudo cargar la capilla. Revisa tu conexión y recarga la página.' : 'Esta capilla no recibe reservas en línea por ahora.'}
        </p>}
      </div>
    );
  }

  const nombre = nombrePropio(c.nombre);
  const horarios = horariosPorDias(c.horas_misa);
  const precios = c.ofertas.filter((o) => Number(o.precio) > 0);
  const visibles = c.fotos.slice(0, EN_MOSAICO);

  return (
    <div className="max-w-6xl mx-auto pb-24 lg:pb-0">
      {volver}

      {c.fotos.length > 0 && (
        <>
          <CarruselFotos fotos={c.fotos} nombre={nombre} onFoto={setFoto} className="sm:hidden mt-2 -mx-4 aspect-[4/3]" />
          <div className="hidden sm:grid grid-cols-4 grid-rows-2 gap-2 mt-2 h-[min(56vh,480px)] rounded-2xl overflow-hidden">
            {visibles.map((f, i) => (
              <button key={f} type="button" onClick={() => setFoto(i)} aria-label={`Ver la foto ${i + 1} de ${c.fotos.length} completa`}
                className={`relative min-h-0 cursor-zoom-in bg-ingreso dark:bg-slate-800 focus-visible:-outline-offset-4 ${lugar(i, visibles.length)}`}>
                <img src={urlFoto(f)} alt="" className="absolute inset-0 w-full h-full object-cover" />
                {i === EN_MOSAICO - 1 && c.fotos.length > EN_MOSAICO && (
                  <span className="absolute inset-0 grid place-items-center bg-black/50 text-white text-2xl font-bold">+{c.fotos.length - EN_MOSAICO}</span>
                )}
              </button>
            ))}
          </div>
        </>
      )}

      <div className="mt-6 grid lg:grid-cols-[minmax(0,1fr)_340px] gap-8 lg:gap-12 items-start">
        <div className="space-y-8">
          <div>
            <h1 className="font-titulo text-[32px] sm:text-[40px] leading-[1.05] font-extrabold tracking-tight text-balance">{nombre}</h1>
            {c.parroquia_nombre && <p className="mt-1.5 text-lg text-gris dark:text-slate-400">{nombrePropio(c.parroquia_nombre)}</p>}
          </div>

          {horarios.length > 0 && (
            <section>
              <h2 className="font-titulo text-2xl font-extrabold">Horarios de misa</h2>
              <dl className="mt-3 space-y-4">
                {horarios.map((h) => (
                  <div key={h.dias}>
                    <dt className="text-base font-semibold">{h.dias}</dt>
                    <dd className="mt-1.5 flex flex-wrap gap-2">
                      {h.horas.map((x) => <span key={x} className="px-3 py-1.5 rounded-lg bg-cielo dark:bg-slate-800 text-base tabular-nums">{x}</span>)}
                    </dd>
                  </div>
                ))}
              </dl>
              <p className="mt-3 text-sm text-gris dark:text-slate-400">En el calendario verás qué horas siguen libres cada día.</p>
            </section>
          )}

          {precios.length > 0 && (
            <section>
              <h2 className="font-titulo text-2xl font-extrabold">Precios</h2>
              <ul className="mt-2 max-w-md divide-y divide-linea dark:divide-slate-800">
                {precios.map((o) => (
                  <li key={o.id} className="py-2.5 flex justify-between gap-4 text-base">
                    <span>{oracion(o.tipo_nombre)}</span><span className="font-semibold tabular-nums">{bs(o.precio)}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <aside className="lg:sticky lg:top-20 space-y-3">
          <div className="hidden lg:block"><Reservar id={c.id} /></div>
          <a href={urlMapa(c)} target="_blank" rel="noopener noreferrer" className={datoCls}>
            <MapPin className="w-5 h-5 shrink-0 text-azul dark:text-blue-300" />{c.direccion ? direccionLegible(c.direccion) : 'Ver en el mapa'}
          </a>
          <a href={`https://wa.me/${c.whatsapp}`} target="_blank" rel="noopener noreferrer" className={datoCls}>
            <MessageCircle className="w-5 h-5 shrink-0 text-azul dark:text-blue-300" />Escribir por WhatsApp
          </a>
          <a href={`tel:${c.telefono}`} className={datoCls}>
            <Phone className="w-5 h-5 shrink-0 text-azul dark:text-blue-300" />{c.telefono}
          </a>
        </aside>
      </div>

      {/* En teléfono el botón queda siempre a mano */}
      <div className="lg:hidden fixed inset-x-0 bottom-0 z-30 p-3 bg-white dark:bg-slate-900 border-t border-linea dark:border-slate-800"><Reservar id={c.id} /></div>

      {foto !== null && <VisorFotos fotos={c.fotos} nombre={nombre} inicial={foto} onClose={() => setFoto(null)} />}
    </div>
  );
};

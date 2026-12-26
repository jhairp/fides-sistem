import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowDown, ArrowUp, Award, BookMarked, CalendarCheck, Droplet, FileText, Flame, Heart, Search, TrendingDown, TrendingUp, Wine } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import type { AuditLog, EventoLiturgico } from '../../domain/types';
import { apiClient } from '../../services/api';
import { eventosService } from '../../services/eventos';
import { useAuth } from '../../hooks/useAuth';
import { nombrePropio, oracion } from '../../utils/texto';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { SinCapillaAviso } from '../../components/common/SinCapillaAviso';
import { bs, estiloTipo, hora, sumarDias, ymd } from '../eventos/calendario';
import { COLOR, fmt, type Serie } from './estilos';
import { BarrasMes, BarrasOrden, Dona, LineaAnios, type FilaAnio } from './graficos';
import { Cargando } from '../../components/common/Cargando';

type Sacramento = 'BAUTISMO' | 'COMUNION' | 'CONFIRMACION' | 'MATRIMONIO';
type GrupoIngreso = 'MISAS' | 'SACRAMENTOS' | 'CERTIFICADOS' | 'OTROS';

interface Estadisticas {
  anio: number;
  comparado_hasta: string;
  anios: number[];
  capillas: { id: string; nombre: string }[];
  totales: Record<'bautismos' | 'matrimonios' | 'comuniones' | 'confirmaciones' | 'anuladas' | 'libros' | 'libros_abiertos'
    | 'notas_marginales' | 'registradas_mes' | 'certificados_impresos', number>;
  por_mes: ({ mes: number } & Record<Sacramento, number>)[];
  anterior: Record<Sacramento, number>;
  por_anio: FilaAnio[];
  revisar: Record<'fecha_imposible' | 'sin_celebrante' | 'sin_certificador', number>;
  agenda: { celebraciones: { tipo: string; total: number }[]; solicitudes: number; pagos_parciales: number; por_cobrar: number | string };
  /** null si el rol no accede a contabilidad. */
  finanzas: null | {
    meses: { mes: number; ingresos: number | string; egresos: number | string }[];
    ingresos: number | string; egresos: number | string; ingresos_anterior: number | string; egresos_anterior: number | string;
    ingresos_por_grupo: Record<GrupoIngreso, number | string>;
  };
}

const SACRAMENTOS: (Serie & { clave: Sacramento })[] = [
  { clave: 'BAUTISMO', nombre: 'Bautismos', ...COLOR.azul },
  { clave: 'CONFIRMACION', nombre: 'Confirmaciones', ...COLOR.marino },
  { clave: 'MATRIMONIO', nombre: 'Matrimonios', ...COLOR.celeste },
  { clave: 'COMUNION', nombre: 'Primeras comuniones', ...COLOR.claro },
];
const GRUPOS: (Serie & { clave: GrupoIngreso })[] = [
  { clave: 'MISAS', nombre: 'Misas', ...COLOR.azul },
  { clave: 'OTROS', nombre: 'Colectas y otros', ...COLOR.marino },
  { clave: 'SACRAMENTOS', nombre: 'Sacramentos', ...COLOR.celeste },
  { clave: 'CERTIFICADOS', nombre: 'Certificados', ...COLOR.claro },
];
const FINANZAS: Serie[] = [
  { clave: 'ingresos', nombre: 'Ingresos', ...COLOR.azul },
  { clave: 'egresos', nombre: 'Egresos', ...COLOR.celeste },
];

const ROLES_GOBIERNO = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];
const tarjeta = 'p-4 sm:p-5 rounded-xl bg-white dark:bg-slate-900';
const tituloCls = 'font-titulo text-xl font-extrabold text-texto dark:text-slate-100';
const enlaceCls = 'min-h-9 inline-flex items-center text-sm font-semibold text-azul dark:text-blue-300 hover:underline underline-offset-4';
const seccionCls = 'font-titulo text-2xl font-extrabold text-texto dark:text-slate-100';
const selectCls = 'min-h-10 max-w-full px-3 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-base font-semibold text-texto dark:text-slate-100 cursor-pointer';
const vacioCls = 'py-8 text-center text-base text-gris dark:text-slate-400';

const VERBO: Partial<Record<AuditLog['accion'], string>> = {
  CREACION: 'creó',
  MODIFICACION: 'modificó',
  RECTIFICACION: 'rectificó',
  ANULACION: 'anuló',
  IMPRESION: 'imprimió',
};

const SACRAMENTO: Record<string, string> = {
  BAUTISMO: 'bautismo',
  MATRIMONIO: 'matrimonio',
  CONFIRMACION: 'confirmación',
  COMUNION: 'primera comunión',
};

/** La API envía «CAPILLA X · LIBRO 1 · FOLIO 2 · PARTIDA 3». */
const lugar = (ubicacion?: string) => {
  const [capilla, ...resto] = (ubicacion || '').split(' · ');
  return [nombrePropio(capilla), ...resto.map((r) => r.toLowerCase())].filter(Boolean).join(', ') || 'sin ubicación';
};

const saludo = (h: number) => (h < 12 ? 'Buenos días' : h < 19 ? 'Buenas tardes' : 'Buenas noches');

/** Bolivianos sin centavos, para las cifras grandes y las leyendas. */
const bsCorto = (n: number | string) => `Bs ${Math.round(Number(n)).toLocaleString('es-BO')}`;

/** Indicador del año con su variación frente al mismo período del año anterior. */
const Indicador: React.FC<{ rotulo: string; valor: string; icono: LucideIcon; ruta: string; nota?: string; actual?: number; previo?: number; previoTexto?: string; periodo?: string }> = (p) => {
  const cambio = p.previo ? Math.round((((p.actual ?? 0) - p.previo) / p.previo) * 100) : null;
  const Flecha = (cambio ?? 0) < 0 ? ArrowDown : ArrowUp;
  return (
    <Link to={p.ruta} className={`${tarjeta} flex flex-col hover:bg-cielo dark:hover:bg-slate-800 transition-colors`}>
      <span className="flex items-start justify-between gap-2">
        <span className="text-base font-semibold">{p.rotulo}</span>
        <span className="w-10 h-10 grid place-items-center shrink-0 rounded-lg bg-cielo dark:bg-slate-800 text-azul dark:text-blue-300"><p.icono className="w-5 h-5" /></span>
      </span>
      <span className="mt-1 font-titulo text-[28px] leading-tight font-extrabold lining-nums">{p.valor}</span>
      <span className="mt-auto pt-2 text-sm text-gris dark:text-slate-400">
        {p.nota ?? (cambio === null ? `Sin registros ${p.periodo} para comparar` : (
          <>
            {cambio !== 0 && <Flecha aria-hidden="true" className="inline w-3.5 h-3.5 mr-0.5 -mt-0.5" />}
            <strong className="font-semibold text-texto dark:text-slate-100">{cambio === 0 ? 'Igual' : `${cambio > 0 ? '+' : '−'}${fmt(Math.abs(cambio))} %`}</strong> frente a {p.previoTexto ?? fmt(p.previo ?? 0)} {p.periodo}
          </>
        ))}
      </span>
    </Link>
  );
};

export const DashboardFeature: React.FC = () => {
  const { user } = useAuth();
  const esGobierno = !!user && (user.is_superuser || ROLES_GOBIERNO.includes(user.role || ''));

  const [anio, setAnio] = useState(() => new Date().getFullYear());
  const [capilla, setCapilla] = useState('');
  const [intento, setIntento] = useState(0);
  const [stats, setStats] = useState<Estadisticas | null>(null);
  // Clave de la última respuesta: mientras no coincide con los filtros, se atenúan las cifras anteriores
  const clave = `${anio}|${capilla}|${intento}`;
  const [resuelta, setResuelta] = useState({ clave: '', error: false });
  const [eventos, setEventos] = useState<EventoLiturgico[] | null>(null);
  const [movimientos, setMovimientos] = useState<AuditLog[] | null>(null);

  useEffect(() => {
    let vivo = true;
    apiClient.get('/sacramentos/estadisticas/', { params: { anio, capilla: capilla || undefined } })
      .then((r) => { if (vivo) { setStats(r.data); setResuelta({ clave, error: false }); } })
      .catch(() => { if (vivo) setResuelta({ clave, error: true }); });
    return () => { vivo = false; };
  }, [anio, capilla, clave]);

  useEffect(() => {
    let vivo = true;
    const hoy = new Date();
    eventosService.listar(ymd(hoy), ymd(sumarDias(hoy, 14)), capilla)
      .then((e) => vivo && setEventos(e.filter((x) => x.estado === 'PROGRAMADO' && new Date(x.fecha_hora_fin) >= hoy).slice(0, 5)))
      .catch(() => vivo && setEventos([]));
    if (esGobierno) {
      apiClient.get('/sacramentos/auditorias/', { params: { page_size: 6, modulo: 'PARTIDAS', capilla: capilla || undefined } })
        .then((r) => vivo && setMovimientos(r.data.results || []))
        .catch(() => vivo && setMovimientos([]));
    }
    return () => { vivo = false; };
  }, [esGobierno, capilla]);

  const ahora = new Date();
  const nombre = nombrePropio(user?.persona?.nombres) || user?.username;
  const cargando = resuelta.clave !== clave;

  const encabezado = (
    <FeatureHeader
      title={`${saludo(ahora.getHours())}${nombre ? `, ${nombre}` : ''}`}
      description={`Hoy es ${ahora.toLocaleDateString('es-BO', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}.`}
      action={(
        <>
          {stats && (
            <select aria-label="Año" value={anio} onChange={(e) => setAnio(Number(e.target.value))} className={selectCls}>
              {stats.anios.map((a) => <option key={a} value={a}>{a}</option>)}
            </select>
          )}
          {stats && stats.capillas.length > 1 && (
            <select aria-label="Capilla" value={capilla} onChange={(e) => setCapilla(e.target.value)} className={selectCls}>
              <option value="">Todas las capillas</option>
              {stats.capillas.map((c) => <option key={c.id} value={c.id}>{nombrePropio(c.nombre)}</option>)}
            </select>
          )}
          <Link to="/busqueda-sacramentos" className="min-h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-azul hover:bg-azul-fuerte text-white text-base font-semibold transition-colors">
            <Search className="w-4 h-4" /> Buscar partidas
          </Link>
        </>
      )}
    />
  );

  const fallo = !cargando && resuelta.error && (
    <div role="alert" className={`${tarjeta} flex flex-wrap items-center justify-between gap-3 text-base`}>
      No se pudieron cargar las cifras.
      <button type="button" onClick={() => setIntento((n) => n + 1)} className={`${enlaceCls} cursor-pointer`}>Reintentar</button>
    </div>
  );

  if (!stats) {
    return (
      <div className="space-y-4">
        {encabezado}
        <SinCapillaAviso />
        {fallo || <Cargando />}
      </div>
    );
  }

  const { totales: t, finanzas: f, agenda, revisar } = stats;
  const delAnio = (s: Sacramento) => stats.por_mes.reduce((n, m) => n + m[s], 0);
  const partidasAnio = SACRAMENTOS.reduce((n, s) => n + delAnio(s.clave), 0);
  const partidasPrevias = SACRAMENTOS.reduce((n, s) => n + stats.anterior[s.clave], 0);
  const celebradas = agenda.celebraciones.reduce((n, c) => n + c.total, 0);
  // El año en curso se compara hasta el mismo día; uno terminado, completo
  const periodo = stats.anio === ahora.getFullYear()
    ? `hasta el ${new Date(`${stats.comparado_hasta}T00:00`).toLocaleDateString('es-BO', { day: 'numeric', month: 'short', year: 'numeric' })}`
    : `en ${stats.anio - 1}`;
  const archivo = [
    { rotulo: 'Bautismos', valor: t.bautismos, icono: Droplet, ruta: '/bautismos' },
    { rotulo: 'Primeras comuniones', valor: t.comuniones, icono: Wine, ruta: '/comuniones' },
    { rotulo: 'Confirmaciones', valor: t.confirmaciones, icono: Flame, ruta: '/confirmaciones' },
    { rotulo: 'Matrimonios', valor: t.matrimonios, icono: Heart, ruta: '/matrimonios' },
    { rotulo: 'Notas marginales', valor: t.notas_marginales, icono: FileText, ruta: '/notas' },
    { rotulo: 'Libros', valor: t.libros, icono: BookMarked, ruta: '/libros' },
  ];
  const vigentes = t.bautismos + t.comuniones + t.confirmaciones + t.matrimonios;
  const porRevisar = [
    { rotulo: 'Sin sacerdote que certifica', valor: revisar.sin_certificador },
    { rotulo: 'Sin sacerdote celebrante', valor: revisar.sin_celebrante },
    { rotulo: 'Con fecha imposible', valor: revisar.fecha_imposible, nota: 'Anterior a 1900 o futura. No entran en los gráficos.' },
  ];
  const celebracionesTarjeta = (
    <section className={tarjeta}>
      <h3 className={`${tituloCls} mb-4`}>Celebraciones por tipo</h3>
      <BarrasOrden filas={agenda.celebraciones.slice(0, 6).map((c) => ({ nombre: oracion(c.tipo), valor: c.total }))} vacio={`Sin celebraciones en ${stats.anio}.`} />
    </section>
  );

  return (
    <div className="space-y-4">
      {encabezado}
      <SinCapillaAviso />
      {fallo}

      <div aria-busy={cargando} className={`space-y-4 transition-opacity ${cargando ? 'opacity-60' : ''}`}>
        <h2 className={seccionCls}>Actividad de {stats.anio}</h2>
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          <div className="grid grid-cols-1 min-[420px]:grid-cols-2 gap-4">
            <Indicador rotulo="Partidas" valor={fmt(partidasAnio)} icono={BookMarked} ruta="/busqueda-sacramentos" actual={partidasAnio} previo={partidasPrevias} periodo={periodo} />
            <Indicador
              rotulo="Celebraciones" valor={fmt(celebradas)} icono={CalendarCheck} ruta="/eventos"
              nota={agenda.celebraciones[0] ? `La más frecuente: ${oracion(agenda.celebraciones[0].tipo).toLowerCase()}` : 'Sin eventos en la agenda'}
            />
            {f ? (
              <>
                <Indicador rotulo="Ingresos" valor={bsCorto(f.ingresos)} icono={TrendingUp} ruta="/contabilidad" actual={Number(f.ingresos)} previo={Number(f.ingresos_anterior)} previoTexto={bsCorto(f.ingresos_anterior)} periodo={periodo} />
                <Indicador rotulo="Egresos" valor={bsCorto(f.egresos)} icono={TrendingDown} ruta="/contabilidad" actual={Number(f.egresos)} previo={Number(f.egresos_anterior)} previoTexto={bsCorto(f.egresos_anterior)} periodo={periodo} />
              </>
            ) : (
              <>
                <Indicador rotulo="Digitadas este mes" valor={fmt(t.registradas_mes)} icono={FileText} ruta="/busqueda-sacramentos" nota="Partidas nuevas, sin contar importaciones" />
                <Indicador rotulo="Certificados impresos" valor={fmt(t.certificados_impresos)} icono={Award} ruta="/busqueda-sacramentos" nota="Desde el sistema, todos los años" />
              </>
            )}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <section className={tarjeta}>
              <h3 className={`${tituloCls} mb-3`}>Partidas por sacramento</h3>
              <Dona partes={SACRAMENTOS.map((s) => ({ ...s, valor: delAnio(s.clave) }))} vacio={`Sin partidas en ${stats.anio}.`} />
            </section>
            {f ? (
              <section className={tarjeta}>
                <h3 className={`${tituloCls} mb-3`}>Origen de los ingresos</h3>
                <Dona partes={GRUPOS.map((g) => ({ ...g, valor: Number(f.ingresos_por_grupo[g.clave]) }))} formato={bsCorto} vacio={`Sin ingresos en ${stats.anio}.`} />
              </section>
            ) : celebracionesTarjeta}
          </div>
        </div>

        {f && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <section className={`${tarjeta} lg:col-span-2`}>
              <div className="flex flex-wrap items-baseline justify-between gap-x-4 mb-3">
                <h3 className={tituloCls}>Ingresos y egresos por mes</h3>
                <p className="text-base text-gris dark:text-slate-400">Diferencia <strong className="font-semibold text-texto dark:text-slate-100">{bs(Number(f.ingresos) - Number(f.egresos))}</strong></p>
              </div>
              <BarrasMes titulo="Ingresos y egresos por mes" anio={stats.anio} series={FINANZAS} formato={bsCorto} vacio={`Sin movimientos contables en ${stats.anio}.`}
                filas={f.meses.map((m) => ({ mes: m.mes, ingresos: Number(m.ingresos), egresos: Number(m.egresos) }))} />
            </section>
            {celebracionesTarjeta}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <section className={`${tarjeta} lg:col-span-2`}>
            <h3 className={`${tituloCls} mb-3`}>Partidas por mes</h3>
            <BarrasMes titulo="Partidas por mes" anio={stats.anio} series={SACRAMENTOS} filas={stats.por_mes} apiladas vacio={`Sin partidas en ${stats.anio}.`} />
          </section>
          <section className={tarjeta}>
            <div className="flex items-center justify-between gap-3 mb-2">
              <h3 className={tituloCls}>Próximos eventos</h3>
              <Link to="/eventos" className={enlaceCls}>Ver todos</Link>
            </div>
            {(agenda.solicitudes > 0 || agenda.pagos_parciales > 0) && (
              <p className="mb-2 p-3 rounded-lg bg-cielo dark:bg-slate-800 text-base">
                {[agenda.solicitudes > 0 && `Solicitudes sin pago: ${fmt(agenda.solicitudes)}`,
                  agenda.pagos_parciales > 0 && `Pagos parciales: ${fmt(agenda.pagos_parciales)}, por cobrar ${bs(agenda.por_cobrar)}`].filter(Boolean).join('. ')}.
              </p>
            )}
            {eventos?.length === 0 && <p className={vacioCls}>No hay eventos en los próximos 14 días.</p>}
            <ul className="divide-y divide-cielo dark:divide-slate-800">
              {eventos?.map((e) => {
                const inicio = new Date(e.fecha_hora_inicio);
                return (
                  <li key={e.id} className="py-2.5 flex items-center gap-3">
                    <span className="w-11 py-1.5 shrink-0 rounded-lg bg-cielo dark:bg-slate-800 text-center leading-none">
                      <span className="block font-titulo text-xl font-extrabold lining-nums">{inicio.getDate()}</span>
                      <span className="block text-xs text-gris dark:text-slate-400">{inicio.toLocaleDateString('es-BO', { month: 'short' }).replace('.', '')}</span>
                    </span>
                    <span className="min-w-0">
                      <span className="flex items-center gap-2 text-base font-semibold">
                        <span className={`w-2 h-2 shrink-0 rounded-full ${estiloTipo(e.tipo_codigo).punto}`} />
                        <span className="truncate">{nombrePropio(e.titulo)}</span>
                      </span>
                      <span className="block truncate text-sm text-gris dark:text-slate-400">{hora(e.fecha_hora_inicio)}, {nombrePropio(e.capilla_nombre)}</span>
                    </span>
                  </li>
                );
              })}
            </ul>
          </section>
        </div>

        <h2 className={`${seccionCls} pt-2`}>Archivo sacramental, todos los años</h2>
        <ul className="grid grid-cols-2 md:grid-cols-3 2xl:grid-cols-6 gap-3">
          {archivo.map(({ rotulo, valor, icono: Icono, ruta }) => (
            <li key={rotulo}>
              <Link to={ruta} className="h-full p-4 flex items-center gap-3 rounded-xl bg-white dark:bg-slate-900 hover:bg-cielo dark:hover:bg-slate-800 transition-colors">
                <span className="max-sm:hidden w-11 h-11 grid place-items-center shrink-0 rounded-t-full rounded-b-md bg-cielo dark:bg-slate-800 text-azul dark:text-blue-300">
                  <Icono className="w-5 h-5" />
                </span>
                <span className="min-w-0">
                  <span className="block font-titulo text-2xl leading-none font-extrabold lining-nums">{fmt(valor)}</span>
                  <span className="block mt-1 text-sm text-gris dark:text-slate-400">{rotulo}</span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <section className={`${tarjeta} lg:col-span-2`}>
            <h3 className={`${tituloCls} mb-3`}>Partidas por año</h3>
            <LineaAnios datos={stats.por_anio} series={SACRAMENTOS} />
          </section>
          <section className={tarjeta}>
            <h3 className={tituloCls}>Partidas por completar</h3>
            <p className="mt-1 text-sm text-gris dark:text-slate-400">De {fmt(vigentes)} partidas vigentes. Hay {fmt(t.anuladas)} anuladas aparte.</p>
            <ul className="mt-4 space-y-4">
              {porRevisar.map((r) => (
                <li key={r.rotulo}>
                  <span className="flex justify-between gap-3 text-base">
                    {r.rotulo}
                    <strong className="shrink-0 font-semibold tabular-nums">{fmt(r.valor)}</strong>
                  </span>
                  <svg aria-hidden="true" className="mt-1 block w-full h-2">
                    <rect width="100%" height="8" rx="4" className="fill-cielo dark:fill-slate-800" />
                    <rect width={`${vigentes ? (r.valor / vigentes) * 100 : 0}%`} height="8" rx="4" className={COLOR.azul.relleno} />
                  </svg>
                  {r.nota && <span className="block mt-1 text-sm text-gris dark:text-slate-400">{r.nota}</span>}
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>

      {esGobierno && (
        <section className={tarjeta}>
          <div className="flex items-center justify-between gap-3 mb-2">
            <h2 className={tituloCls}>Últimos cambios en partidas</h2>
            <Link to="/auditoria" className={enlaceCls}>Ver auditoría</Link>
          </div>
          {movimientos?.length === 0 && <p className={vacioCls}>Sin cambios registrados.</p>}
          <ul className="divide-y divide-cielo dark:divide-slate-800">
            {movimientos?.map((m) => (
              <li key={m.id} className="py-2.5 flex flex-col sm:flex-row sm:items-baseline sm:justify-between gap-x-6 gap-y-0.5">
                <span className="min-w-0 text-base">
                  <strong className="font-semibold">{m.usuario_username}</strong>{' '}
                  <span className={m.accion === 'ANULACION' ? 'text-anulada dark:text-rose-300' : ''}>{VERBO[m.accion] ?? oracion(m.accion).toLowerCase()}</span>{' '}
                  una partida de {SACRAMENTO[m.tipo_sacramento ?? ''] ?? (m.tipo_sacramento || '').toLowerCase()}
                  <span className="text-gris dark:text-slate-400"> ({lugar(m.ubicacion)})</span>
                </span>
                <time dateTime={m.created_at} className="shrink-0 text-sm text-gris dark:text-slate-400">
                  {new Date(m.created_at).toLocaleString('es-BO', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}
                </time>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
};

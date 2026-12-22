import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Ban, BookMarked, CalendarDays, Droplet, FileText, Heart, Search } from 'lucide-react';
import type { AuditLog, EventoLiturgico } from '../../domain/types';
import { apiClient } from '../../services/api';
import { eventosService } from '../../services/eventos';
import { useAuth } from '../../hooks/useAuth';
import { nombrePropio, oracion } from '../../utils/texto';
import { Logo } from '../../components/common/Logo';
import { SinCapillaAviso } from '../../components/common/SinCapillaAviso';
import { estiloTipo, hora, sumarDias, ymd } from '../eventos/calendario';
import { GraficoAnios, type FilaAnio } from './GraficoAnios';

interface Estadisticas {
  totales: { bautismos: number; matrimonios: number; anuladas: number; libros_abiertos: number; notas_marginales: number; registradas_mes: number };
  por_anio: FilaAnio[];
}

const ROLES_GOBIERNO = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];
const tarjeta = 'p-4 sm:p-5 rounded-xl bg-white dark:bg-slate-900';
const tituloCls = 'font-titulo text-xl font-extrabold text-texto dark:text-slate-100';
const enlaceCls = 'min-h-9 inline-flex items-center text-sm font-semibold text-azul dark:text-blue-300 hover:underline underline-offset-4';
const vacioCls = 'py-8 text-center text-base text-gris dark:text-slate-400';

const VERBO: Record<AuditLog['accion'], string> = {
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

export const DashboardFeature: React.FC = () => {
  const { user } = useAuth();
  const esGobierno = !!user && (user.is_superuser || ROLES_GOBIERNO.includes(user.role || ''));
  const esPersonal = !!user && user.role !== 'FELIGRES';

  const [stats, setStats] = useState<Estadisticas | null>(null);
  const [eventos, setEventos] = useState<EventoLiturgico[]>([]);
  const [movimientos, setMovimientos] = useState<AuditLog[]>([]);

  useEffect(() => {
    if (esPersonal) apiClient.get('/sacramentos/estadisticas/').then((r) => setStats(r.data)).catch(() => setStats(null));
    const hoy = new Date();
    eventosService.listar(ymd(hoy), ymd(sumarDias(hoy, 14)))
      .then((e) => setEventos(e.filter((x) => x.estado === 'PROGRAMADO' && new Date(x.fecha_hora_fin) >= hoy).slice(0, 6)))
      .catch(() => setEventos([]));
    if (esGobierno) {
      apiClient.get('/sacramentos/auditorias/', { params: { page_size: 6 } })
        .then((r) => setMovimientos(r.data.results || []))
        .catch(() => setMovimientos([]));
    }
  }, [esGobierno, esPersonal]);

  const t = stats?.totales;
  const fmt = (n?: number) => (n === undefined ? '—' : n.toLocaleString('es-BO'));
  const ahora = new Date();
  const nombre = nombrePropio(user?.persona?.nombres) || user?.username;
  const cifras = [
    { rotulo: 'Bautismos', valor: t?.bautismos, icono: Droplet, ruta: '/bautismos' },
    { rotulo: 'Matrimonios', valor: t?.matrimonios, icono: Heart, ruta: '/matrimonios' },
    { rotulo: 'Notas marginales', valor: t?.notas_marginales, icono: FileText, ruta: '/notas' },
    { rotulo: 'Libros abiertos', valor: t?.libros_abiertos, icono: BookMarked, ruta: '/libros' },
    { rotulo: 'Partidas anuladas', valor: t?.anuladas, icono: Ban, ruta: '/busqueda-sacramentos' },
  ];

  return (
    <div className="space-y-4">
      {/* Mismo arco y misma paloma que la pantalla de ingreso */}
      <section className="relative overflow-hidden rounded-xl bg-ingreso dark:bg-slate-900 px-5 py-6 sm:px-8 sm:pr-64">
        <h1 className="font-titulo text-2xl lg:text-[28px] leading-tight font-extrabold text-balance">
          {saludo(ahora.getHours())}{nombre ? `, ${nombre}` : ''}
        </h1>
        <p className="mt-1 text-base">
          Hoy es {ahora.toLocaleDateString('es-BO', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}.
        </p>
        {esPersonal && t && (
          <p className="mt-3 text-lg text-balance">
            {t.registradas_mes === 0
              ? 'Este mes todavía no se registraron partidas.'
              : <>Este mes se {t.registradas_mes === 1 ? 'registró' : 'registraron'} <strong className="font-bold">{fmt(t.registradas_mes)} {t.registradas_mes === 1 ? 'partida' : 'partidas'}</strong>.</>}
          </p>
        )}
        {esPersonal && (
          <div className="mt-4 flex flex-wrap gap-2">
            <Link to="/busqueda-sacramentos" className="min-h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-azul hover:bg-azul-fuerte text-white text-base font-semibold transition-colors">
              <Search className="w-4 h-4" /> Buscar partidas
            </Link>
            <Link to="/eventos" className="min-h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-white dark:bg-slate-800 hover:bg-bruma dark:hover:bg-slate-700 text-texto dark:text-slate-100 text-base font-semibold transition-colors">
              <CalendarDays className="w-4 h-4" /> Ver la agenda
            </Link>
          </div>
        )}
        <div aria-hidden="true" className="hidden sm:block absolute right-10 top-5 bottom-0 w-44 pt-3.5 px-3.5 rounded-t-full bg-blue-300 dark:bg-slate-800">
          <div className="h-full grid place-items-center rounded-t-full bg-white dark:bg-slate-900">
            <Logo variante="simbolo" alt="" className="w-20" />
          </div>
        </div>
      </section>

      <SinCapillaAviso />

      {esPersonal && (
        <ul className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-3">
          {cifras.map(({ rotulo, valor, icono: Icono, ruta }) => (
            <li key={rotulo} className="max-md:last:col-span-2">
              <Link to={ruta} className="h-full p-4 flex items-center gap-3.5 rounded-xl bg-white dark:bg-slate-900 hover:bg-cielo dark:hover:bg-slate-800 transition-colors">
                <span className="w-11 h-11 grid place-items-center shrink-0 rounded-t-full rounded-b-md bg-cielo dark:bg-slate-800 text-azul dark:text-blue-300">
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
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {esPersonal && (
          <section className={`${tarjeta} lg:col-span-2`}>
            <h2 className={`${tituloCls} mb-3`}>Partidas por año</h2>
            {stats ? <GraficoAnios datos={stats.por_anio} /> : <p className={vacioCls}>Cargando…</p>}
          </section>
        )}

        <section className={tarjeta}>
          <div className="flex items-center justify-between gap-3 mb-2">
            <h2 className={tituloCls}>Próximos eventos</h2>
            <Link to="/eventos" className={enlaceCls}>Ver todos</Link>
          </div>
          {eventos.length === 0 && <p className={vacioCls}>No hay eventos en los próximos 14 días.</p>}
          <ul className="divide-y divide-cielo dark:divide-slate-800">
            {eventos.map((e) => {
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

      {esGobierno && (
        <section className={tarjeta}>
          <div className="flex items-center justify-between gap-3 mb-2">
            <h2 className={tituloCls}>Últimos movimientos</h2>
            <Link to="/auditoria" className={enlaceCls}>Ver auditoría</Link>
          </div>
          {movimientos.length === 0 && <p className={vacioCls}>Sin movimientos registrados.</p>}
          <ul className="divide-y divide-cielo dark:divide-slate-800">
            {movimientos.map((m) => (
              <li key={m.id} className="py-2.5 flex flex-col sm:flex-row sm:items-baseline sm:justify-between gap-x-6 gap-y-0.5">
                <span className="min-w-0 text-base">
                  <strong className="font-semibold">{m.usuario_username}</strong>{' '}
                  <span className={m.accion === 'ANULACION' ? 'text-anulada dark:text-rose-300' : ''}>{VERBO[m.accion] ?? oracion(m.accion).toLowerCase()}</span>{' '}
                  una partida de {SACRAMENTO[m.tipo_sacramento] ?? (m.tipo_sacramento || '').toLowerCase()}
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

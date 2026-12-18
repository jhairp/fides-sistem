import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowUpRight, BarChart3, BookMarked, BookOpen, CalendarDays, ClipboardList, FileText, Heart, LayoutDashboard, Ban, PenLine,
} from 'lucide-react';
import type { AuditLog, EventoLiturgico } from '../../domain/types';
import { apiClient } from '../../services/api';
import { eventosService } from '../../services/eventos';
import { useAuth } from '../../hooks/useAuth';
import { SinCapillaAviso } from '../../components/common/SinCapillaAviso';
import { estiloTipo, hora, sumarDias, ymd } from '../eventos/calendario';
import { GraficoAnios, type FilaAnio } from './GraficoAnios';

interface Estadisticas {
  totales: { bautismos: number; matrimonios: number; anuladas: number; libros_abiertos: number; notas_marginales: number; registradas_mes: number };
  por_anio: FilaAnio[];
}

const ROLES_GOBIERNO = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];
const tarjeta = 'p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-sm';
const tituloCls = 'text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-2';

export const DashboardFeature: React.FC = () => {
  const navigate = useNavigate();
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
  const kpis = [
    { label: 'Bautismos', value: fmt(t?.bautismos), icon: BookOpen, color: 'from-blue-500 to-indigo-600', ruta: '/bautismos' },
    { label: 'Matrimonios', value: fmt(t?.matrimonios), icon: Heart, color: 'from-rose-500 to-rose-600', ruta: '/matrimonios' },
    { label: 'Notas marginales', value: fmt(t?.notas_marginales), icon: FileText, color: 'from-amber-500 to-orange-600', ruta: '/notas' },
    { label: 'Libros abiertos', value: fmt(t?.libros_abiertos), icon: BookMarked, color: 'from-emerald-500 to-teal-600', ruta: '/libros' },
    { label: 'Registradas este mes', value: fmt(t?.registradas_mes), icon: PenLine, color: 'from-sky-500 to-blue-600', ruta: '/busqueda-sacramentos' },
    { label: 'Anuladas', value: fmt(t?.anuladas), icon: Ban, color: 'from-slate-500 to-slate-700', ruta: '/busqueda-sacramentos' },
  ];

  return (
    <div className="space-y-4">
      <div className="p-4 sm:p-5 rounded-2xl bg-gradient-to-r from-blue-900 via-blue-800 to-slate-900 text-white shadow-md">
        <h2 className="text-sm sm:text-base font-bold flex items-center gap-2"><LayoutDashboard className="w-4 h-4" /> Bienvenido{user?.username ? `, ${user.username}` : ''}</h2>
        <p className="text-[11px] text-blue-200/80 mt-0.5">
          {new Date().toLocaleDateString('es-BO', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })} · Las cifras corresponden a las capillas de su jurisdicción.
        </p>
      </div>

      <SinCapillaAviso />

      {esPersonal && (
        <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
          {kpis.map((k, i) => {
            const Icon = k.icon;
            return (
              <motion.button
                key={k.label}
                onClick={() => navigate(k.ruta)}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.05 }}
                className={`${tarjeta} text-left flex items-center justify-between hover:border-blue-400 transition-colors cursor-pointer`}
              >
                <div>
                  <p className="text-[10px] font-semibold text-slate-400 uppercase tracking-wide">{k.label}</p>
                  <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-0.5">{k.value}</h3>
                </div>
                <div className={`p-2.5 rounded-xl bg-gradient-to-br ${k.color} text-white shadow-sm`}><Icon className="w-4 h-4" /></div>
              </motion.button>
            );
          })}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {esPersonal && (
          <div className={`${tarjeta} lg:col-span-2`}>
            <h3 className={`${tituloCls} mb-2`}><BarChart3 className="w-3.5 h-3.5 text-blue-600" /> Partidas por año (últimos años con registros)</h3>
            {stats ? <GraficoAnios datos={stats.por_anio} /> : <p className="py-10 text-center text-[11px] text-slate-400">Cargando...</p>}
          </div>
        )}

        <div className={tarjeta}>
          <div className="flex items-center justify-between mb-3">
            <h3 className={tituloCls}><CalendarDays className="w-3.5 h-3.5 text-blue-600" /> Próximos eventos</h3>
            <button onClick={() => navigate('/eventos')} className="text-[10px] font-bold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-0.5 uppercase cursor-pointer">
              Calendario <ArrowUpRight className="w-3 h-3" />
            </button>
          </div>
          {eventos.length === 0 && <p className="py-6 text-center text-[11px] text-slate-400">Sin eventos en los próximos 14 días.</p>}
          <div className="space-y-2">
            {eventos.map((e) => (
              <div key={e.id} className="flex items-center gap-2.5">
                <span className={`w-1.5 self-stretch rounded-full ${estiloTipo(e.tipo_codigo).punto}`} />
                <div className="min-w-0">
                  <p className="text-[11px] font-bold text-slate-900 dark:text-slate-100 uppercase truncate">{e.titulo}</p>
                  <p className="text-[10px] text-slate-500">
                    {new Date(e.fecha_hora_inicio).toLocaleDateString('es-BO', { weekday: 'short', day: 'numeric', month: 'short' })} · {hora(e.fecha_hora_inicio)} · {e.capilla_nombre}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {esGobierno && (
        <div className={tarjeta}>
          <div className="flex items-center justify-between mb-3">
            <h3 className={tituloCls}><ClipboardList className="w-3.5 h-3.5 text-blue-600" /> Últimos movimientos</h3>
            <button onClick={() => navigate('/auditoria')} className="text-[10px] font-bold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-0.5 uppercase cursor-pointer">
              Ver auditoría <ArrowUpRight className="w-3 h-3" />
            </button>
          </div>
          {movimientos.length === 0 && <p className="py-4 text-center text-[11px] text-slate-400">Sin movimientos registrados.</p>}
          <div className="divide-y divide-blue-50 dark:divide-slate-800">
            {movimientos.map((m) => (
              <div key={m.id} className="py-2 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[11px]">
                <span className="font-mono text-slate-500">{new Date(m.created_at).toLocaleString('es-BO')}</span>
                <span className="font-bold uppercase">{m.usuario_username}</span>
                <span className="px-1.5 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-[9px] font-black">{m.accion}</span>
                <span className="text-slate-600 dark:text-slate-300 uppercase truncate">{m.tipo_sacramento} · {m.ubicacion}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

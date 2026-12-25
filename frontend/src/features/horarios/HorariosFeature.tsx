import React, { useCallback, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, Clock, Plus } from 'lucide-react';
import type { BloqueoCalendario, Capilla, Disponibilidad, EventoLiturgico, HorarioAtencion, HorarioMisa, TipoEventoCapilla } from '../../domain/types';
import { institucionService } from '../../services/institucion';
import { eventosService, horariosService, tiposEventoService } from '../../services/eventos';
import { mensajeErrorApi } from '../../services/bautismos';
import { useAuth } from '../../hooks/useAuth';
import { useActionAlert } from '../../hooks/useActionAlert';
import type { ActionOverlayType } from '../../components/common/ActionOverlay';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { EventoDetalleModal } from '../eventos/EventoModales';
import { MESES, lunes as lunesDe, sumarDias, ymd } from '../eventos/calendario';
import { ESTILO_CELDA, LEYENDA, piezasSemana, rangoHoras } from './horarios';
import type { Pieza } from './horarios';
import { SemanaHorarios } from './components/SemanaHorarios';
import { PanelBloqueos } from './components/PanelBloqueos';
import { PanelPermanente } from './components/PanelPermanente';
import { HorarioModal } from './modals/HorarioModal';
import type { Clase, ModoModal } from './modals/HorarioModal';
import { Cargando } from '../../components/common/Cargando';
import { Transicion } from '../../components/common/Transicion';

type Vista = 'semana' | 'permanente' | 'bloqueos';
const ROLES_ADMIN = ['SUPERADMIN', 'ADMINISTRADOR'];

interface Semana {
  franjas: HorarioAtencion[];
  misas: HorarioMisa[];
  disp: Disponibilidad | null;
  eventos: EventoLiturgico[];
  bloqueos: BloqueoCalendario[];
}
const VACIA: Semana = { franjas: [], misas: [], disp: null, eventos: [], bloqueos: [] };

/**
 * Horarios por capilla en un calendario semanal: atención, descansos, misas fijas, bloqueos, eventos y espacios libres.
 * Solo ergonomía: el backend restringe a administración en todo y párroco/rector en sus capillas.
 */
export const HorariosFeature: React.FC = () => {
  const { user } = useAuth();
  const esAdmin = !!user && (user.is_superuser || ROLES_ADMIN.includes(user.role || ''));
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [capilla, setCapilla] = useState('');
  const [vista, setVista] = useState<Vista>('semana');
  const [lunes, setLunes] = useState(() => lunesDe(new Date()));
  const [semana, setSemana] = useState<Semana>(VACIA);
  const [ofertas, setOfertas] = useState<TipoEventoCapilla[]>([]);
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState<ModoModal | null>(null);
  const [detalle, setDetalle] = useState<EventoLiturgico | null>(null);
  const [version, setVersion] = useState(0);
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  useEffect(() => {
    const mias = new Set((user?.capillas || []).map((c) => c.id));
    institucionService.getCapillas()
      .then((c) => {
        const visibles = c.filter((x) => x.estado === 'ACTIVA' && (esAdmin || mias.has(x.id))).sort((a, b) => a.nombre.localeCompare(b.nombre));
        setCapillas(visibles);
        setCapilla((actual) => actual || visibles[0]?.id || '');
        if (!visibles.length) setLoading(false);
      })
      .catch(() => { setCapillas([]); setLoading(false); });
  }, [user, esAdmin]);

  const cargar = useCallback(() => {
    if (!capilla) return;
    const desde = ymd(lunes);
    const hasta = ymd(sumarDias(lunes, 6));
    Promise.all([
      horariosService.atencion(capilla),
      horariosService.misas(capilla),
      horariosService.disponibilidad(capilla, desde, hasta),
      eventosService.listar(desde, hasta, capilla),
      horariosService.bloqueos(desde, hasta, capilla),
    ])
      .then(([franjas, misas, disp, eventos, bloqueos]) => setSemana({ franjas, misas, disp, eventos, bloqueos }))
      .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CARGAR EL CALENDARIO'), 3000))
      .finally(() => setLoading(false));
  }, [capilla, lunes, triggerAlert]);

  useEffect(() => { cargar(); }, [cargar, version]);
  useEffect(() => {
    if (!capilla) return;
    tiposEventoService.ofertas(capilla, true)
      .then((o) => setOfertas(o.filter((x) => x.categoria === 'MISA')))
      .catch(() => setOfertas([]));
  }, [capilla]);

  const guardado = (tipo: ActionOverlayType, mensaje: string) => {
    triggerAlert(tipo, mensaje);
    setModal(null);
    setVersion((v) => v + 1);
  };

  const abrirPieza = (p: Pieza) => {
    if (p.clase === 'evento' && p.evento) setDetalle(p.evento);
    // Misa fija de un día concreto: se cancela solo ese día; la grilla se edita en "Horario permanente"
    if (p.clase === 'misa') cancelar(p.inicio, p.fin, `MISA ${p.etiqueta} CANCELADA`);
    const bloqueo = p.clase === 'bloqueo' && semana.bloqueos.find((b) => b.id === p.id);
    if (bloqueo) setModal({ tipo: 'bloqueo', fila: bloqueo });
  };

  const capillaNombre = capillas.find((c) => c.id === capilla)?.nombre || '';
  const domingo = sumarDias(lunes, 6);
  const titulo = `${lunes.getDate()} ${lunes.getMonth() !== domingo.getMonth() ? MESES[lunes.getMonth()].slice(0, 3) : ''} – ${domingo.getDate()} ${MESES[domingo.getMonth()]} ${domingo.getFullYear()}`;
  const nuevo = (clases: Clase[]) => {
    const d = new Date();
    d.setMinutes(d.getMinutes() < 30 ? 0 : 30, 0, 0);
    setModal({ tipo: 'nuevo', inicio: d, fin: new Date(d.getTime() + 3600000), conflictos: [], clases });
  };
  const cancelar = (inicio: Date, fin: Date, descripcion: string) =>
    setModal({ tipo: 'nuevo', inicio, fin, conflictos: [], clases: ['bloqueo'], descripcion });
  const cancelarFranja = (f: HorarioAtencion, dia: Date) => {
    const en = (h: string) => { const [hh, mm] = h.split(':').map(Number); const x = new Date(dia); x.setHours(hh, mm, 0, 0); return x; };
    cancelar(en(f.hora_inicio), en(f.hora_fin), f.clase === 'DESCANSO' ? 'DESCANSO CANCELADO' : 'ATENCIÓN CANCELADA');
  };

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="HORARIOS Y BLOQUEOS"
        icon={Clock}
        description="Horario permanente de cada capilla y, aparte, las cancelaciones de días u horarios concretos. Arrastre sobre el calendario para cancelar o bloquear."
        action={capilla ? (
          <button onClick={() => nuevo(vista === 'permanente' ? ['franja', 'misa'] : ['bloqueo'])} className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte text-white font-semibold text-sm flex items-center gap-2 cursor-pointer">
            <Plus className="w-4 h-4" /> {vista === 'permanente' ? 'Nuevo horario' : 'Nueva cancelación'}
          </button>
        ) : undefined}
      />

      <div className="flex flex-wrap items-center gap-2 p-2 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        {vista === 'semana' && (
          <>
            <div className="flex items-center gap-1">
              <button onClick={() => setLunes(sumarDias(lunes, -7))} className="p-2 rounded-xl hover:bg-blue-50 dark:hover:bg-slate-800 cursor-pointer" title="Semana anterior"><ChevronLeft className="w-4 h-4" /></button>
              <button onClick={() => setLunes(lunesDe(new Date()))} className="px-3 py-1.5 rounded-xl text-[11px] font-black text-blue-700 dark:text-blue-300 hover:bg-blue-50 dark:hover:bg-slate-800 cursor-pointer">Hoy</button>
              <button onClick={() => setLunes(sumarDias(lunes, 7))} className="p-2 rounded-xl hover:bg-blue-50 dark:hover:bg-slate-800 cursor-pointer" title="Semana siguiente"><ChevronRight className="w-4 h-4" /></button>
            </div>
            <h2 className="text-sm font-black text-slate-900 dark:text-slate-100 min-w-48">{titulo}</h2>
          </>
        )}
        <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-0.5 ml-auto">
          {([['semana', 'CALENDARIO'], ['permanente', 'HORARIO PERMANENTE'], ['bloqueos', 'CANCELACIONES Y BLOQUEOS']] as [Vista, string][]).map(([v, t]) => (
            <button key={v} onClick={() => setVista(v)} className={`px-3 py-1.5 rounded-lg text-[10px] font-black uppercase cursor-pointer transition-all ${vista === v ? 'bg-white dark:bg-slate-900 text-blue-700 dark:text-blue-300 shadow' : 'text-slate-500'}`}>{t}</button>
          ))}
        </div>
        <div className="min-w-56">
          <SelectBuscador value={capilla} onChange={setCapilla} placeholder="SELECCIONE UNA CAPILLA" opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))}
            className="w-full p-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-[11px] font-bold uppercase" />
        </div>
      </div>

      {vista === 'semana' && (
        <div className="flex flex-wrap items-center gap-1.5">
          {LEYENDA.map((l) => (
            <span key={l.clase} className="flex items-center gap-1.5 px-2 py-1 rounded-full text-[10px] font-black text-slate-500">
              <span className={`w-3 h-3 rounded border border-slate-200 dark:border-slate-700 ${ESTILO_CELDA[l.clase]}`} /> {l.texto}
            </span>
          ))}
          <span className="flex items-center gap-1.5 px-2 py-1 rounded-full text-[10px] font-black text-slate-500">
            <span className="w-3 h-3 rounded bg-rose-100 border border-rose-300" /> EVENTO PROGRAMADO (COLOR DEL TIPO)
          </span>
          {semana.disp && !semana.disp.configurado && (
            <span className="px-2 py-1 rounded-full text-[10px] font-black bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300">
              SIN HORARIO DE ATENCIÓN: LOS EVENTOS NO SE LIMITAN POR HORARIO
            </span>
          )}
        </div>
      )}

      <Transicion clave={vista}>
      {!capilla ? loading ? <Cargando texto="Cargando capillas…" /> : (
        <p className="p-12 text-center text-xs font-bold uppercase text-slate-500 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
          No tiene capillas asignadas.
        </p>
      ) : loading ? (
        <Cargando texto="Cargando calendario…" />
      ) : vista === 'semana' ? (
        <SemanaHorarios
          lunes={lunes}
          horas={rangoHoras(semana.franjas)}
          piezas={piezasSemana(semana.disp, semana.eventos)}
          franjas={semana.franjas}
          puedeEditar
          onPieza={abrirPieza}
          onFranja={cancelarFranja}
          onSeleccion={(inicio, fin, conflictos) => setModal({ tipo: 'nuevo', inicio, fin, conflictos, clases: ['bloqueo'] })}
        />
      ) : vista === 'permanente' ? (
        <PanelPermanente franjas={semana.franjas} misas={semana.misas} onNuevo={(c) => nuevo([c])}
          onFranja={(f) => setModal({ tipo: 'franja', fila: f })} onMisa={(m) => setModal({ tipo: 'misa', fila: m })} />
      ) : (
        <PanelBloqueos key={`${capilla}-${version}`} capilla={capilla} onEditar={(b) => setModal({ tipo: 'bloqueo', fila: b })} />
      )}
      </Transicion>

      {modal && (
        <HorarioModal modo={modal} capilla={capilla} capillaNombre={capillaNombre} esAdmin={esAdmin} franjas={semana.franjas}
          ofertas={ofertas} eventos={semana.eventos} onClose={() => setModal(null)} onGuardado={guardado} />
      )}
      {detalle && (
        <EventoDetalleModal evento={detalle} puedeEditar={false} puedeCancelar={false} ocupado={false}
          onClose={() => setDetalle(null)} onEditar={() => undefined} onCelebrado={() => undefined} onCancelar={() => undefined} />
      )}
    </div>
  );
};

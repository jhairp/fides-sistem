import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CalendarDays, ChevronLeft, ChevronRight, MapPin, MessageCircle, Phone } from 'lucide-react';
import type { CapillaPublica, SemanaPublica } from '../../domain/types';
import { guardarPendiente, publicoService, tomarPendiente } from '../../services/publico';
import { mensajeErrorApi } from '../../services/bautismos';
import { useAuth } from '../../hooks/useAuth';
import { useActionAlert } from '../../hooks/useActionAlert';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { lunes as lunesDe, sumarDias, ymd } from '../eventos/calendario';
import { inputCls } from '../partidas/utils';
import { SemanaPublicaGrid } from './components/SemanaPublicaGrid';
import { ReservaPublicaModal, type EspacioElegido, type SolicitudPublica } from './modals/ReservaPublicaModal';

/**
 * Calendario de misas y espacios libres por capilla. Se ve sin iniciar sesión; para reservar se exige cuenta de
 * feligrés y se vuelve al mismo espacio. La reserva queda como solicitud (no aparta el horario hasta pagar).
 */
export const CalendarioPublicoFeature: React.FC = () => {
  const { isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const esFeligres = user?.role === 'FELIGRES';
  const [capillas, setCapillas] = useState<CapillaPublica[]>([]);
  const [capillaId, setCapillaId] = useState('');
  const [lunes, setLunes] = useState(() => lunesDe(new Date()));
  const [semana, setSemana] = useState<SemanaPublica | null>(null);
  const [cargando, setCargando] = useState(true);
  const [espacio, setEspacio] = useState<EspacioElegido | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();
  const capilla = capillas.find((c) => c.id === capillaId);

  useEffect(() => {
    publicoService.capillas()
      .then((c) => {
        setCapillas(c);
        // Al volver de iniciar sesión se retoma el espacio elegido
        const pendiente = isAuthenticated ? tomarPendiente() : null;
        if (pendiente && c.some((x) => x.id === pendiente.capilla)) {
          const inicio = new Date(pendiente.inicio);
          setCapillaId(pendiente.capilla);
          setLunes(lunesDe(inicio));
          setEspacio({ inicio, tipo_evento_capilla: pendiente.tipo_evento_capilla, evento: pendiente.evento });
        } else if (c.length === 1) setCapillaId(c[0].id);
      })
      .catch(() => setCapillas([]))
      .finally(() => setCargando(false));
  }, [isAuthenticated]);

  const cargarSemana = useCallback(() => {
    if (!capillaId) return; // sin capilla la grilla no se muestra
    publicoService.semana(capillaId, ymd(lunes), ymd(sumarDias(lunes, 6)))
      .then(setSemana)
      .catch((err) => { setSemana(null); triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CARGAR LA SEMANA'), 3000); });
  }, [capillaId, lunes, triggerAlert]);
  useEffect(() => { cargarSemana(); }, [cargarSemana]);

  const elegir = (e: EspacioElegido) => {
    setError('');
    if (!isAuthenticated) {
      guardarPendiente({ capilla: capillaId, inicio: e.inicio.toISOString(), tipo_evento_capilla: e.tipo_evento_capilla, evento: e.evento });
      navigate('/login');
      return;
    }
    if (!esFeligres) {
      triggerAlert('error', 'EL PERSONAL REGISTRA LAS RESERVAS DESDE EVENTOS Y MISAS', 3000);
      return;
    }
    setEspacio(e);
  };

  const reservar = async (s: SolicitudPublica, texto: string) => {
    if (!capilla) return;
    // La ventana se abre en el clic para que el navegador no la bloquee
    const ventana = s.origen === 'WHATSAPP' ? window.open('', '_blank') : null;
    setEnviando(true);
    setError('');
    try {
      await publicoService.solicitar(s);
      if (ventana) ventana.location.href = `https://wa.me/${capilla.whatsapp}?text=${encodeURIComponent(texto)}`;
      setEspacio(null);
      triggerAlert('creado', 'SOLICITUD REGISTRADA: SE CONFIRMA AL PAGAR EN LA CAPILLA', 3000);
      cargarSemana();
    } catch (err) {
      ventana?.close();
      setError(mensajeErrorApi(err, 'NO SE PUDO REGISTRAR LA SOLICITUD'));
    } finally {
      setEnviando(false);
    }
  };

  const navBtn = 'p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer';
  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <FeatureHeader title="HORARIOS DE MISAS Y RESERVAS" icon={CalendarDays}
        description="Elige una capilla para ver sus misas y los espacios libres. Toca un espacio libre o una misa con lugar para reservar." />

      <div className="flex flex-wrap items-center gap-2 p-2 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <div className="w-full sm:w-72">
          <SelectBuscador value={capillaId} onChange={setCapillaId} className={`w-full ${inputCls}`} placeholder="ELIJA UNA CAPILLA"
            opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
        </div>
        <div className="flex items-center gap-1 sm:ml-auto text-[11px] font-black uppercase">
          <button className={navBtn} onClick={() => setLunes(sumarDias(lunes, -7))} title="SEMANA ANTERIOR"><ChevronLeft className="w-4 h-4" /></button>
          <button className="px-3 py-1.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer" onClick={() => setLunes(lunesDe(new Date()))}>HOY</button>
          <span className="px-2 text-slate-500">{lunes.toLocaleDateString('es-BO')} - {sumarDias(lunes, 6).toLocaleDateString('es-BO')}</span>
          <button className={navBtn} onClick={() => setLunes(sumarDias(lunes, 7))} title="SEMANA SIGUIENTE"><ChevronRight className="w-4 h-4" /></button>
        </div>
      </div>

      {capilla && (
        <div className="flex flex-wrap gap-3 px-2 text-[11px] font-bold uppercase text-slate-500">
          {capilla.direccion && <span className="flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> {capilla.direccion}</span>}
          {capilla.telefono && <span className="flex items-center gap-1"><Phone className="w-3.5 h-3.5" /> {capilla.telefono}</span>}
          <span className="flex items-center gap-1"><MessageCircle className="w-3.5 h-3.5" /> WHATSAPP {capilla.whatsapp}</span>
          <span className="flex items-center gap-2 sm:ml-auto">
            <span className="w-3 h-3 rounded border-2 border-dashed border-emerald-400" /> LIBRE
            <span className="w-3 h-3 rounded bg-slate-400 opacity-60" /> CON ANTICIPO
            <span className="w-3 h-3 rounded bg-slate-500" /> PAGADO
          </span>
        </div>
      )}

      {cargando ? <p className="text-xs text-slate-400 px-2">CARGANDO CAPILLAS...</p>
        : !capillas.length ? <p className="text-xs text-slate-400 px-2">TODAVÍA NO HAY CAPILLAS CON RESERVAS EN LÍNEA.</p>
          : !capillaId ? <p className="text-xs text-slate-400 px-2">ELIJA UNA CAPILLA PARA VER SUS HORARIOS.</p>
            : semana && <SemanaPublicaGrid semana={semana} lunes={lunes} onElegir={elegir} />}

      {espacio && capilla && (
        <ReservaPublicaModal capilla={capilla} espacio={espacio} enviando={enviando} error={error}
          onClose={() => setEspacio(null)} onSubmit={reservar} />
      )}
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { ArrowLeftRight, Clock, MapPin, Send, X } from 'lucide-react';
import type { DestinoIntercambio, EventoAsignado } from '../../domain/types';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { mensajeErrorApi } from '../../services/bautismos';
import { eventosService } from '../../services/eventos';
import { nombrePropio, oracion } from '../../utils/texto';
import { estiloTipo, hora } from '../eventos/calendario';
import { inputCls, labelCls } from '../partidas/utils';
import { diaEnPalabras, duracion } from './fechas';

interface Props {
  evento: EventoAsignado;
  onClose: () => void;
  /** Se pidió o se retiró un intercambio */
  onCambio: (mensaje: string) => void;
}

const primario = 'min-h-11 px-5 py-2 text-base font-semibold rounded-lg bg-azul hover:bg-azul-fuerte disabled:opacity-50 text-white inline-flex items-center justify-center gap-2 cursor-pointer';
const secundario = 'min-h-11 px-4 py-2 text-base font-semibold rounded-lg border border-borde-campo dark:border-slate-600 text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 disabled:opacity-50 inline-flex items-center justify-center gap-2 cursor-pointer';

/** Todo lo que el sacerdote necesita para celebrar el evento, y el pedido de intercambio. */
export const EventoAsignadoModal: React.FC<Props> = ({ evento: e, onClose, onCambio }) => {
  const [destinos, setDestinos] = useState<DestinoIntercambio[] | null>(null);
  const [pidiendo, setPidiendo] = useState(false);
  const [sacerdote, setSacerdote] = useState('');
  const [mensaje, setMensaje] = useState('');
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const tecla = (ev: KeyboardEvent) => { if (ev.key === 'Escape') onClose(); };
    window.addEventListener('keydown', tecla);
    return () => window.removeEventListener('keydown', tecla);
  }, [onClose]);

  const intercambiable = e.estado === 'PROGRAMADO' && new Date(e.fecha_hora_inicio) > new Date();
  const intenciones = e.intenciones.filter((i) => i.intencion);
  const libres = (destinos || []).filter((d) => !d.ocupado);
  const ocupados = (destinos || []).filter((d) => d.ocupado);

  const abrirPedido = () => {
    setPidiendo(true);
    setError('');
    eventosService.destinosIntercambio(e.id).then(setDestinos)
      .catch((err) => { setDestinos([]); setError(mensajeErrorApi(err, 'No se pudo cargar la lista de sacerdotes.')); });
  };
  const ejecutar = async (accion: () => Promise<unknown>, ok: string) => {
    setGuardando(true);
    setError('');
    try {
      await accion();
      onCambio(ok);
    } catch (err) {
      setError(mensajeErrorApi(err, 'No se pudo guardar el cambio.'));
      setGuardando(false);
    }
  };
  const pedir = (ev: React.FormEvent) => {
    ev.preventDefault();
    if (sacerdote) ejecutar(() => eventosService.pedirIntercambio(e.id, sacerdote, mensaje), 'Pedido de intercambio enviado');
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in">
      <div role="dialog" aria-modal="true" aria-labelledby="titulo-evento"
        className="w-full max-w-2xl max-h-[92vh] overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-5 sm:p-6 space-y-5 text-base text-texto dark:text-slate-200">
        <div className="flex items-start justify-between gap-3">
          <div>
            {e.titulo !== e.tipo_nombre && <span className={`inline-block px-2 py-0.5 rounded-md border text-sm font-semibold ${estiloTipo(e.tipo_codigo).chip}`}>{oracion(e.tipo_nombre)}</span>}
            <h2 id="titulo-evento" className="mt-1 font-titulo text-3xl font-extrabold text-texto dark:text-slate-100">{oracion(e.titulo)}</h2>
          </div>
          <button type="button" autoFocus onClick={onClose} aria-label="Cerrar" title="Cerrar" className="w-11 h-11 shrink-0 grid place-items-center rounded-lg text-gris hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-5 h-5" /></button>
        </div>

        <div className="space-y-3">
          <p className="flex gap-3">
            <Clock className="w-5 h-5 mt-0.5 shrink-0 text-azul dark:text-blue-300" />
            <span>
              <span className="block font-semibold">{diaEnPalabras(e.fecha_hora_inicio)}</span>
              De {hora(e.fecha_hora_inicio)} a {hora(e.fecha_hora_fin)} ({duracion(e.duracion_minutos)})
            </span>
          </p>
          <p className="flex gap-3">
            <MapPin className="w-5 h-5 mt-0.5 shrink-0 text-azul dark:text-blue-300" />
            <span>
              <span className="block font-semibold">{nombrePropio(e.capilla_nombre)}</span>
              {e.capilla_direccion && <span className="block">{oracion(e.capilla_direccion)}</span>}
              {e.capilla_coordenadas && (
                <a href={`https://www.google.com/maps?q=${encodeURIComponent(e.capilla_coordenadas)}`} target="_blank" rel="noopener noreferrer"
                  className="font-semibold text-azul dark:text-blue-300 underline">Ver en el mapa</a>
              )}
            </span>
          </p>
        </div>

        {e.recibido_de && <p className="p-3 rounded-lg bg-cielo dark:bg-slate-800">Lo recibió de {nombrePropio(e.recibido_de)} por intercambio.</p>}
        {e.por_confirmar && <p className="p-3 rounded-lg ring-1 ring-inset ring-borde-campo dark:ring-slate-600"><b>Por confirmar.</b> La familia todavía no pagó la reserva; podría no celebrarse.</p>}

        <section>
          <h3 className="font-titulo text-xl font-extrabold text-texto dark:text-slate-100">
            Intenciones {intenciones.length > 0 && <span className="font-normal text-gris dark:text-slate-400">{intenciones.length}</span>}
          </h3>
          {intenciones.length === 0 ? <p className="text-gris dark:text-slate-400">Todavía no hay intenciones anotadas.</p> : (
            <ol className="mt-1 list-decimal pl-6 space-y-1.5">
              {intenciones.map((i, n) => (
                <li key={n}>
                  {oracion(i.intencion)}
                  {!i.confirmada && !e.por_confirmar && <span className="text-sm text-gris dark:text-slate-400"> (por confirmar)</span>}
                </li>
              ))}
            </ol>
          )}
        </section>

        {error && <p role="alert" className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300">{error}</p>}

        {intercambiable && (
          <section className="pt-4 border-t border-linea dark:border-slate-800">
            {e.intercambio ? (
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="min-w-0">
                  <b>Esperando a {nombrePropio(e.intercambio.sacerdote)}.</b> Le pidió que celebre este evento. Mientras no acepte, le sigue tocando a usted.
                </p>
                <button type="button" disabled={guardando} className={secundario}
                  onClick={() => ejecutar(() => eventosService.responderIntercambio(e.intercambio!.id, 'retirar'), 'Pedido retirado')}>
                  Retirar pedido
                </button>
              </div>
            ) : !pidiendo ? (
              <button type="button" onClick={abrirPedido} className={`${secundario} w-full sm:w-auto`}>
                <ArrowLeftRight className="w-5 h-5" /> Intercambiar con otro sacerdote
              </button>
            ) : (
              <form onSubmit={pedir} className="space-y-3">
                <h3 className="font-titulo text-xl font-extrabold text-texto dark:text-slate-100">Intercambiar con otro sacerdote</h3>
                <p>Le llegará un aviso. El evento pasa a su nombre solo si acepta.</p>
                {destinos && libres.length === 0 ? (
                  <p className="text-gris dark:text-slate-400">No hay otro sacerdote con cuenta que esté libre a esa hora.</p>
                ) : (
                  <>
                    <div>
                      <label className={labelCls}>¿Quién puede celebrarlo? *</label>
                      <SelectBuscador required value={sacerdote} onChange={setSacerdote} className={inputCls}
                        placeholder={destinos ? 'Elija un sacerdote' : 'Cargando...'}
                        opciones={libres.map((d) => ({ value: d.id, label: nombrePropio(d.nombre) }))} />
                    </div>
                    <div>
                      <label htmlFor="mensaje-intercambio" className={labelCls}>Mensaje (opcional)</label>
                      <textarea id="mensaje-intercambio" rows={2} maxLength={300} value={mensaje} onChange={(ev) => setMensaje(ev.target.value.toUpperCase())}
                        placeholder="Ejemplo: tengo un viaje ese día" className={`${inputCls} placeholder:normal-case`} />
                    </div>
                  </>
                )}
                {ocupados.length > 0 && <p className="text-sm text-gris dark:text-slate-400">Ya celebran a esa hora: {ocupados.map((d) => nombrePropio(d.nombre)).join(', ')}.</p>}
                <div className="flex flex-wrap justify-end gap-2">
                  <button type="button" onClick={() => { setPidiendo(false); setError(''); }} className="min-h-11 px-4 text-base font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
                  <button type="submit" disabled={guardando || !sacerdote} className={primario}><Send className="w-4 h-4" /> {guardando ? 'Enviando...' : 'Enviar pedido'}</button>
                </div>
              </form>
            )}
          </section>
        )}
      </div>
    </div>
  );
};

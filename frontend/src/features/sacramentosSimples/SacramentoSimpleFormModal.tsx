import React, { useState } from 'react';
import { Plus, Save, X } from 'lucide-react';
import type {
  LibroSacramental,
  MotivoEdicion,
  PartidaSimple,
  PartidaSimplePayload,
  Persona,
  TitularSimpleDatos,
} from '../../domain/types';
import { inputCls, labelCls, nombreVacio as nombre } from '../partidas/utils';
import {
  CampoTexto, CapillaBautismoSelect, NombreFieldset, SacerdoteSelect, UbicacionCampos,
} from '../partidas/Campos';
import { useCapillasBautismo } from '../partidas/useCapillasBautismo';
import { BotonesPadre } from '../partidas/AgregarPadre';
import { useSacerdotes } from '../partidas/sacerdotes';
import { MotivoEdicionModal } from '../partidas/MotivoEdicionModal';
import type { TextosSimple } from './textos';

type Rol = 'padre' | 'madre' | 'padrino' | 'madrina';
const ROLES: { rol: Rol; label: string }[] = [
  { rol: 'padre', label: 'PADRE' },
  { rol: 'madre', label: 'MADRE' },
  { rol: 'padrino', label: 'PADRINO' },
  { rol: 'madrina', label: 'MADRINA' },
];

interface Props {
  textos: TextosSimple;
  libros: LibroSacramental[];
  partida?: PartidaSimple | null; // presente = edición
  titular?: Persona | null;
  guardando: boolean;
  onClose: () => void;
  onSubmit: (data: PartidaSimplePayload) => void;
  onNuevoLibro: () => void;
}

/** Primera comunión y confirmación: mismo formulario que bautismo, con la parroquia donde fue bautizado. */
export const SacramentoSimpleFormModal: React.FC<Props> = ({
  textos, libros, partida, titular, guardando, onClose, onSubmit, onNuevoLibro,
}) => {
  const p = partida?.partida_detalle;
  const t = titular;
  const { capillas, agregar } = useCapillasBautismo();
  const [pidiendoMotivo, setPidiendoMotivo] = useState(false);
  const [datos, setDatos] = useState<PartidaSimplePayload>({
    libro: p?.libro || '',
    numero_folio: p?.numero_folio || '',
    numero_partida: p?.numero_partida || '',
    fecha_sacramento: p?.fecha_sacramento || new Date().toISOString().split('T')[0],
    sacerdote_celebrante: p?.sacerdote_celebrante ? { id: p.sacerdote_celebrante } : null,
    sacerdote_certificador: p?.sacerdote_certificador ? { id: p.sacerdote_certificador } : null,
    observaciones: p?.observaciones || '',
    nota_interna: p?.nota_interna || '',
    titular: {
      ...nombre(t),
      apellido_paterno: t?.apellido_paterno || '',
      ci: t?.ci || '',
      sexo: t?.sexo || '',
      fecha_nacimiento: t?.fecha_nacimiento || '',
      lugar_nacimiento: t?.lugar_nacimiento || '',
    },
    padre: nombre(partida?.padre_detalle),
    madre: nombre(partida?.madre_detalle),
    padrino: nombre(partida?.padrino_detalle),
    madrina: nombre(partida?.madrina_detalle),
    capilla_bautismo: partida?.capilla_bautismo || null,
  });

  const capilla = libros.find((l) => l.id === datos.libro)?.capilla || p?.capilla;
  const { sacerdotes, agregar: agregarSacerdote } = useSacerdotes(capilla);

  const set = <K extends keyof PartidaSimplePayload>(campo: K, valor: PartidaSimplePayload[K]) =>
    setDatos((d) => ({ ...d, [campo]: valor }));
  const setT = (campo: keyof TitularSimpleDatos, valor: string) =>
    setDatos((d) => ({ ...d, titular: { ...d.titular, [campo]: valor } }));

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    if (partida) setPidiendoMotivo(true);
    else onSubmit(datos);
  };
  const confirmarMotivo = (motivo: MotivoEdicion) => onSubmit({ ...datos, motivo_edicion: motivo });
  const bautizado = datos.titular.sexo === 'F' ? 'BAUTIZADA' : 'BAUTIZADO';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-4 bg-slate-950/70 backdrop-blur-sm">
      <div className="w-full max-w-3xl max-h-[94vh] overflow-y-auto p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-2xl space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-2">
            <Plus className="w-4 h-4 text-blue-600" />
            {partida ? `EDITAR PARTIDA DE ${textos.nombre}` : `INSCRIPCIÓN DE PARTIDA DE ${textos.nombre}`}
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer" title="Cerrar"><X className="w-5 h-5" /></button>
        </div>

        <form onSubmit={enviar} className="space-y-4 text-xs uppercase font-bold">
          <UbicacionCampos labelLibro={textos.libro} libros={libros} libro={datos.libro} folio={datos.numero_folio}
            partida={datos.numero_partida} onChange={(c, v) => set(c, v)} onNuevoLibro={onNuevoLibro} />

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <CampoTexto type="date" label={`FECHA DE ${textos.nombre}`} required value={datos.fecha_sacramento} onChange={(v) => set('fecha_sacramento', v)} />
            <SacerdoteSelect label="SACERDOTE CELEBRANTE" admiteInvitado sacerdotes={sacerdotes} nombreActual={p?.sacerdote_nombre}
              value={datos.sacerdote_celebrante || null} onChange={(v) => set('sacerdote_celebrante', v)} />
            <SacerdoteSelect label="SACERDOTE QUE CERTIFICA" sacerdotes={sacerdotes} nombreActual={p?.sacerdote_certificador_nombre}
              value={datos.sacerdote_certificador || null} onChange={(v) => set('sacerdote_certificador', v)} />
          </div>
          <BotonesPadre capilla={capilla} sacerdotes={sacerdotes} onAgregado={(s) => {
            agregarSacerdote(s);
            // Queda elegido como celebrante si aún no hay uno
            setDatos((d) => ({ ...d, sacerdote_celebrante: d.sacerdote_celebrante || { id: s.id } }));
          }} />

          <fieldset className="p-3 rounded-xl border border-blue-100 dark:border-slate-700 space-y-3 min-w-0">
            <legend className="px-1 text-blue-600 dark:text-blue-400">{textos.titular}</legend>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <CampoTexto label="NOMBRES" required value={datos.titular.nombres} onChange={(v) => setT('nombres', v)} />
              <CampoTexto label="APELLIDO PATERNO" required value={datos.titular.apellido_paterno} onChange={(v) => setT('apellido_paterno', v)} />
              <CampoTexto label="APELLIDO MATERNO" value={datos.titular.apellido_materno} onChange={(v) => setT('apellido_materno', v)} />
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <CampoTexto label="CI" value={datos.titular.ci} onChange={(v) => setT('ci', v)} />
              <div className="min-w-0">
                <label className={labelCls}>SEXO *</label>
                <select required value={datos.titular.sexo} onChange={(e) => setT('sexo', e.target.value)} className={inputCls}>
                  <option value="">—</option>
                  <option value="M">MASCULINO</option>
                  <option value="F">FEMENINO</option>
                </select>
              </div>
              <CampoTexto type="date" label="FECHA DE NACIMIENTO" value={datos.titular.fecha_nacimiento} onChange={(v) => setT('fecha_nacimiento', v)} />
              <CampoTexto label="LUGAR DE NACIMIENTO" value={datos.titular.lugar_nacimiento} onChange={(v) => setT('lugar_nacimiento', v)} />
            </div>
            <CapillaBautismoSelect label={`${bautizado} EN LA PARROQUIA DE`} value={datos.capilla_bautismo}
              onChange={(id) => set('capilla_bautismo', id)} capillas={capillas} onCapillaCreada={agregar} />
          </fieldset>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {ROLES.map(({ rol, label }) => (
              <NombreFieldset key={rol} label={label} value={datos[rol]} onChange={(v) => set(rol, v)} />
            ))}
          </div>

          <div>
            <label className={labelCls}>NOTAS MARGINALES</label>
            <textarea rows={2} value={datos.observaciones || ''} onChange={(e) => set('observaciones', e.target.value.toUpperCase())} className={inputCls} />
          </div>

          <div>
            <label className={labelCls}>NOTA INTERNA (NO SALE EN EL CERTIFICADO)</label>
            <textarea rows={2} value={datos.nota_interna || ''} onChange={(e) => set('nota_interna', e.target.value.toUpperCase())} className={inputCls} />
          </div>

          <div className="pt-3 flex justify-end space-x-2">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold cursor-pointer">
              Cancelar
            </button>
            <button type="submit" disabled={guardando}
              className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold cursor-pointer flex items-center gap-2">
              <Save className="w-4 h-4" />
              {guardando ? 'Guardando...' : partida ? 'Guardar cambios' : 'Guardar partida'}
            </button>
          </div>
        </form>
        {pidiendoMotivo && <MotivoEdicionModal guardando={guardando} onClose={() => setPidiendoMotivo(false)} onConfirm={confirmarMotivo} />}
      </div>
    </div>
  );
};

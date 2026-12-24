import React, { useState } from 'react';
import { Plus, Save, X } from 'lucide-react';
import type {
  ContrayenteDatos,
  LibroSacramental,
  MatrimonioPayload,
  MotivoEdicion,
  PartidaMatrimonio,
  Persona,
} from '../../domain/types';
import { inputCls, labelCls, nombreVacio } from '../partidas/utils';
import {
  CampoTexto, CapillaBautismoSelect, NombreFieldset, SacerdoteSelect, UbicacionCampos,
} from '../partidas/Campos';
import { useCapillasBautismo } from '../partidas/useCapillasBautismo';
import { BautismoBuscador } from '../partidas/BautismoBuscador';
import { BotonesPadre } from '../partidas/AgregarPadre';
import { useSacerdotes } from '../partidas/sacerdotes';
import { MotivoEdicionModal } from '../partidas/MotivoEdicionModal';

type Contrayente = 'novio' | 'novia';
type Rol = 'padrino' | 'madrina' | 'testigo_1' | 'testigo_2';
const ROLES: { rol: Rol; label: string }[] = [
  { rol: 'padrino', label: 'PADRINO' },
  { rol: 'madrina', label: 'MADRINA' },
  { rol: 'testigo_1', label: 'TESTIGO 1' },
  { rol: 'testigo_2', label: 'TESTIGO 2' },
];

interface Props {
  libros: LibroSacramental[];
  matrimonio?: PartidaMatrimonio | null; // presente = edición
  guardando: boolean;
  onClose: () => void;
  onSubmit: (data: MatrimonioPayload) => void;
  onNuevoLibro: () => void;
}

const contrayente = (p?: Persona | null): ContrayenteDatos => ({
  ...nombreVacio(p),
  apellido_paterno: p?.apellido_paterno || '',
  ci: p?.ci || '',
  fecha_nacimiento: p?.fecha_nacimiento || '',
  lugar_nacimiento: p?.lugar_nacimiento || '',
});

export const MatrimonioFormModal: React.FC<Props> = ({
  libros, matrimonio, guardando, onClose, onSubmit, onNuevoLibro,
}) => {
  const p = matrimonio?.partida_detalle;
  const m = matrimonio;
  const { capillas, agregar } = useCapillasBautismo();
  const [pidiendoMotivo, setPidiendoMotivo] = useState(false);
  const [datos, setDatos] = useState<MatrimonioPayload>({
    libro: p?.libro || '',
    numero_folio: p?.numero_folio || '',
    numero_partida: p?.numero_partida || '',
    fecha_sacramento: p?.fecha_sacramento || new Date().toISOString().split('T')[0],
    sacerdote_celebrante: p?.sacerdote_celebrante ? { id: p.sacerdote_celebrante } : null,
    sacerdote_certificador: p?.sacerdote_certificador ? { id: p.sacerdote_certificador } : null,
    observaciones: p?.observaciones || '',
    nota_interna: p?.nota_interna || '',
    novio: contrayente(m?.novio_detalle),
    novia: contrayente(m?.novia_detalle),
    padre_novio: nombreVacio(m?.padre_novio_detalle),
    madre_novio: nombreVacio(m?.madre_novio_detalle),
    padre_novia: nombreVacio(m?.padre_novia_detalle),
    madre_novia: nombreVacio(m?.madre_novia_detalle),
    capilla_bautismo_novio: m?.capilla_bautismo_novio || null,
    capilla_bautismo_novia: m?.capilla_bautismo_novia || null,
    padrino: nombreVacio(m?.padrino_detalle),
    madrina: nombreVacio(m?.madrina_detalle),
    testigo_1: nombreVacio(m?.testigo_1_detalle),
    testigo_2: nombreVacio(m?.testigo_2_detalle),
    reg_civil_oficialia: m?.reg_civil_oficialia || '',
    reg_civil_libro: m?.reg_civil_libro || '',
    reg_civil_partida: m?.reg_civil_partida || '',
    reg_civil_fecha: m?.reg_civil_fecha || '',
    reg_civil_lugar: m?.reg_civil_lugar || '',
  });

  const capilla = libros.find((l) => l.id === datos.libro)?.capilla || p?.capilla;
  const { sacerdotes, agregar: agregarSacerdote } = useSacerdotes(capilla);

  const set = <K extends keyof MatrimonioPayload>(campo: K, valor: MatrimonioPayload[K]) =>
    setDatos((d) => ({ ...d, [campo]: valor }));
  const setC = (quien: Contrayente, campo: keyof ContrayenteDatos, valor: string) =>
    setDatos((d) => ({ ...d, [quien]: { ...d[quien], [campo]: valor } }));

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    if (matrimonio) setPidiendoMotivo(true);
    else onSubmit(datos);
  };
  const confirmarMotivo = (motivo: MotivoEdicion) => onSubmit({ ...datos, motivo_edicion: motivo });

  const fichaContrayente = (quien: Contrayente) => {
    const esNovio = quien === 'novio';
    return (
      <fieldset className="p-3 rounded-xl border border-blue-100 dark:border-slate-700 space-y-3 min-w-0">
        <legend className="px-1 text-blue-600 dark:text-blue-400">{esNovio ? 'ESPOSO (NOVIO)' : 'ESPOSA (NOVIA)'}</legend>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <CampoTexto label="NOMBRES" required value={datos[quien].nombres} onChange={(v) => setC(quien, 'nombres', v)} />
          <CampoTexto label="APELLIDO PATERNO" required value={datos[quien].apellido_paterno} onChange={(v) => setC(quien, 'apellido_paterno', v)} />
          <CampoTexto label="APELLIDO MATERNO" value={datos[quien].apellido_materno} onChange={(v) => setC(quien, 'apellido_materno', v)} />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <CampoTexto label="CI" value={datos[quien].ci} onChange={(v) => setC(quien, 'ci', v)} />
          <CampoTexto type="date" label="FECHA DE NACIMIENTO" required value={datos[quien].fecha_nacimiento} onChange={(v) => setC(quien, 'fecha_nacimiento', v)} />
          <CampoTexto label="LUGAR DE NACIMIENTO" value={datos[quien].lugar_nacimiento} onChange={(v) => setC(quien, 'lugar_nacimiento', v)} />
        </div>
        <CapillaBautismoSelect
          label={esNovio ? 'BAUTIZADO EN LA PARROQUIA DE' : 'BAUTIZADA EN LA PARROQUIA DE'}
          value={esNovio ? datos.capilla_bautismo_novio : datos.capilla_bautismo_novia}
          onChange={(id) => set(esNovio ? 'capilla_bautismo_novio' : 'capilla_bautismo_novia', id)}
          capillas={capillas}
          onCapillaCreada={agregar}
        />
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <NombreFieldset label="PADRE" value={esNovio ? datos.padre_novio : datos.padre_novia}
            onChange={(v) => set(esNovio ? 'padre_novio' : 'padre_novia', v)} />
          <NombreFieldset label="MADRE" value={esNovio ? datos.madre_novio : datos.madre_novia}
            onChange={(v) => set(esNovio ? 'madre_novio' : 'madre_novia', v)} />
        </div>
      </fieldset>
    );
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-4 bg-slate-950/70 backdrop-blur-sm">
      <div className="w-full max-w-3xl max-h-[94vh] overflow-y-auto p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-2xl space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-2">
            <Plus className="w-4 h-4 text-blue-600" />
            {matrimonio ? 'EDITAR PARTIDA DE MATRIMONIO' : 'INSCRIPCIÓN DE PARTIDA DE MATRIMONIO'}
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer" title="Cerrar"><X className="w-5 h-5" /></button>
        </div>

        <form onSubmit={enviar} className="space-y-4 text-xs uppercase font-bold">
          <UbicacionCampos labelLibro="LIBRO DE MATRIMONIOS" libros={libros} libro={datos.libro} folio={datos.numero_folio}
            partida={datos.numero_partida} onChange={(c, v) => set(c, v)} onNuevoLibro={onNuevoLibro} />

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <CampoTexto type="date" label="FECHA DEL MATRIMONIO" required value={datos.fecha_sacramento} onChange={(v) => set('fecha_sacramento', v)} />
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

          {fichaContrayente('novio')}
          {fichaContrayente('novia')}

          {!matrimonio && (
            <fieldset className="p-3 rounded-xl border border-dashed border-slate-200 dark:border-slate-700 space-y-2">
              <legend className="px-1 text-slate-500">ANOTAR EN EL BAUTISMO (OPCIONAL, SOLO SI ESTÁ EN SU CAPILLA)</legend>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <BautismoBuscador label="BAUTISMO DEL NOVIO" value={datos.bautismo_novio || null} onChange={(id) => set('bautismo_novio', id)} />
                <BautismoBuscador label="BAUTISMO DE LA NOVIA" value={datos.bautismo_novia || null} onChange={(id) => set('bautismo_novia', id)} />
              </div>
              <p className="text-[10px] text-slate-400 normal-case">Se emitirá una nota marginal de matrimonio en cada bautismo elegido (requiere sacerdote celebrante).</p>
            </fieldset>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {ROLES.map(({ rol, label }) => (
              <NombreFieldset key={rol} label={label} value={datos[rol]} onChange={(v) => set(rol, v)} />
            ))}
          </div>

          <fieldset className="p-3 rounded-xl border border-slate-100 dark:border-slate-800 space-y-3">
            <legend className="px-1 text-slate-500">MATRIMONIO CIVIL</legend>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <CampoTexto label="LUGAR" value={datos.reg_civil_lugar} onChange={(v) => set('reg_civil_lugar', v)} />
              <CampoTexto type="date" label="FECHA" value={datos.reg_civil_fecha} onChange={(v) => set('reg_civil_fecha', v)} />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <CampoTexto label="OFICIALÍA REG. CIVIL" value={datos.reg_civil_oficialia} onChange={(v) => set('reg_civil_oficialia', v)} />
              <CampoTexto label="LIBRO REG. CIVIL" value={datos.reg_civil_libro} onChange={(v) => set('reg_civil_libro', v)} />
              <CampoTexto label="PARTIDA REG. CIVIL" value={datos.reg_civil_partida} onChange={(v) => set('reg_civil_partida', v)} />
            </div>
          </fieldset>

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
            <button type="submit" disabled={guardando} className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold cursor-pointer flex items-center gap-2">
              <Save className="w-4 h-4" />
              {guardando ? 'Guardando...' : matrimonio ? 'Guardar cambios' : 'Guardar partida'}
            </button>
          </div>
        </form>
        {pidiendoMotivo && <MotivoEdicionModal guardando={guardando} onClose={() => setPidiendoMotivo(false)} onConfirm={confirmarMotivo} />}
      </div>
    </div>
  );
};

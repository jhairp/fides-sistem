import React, { useEffect, useMemo, useState } from 'react';
import { Copy, FileCog, Loader2, Pencil, Plus, Power, Printer, X } from 'lucide-react';
import type { Capilla, CampoCertificado, ElementoPlantilla, PlantillaCertificado, TipoPlantilla } from '../../domain/types';
import { plantillasService, type PlantillaPayload } from '../../services/plantillas';
import { apiService } from '../../services/api';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { EditorPlantilla } from './EditorPlantilla';
import { LienzoCertificado } from './LienzoCertificado';
import { TIPOS_PLANTILLA, etiquetaTipo } from './lienzo';

// Solo ergonomía: el backend valida (roles de gobierno)
const ROLES_GESTION = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'];
const ESCALA_MINIATURA = 1.05;
const COLOR_TIPO: Record<TipoPlantilla, string> = {
  BAUTISMO: 'bg-sky-100 text-sky-700 dark:bg-sky-950 dark:text-sky-300',
  MATRIMONIO: 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300',
  COMUNION: 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300',
  CONFIRMACION: 'bg-violet-100 text-violet-700 dark:bg-violet-950 dark:text-violet-300',
};
const selectCls = 'px-3 py-2 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold uppercase text-slate-700 dark:text-slate-200';

type Editor = { titulo: string; inicial: PlantillaPayload & { id?: string }; tipoEditable: boolean };

const copiaElementos = (es: ElementoPlantilla[]) => es.map((e) => ({ ...e }));

/**
 * Plantillas de certificado: galería con vista previa de cada formato, filtrable por
 * sacramento y capilla. Cada capilla usa una plantilla por sacramento; sin asignar, la base.
 */
export const PlantillasCertificadoFeature: React.FC = () => {
  const { user } = useAuth();
  const puedeGestionar = !!user && (user.is_superuser || ROLES_GESTION.includes(user.role || ''));
  const [plantillas, setPlantillas] = useState<PlantillaCertificado[]>([]);
  const [campos, setCampos] = useState<Record<TipoPlantilla, CampoCertificado[]> | null>(null);
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [loading, setLoading] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [filtroTipo, setFiltroTipo] = useState<TipoPlantilla | ''>('');
  const [filtroCapilla, setFiltroCapilla] = useState('');
  const [verInactivas, setVerInactivas] = useState(false);
  const [editor, setEditor] = useState<Editor | null>(null);
  const [pdf, setPdf] = useState<{ nombre: string; url: string } | null>(null);
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargar = () =>
    Promise.all([plantillasService.listar(), apiService.getCapillas()])
      .then(([ps, cs]) => {
        setPlantillas(ps);
        setCapillas(cs.filter((c) => c.estado === 'ACTIVA' && !c.registro_minimo));
      })
      .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS PLANTILLAS'), 3000))
      .finally(() => setLoading(false));

  useEffect(() => {
    cargar();
    plantillasService.campos().then(setCampos).catch(() => setCampos(null));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => () => {
    if (pdf?.url) URL.revokeObjectURL(pdf.url);
  }, [pdf?.url]);

  const ejemplos = useMemo(() => {
    const r: Partial<Record<TipoPlantilla, Record<string, string>>> = {};
    for (const t of TIPOS_PLANTILLA) r[t.value] = Object.fromEntries((campos?.[t.value] || []).map((c) => [c.clave, c.ejemplo]));
    return r;
  }, [campos]);

  const bases = useMemo(() => {
    const r: Partial<Record<TipoPlantilla, ElementoPlantilla[]>> = {};
    for (const p of plantillas) if (p.es_base) r[p.tipo_sacramento] = p.elementos;
    return r;
  }, [plantillas]);

  const visibles = plantillas.filter((p) =>
    (!filtroTipo || p.tipo_sacramento === filtroTipo) &&
    (!filtroCapilla || p.capillas.some((c) => c.id === filtroCapilla)) &&
    (verInactivas || p.estado === 'ACTIVA'));

  const nueva = () => {
    const tipo: TipoPlantilla = filtroTipo || 'BAUTISMO';
    setEditor({
      titulo: 'NUEVA PLANTILLA', tipoEditable: true,
      inicial: { nombre: '', descripcion: '', tipo_sacramento: tipo, elementos: copiaElementos(bases[tipo] || []), presbitero_suscrito: '', capillas_ids: filtroCapilla ? [filtroCapilla] : [] },
    });
  };
  const editar = (p: PlantillaCertificado) => setEditor({
    titulo: 'EDITAR PLANTILLA', tipoEditable: false,
    inicial: { id: p.id, nombre: p.nombre, descripcion: p.descripcion || '', tipo_sacramento: p.tipo_sacramento, elementos: copiaElementos(p.elementos), presbitero_suscrito: p.presbitero_suscrito || '', capillas_ids: p.capillas.map((c) => c.id) },
  });
  const duplicar = (p: PlantillaCertificado) => setEditor({
    titulo: 'DUPLICAR PLANTILLA', tipoEditable: false,
    inicial: { nombre: `${p.nombre} (COPIA)`, descripcion: p.descripcion || '', tipo_sacramento: p.tipo_sacramento, elementos: copiaElementos(p.elementos), presbitero_suscrito: p.presbitero_suscrito || '', capillas_ids: [] },
  });

  const guardar = async (d: PlantillaPayload) => {
    if (!editor) return;
    setGuardando(true);
    try {
      if (editor.inicial.id) await plantillasService.actualizar(editor.inicial.id, d);
      else await plantillasService.crear(d);
      triggerAlert(editor.inicial.id ? 'editado' : 'creado', editor.inicial.id ? 'PLANTILLA ACTUALIZADA' : 'PLANTILLA CREADA');
      setEditor(null);
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL GUARDAR LA PLANTILLA'), 4000);
    } finally {
      setGuardando(false);
    }
  };

  const cambiarEstado = async (p: PlantillaCertificado) => {
    try {
      if (p.estado === 'ACTIVA') await plantillasService.darDeBaja(p.id);
      else await plantillasService.actualizar(p.id, { estado: 'ACTIVA' });
      triggerAlert(p.estado === 'ACTIVA' ? 'eliminado' : 'activo', p.estado === 'ACTIVA' ? 'PLANTILLA DADA DE BAJA (SUS CAPILLAS VUELVEN A LA BASE)' : 'PLANTILLA REACTIVADA');
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'ERROR AL CAMBIAR EL ESTADO'), 3500);
    }
  };

  const verPdf = async (p: PlantillaCertificado) => {
    try {
      const blob = await plantillasService.vistaPrevia(p.id, true);
      setPdf({ nombre: p.nombre, url: URL.createObjectURL(blob) });
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO GENERAR LA VISTA PREVIA'), 3000);
    }
  };

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />
      <FeatureHeader
        title="PLANTILLAS DE CERTIFICADOS"
        description="Diseño de impresión de cada sacramento sobre la hoja membretada. Cada capilla usa una plantilla por sacramento; sin asignar, usa la base."
        icon={FileCog}
        action={puedeGestionar && campos ? (
          <button onClick={nueva}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs uppercase tracking-wider shadow-md shadow-blue-600/20 flex items-center gap-2 cursor-pointer">
            <Plus className="w-4 h-4" /> NUEVA PLANTILLA
          </button>
        ) : undefined}
      />

      <div className="flex flex-wrap items-center gap-2 p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <select value={filtroTipo} onChange={(e) => setFiltroTipo(e.target.value as TipoPlantilla | '')} className={selectCls}>
          <option value="">TODOS LOS SACRAMENTOS</option>
          {TIPOS_PLANTILLA.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
        </select>
        <select value={filtroCapilla} onChange={(e) => setFiltroCapilla(e.target.value)} className={selectCls}>
          <option value="">TODAS LAS CAPILLAS</option>
          {capillas.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}
        </select>
        <label className="flex items-center gap-1.5 text-[11px] font-bold text-slate-500 uppercase cursor-pointer ml-1">
          <input type="checkbox" checked={verInactivas} onChange={(e) => setVerInactivas(e.target.checked)} className="accent-blue-600" /> Ver inactivas
        </label>
        {(filtroTipo || filtroCapilla) && (
          <button onClick={() => { setFiltroTipo(''); setFiltroCapilla(''); }} className="text-[11px] font-bold text-blue-600 hover:underline cursor-pointer">LIMPIAR</button>
        )}
        <span className="ml-auto text-[11px] font-bold text-slate-400 uppercase">{visibles.length} plantilla(s)</span>
      </div>

      {loading ? (
        <div className="flex justify-center py-16 text-slate-400"><Loader2 className="w-6 h-6 animate-spin" /></div>
      ) : !visibles.length ? (
        <p className="text-center py-16 text-xs font-bold text-slate-400 uppercase">No hay plantillas con esos filtros.</p>
      ) : (
        <div className="grid gap-4 grid-cols-[repeat(auto-fill,minmax(240px,1fr))]">
          {visibles.map((p) => (
            <div key={p.id} className={`flex flex-col rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden ${p.estado !== 'ACTIVA' ? 'opacity-60' : ''}`}>
              <button onClick={() => (puedeGestionar && !p.es_base ? editar(p) : verPdf(p))} title={puedeGestionar && !p.es_base ? 'Editar' : 'Ver PDF'}
                className="flex justify-center p-3 bg-slate-100 dark:bg-slate-800/60 cursor-pointer hover:bg-blue-50 dark:hover:bg-slate-800 transition-colors">
                <div className="pointer-events-none">
                  <LienzoCertificado elementos={p.elementos} valores={ejemplos[p.tipo_sacramento] || {}} escala={ESCALA_MINIATURA} />
                </div>
              </button>
              <div className="flex-1 flex flex-col gap-2 p-3">
                <div className="flex flex-wrap items-center gap-1">
                  <span className={`px-1.5 py-0.5 rounded text-[9px] font-black ${COLOR_TIPO[p.tipo_sacramento]}`}>{etiquetaTipo(p.tipo_sacramento)}</span>
                  {p.es_base && <span className="px-1.5 py-0.5 rounded text-[9px] font-black bg-blue-600 text-white">POR DEFECTO</span>}
                  {p.estado !== 'ACTIVA' && <span className="px-1.5 py-0.5 rounded text-[9px] font-black bg-slate-200 text-slate-600 dark:bg-slate-700 dark:text-slate-300">INACTIVA</span>}
                </div>
                <p className="font-black text-xs uppercase text-slate-900 dark:text-slate-100 leading-tight">{p.nombre}</p>
                <div className="flex flex-wrap gap-1">
                  {p.capillas.slice(0, 3).map((c) => (
                    <span key={c.id} className={`px-1.5 py-0.5 rounded-md text-[9px] font-bold uppercase ${c.id === filtroCapilla ? 'bg-emerald-600 text-white' : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'}`}>{c.nombre}</span>
                  ))}
                  {p.capillas.length > 3 && <span className="px-1.5 py-0.5 rounded-md text-[9px] font-bold bg-slate-100 dark:bg-slate-800 text-slate-500" title={p.capillas.map((c) => c.nombre).join(', ')}>+{p.capillas.length - 3}</span>}
                  {!p.capillas.length && <span className="text-[10px] text-slate-400 font-semibold">Ninguna capilla la usa</span>}
                </div>
                <div className="mt-auto flex items-center gap-1.5 pt-1">
                  <button onClick={() => verPdf(p)} className="h-8 px-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 text-[10px] font-black flex items-center gap-1 cursor-pointer" title="Ver el PDF"><Printer className="w-3.5 h-3.5" /> PDF</button>
                  {puedeGestionar && (
                    <>
                      {!p.es_base && <button onClick={() => editar(p)} className="h-8 px-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-[10px] font-black flex items-center gap-1 cursor-pointer"><Pencil className="w-3.5 h-3.5" /> EDITAR</button>}
                      <button onClick={() => duplicar(p)} className="h-8 px-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 text-[10px] font-black flex items-center gap-1 cursor-pointer" title="Crear una plantilla a partir de esta"><Copy className="w-3.5 h-3.5" /> DUPLICAR</button>
                      {!p.es_base && (
                        <button onClick={() => cambiarEstado(p)} title={p.estado === 'ACTIVA' ? 'Dar de baja' : 'Reactivar'}
                          className={`ml-auto h-8 w-8 rounded-lg flex items-center justify-center cursor-pointer ${p.estado === 'ACTIVA' ? 'text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40' : 'text-emerald-600 hover:bg-emerald-50 dark:hover:bg-emerald-950/40'}`}>
                          <Power className="w-4 h-4" />
                        </button>
                      )}
                    </>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {editor && campos && (
        <EditorPlantilla titulo={editor.titulo} inicial={editor.inicial} tipoEditable={editor.tipoEditable} campos={campos}
          bases={bases} capillas={capillas} plantillas={plantillas} guardando={guardando} onClose={() => setEditor(null)} onGuardar={guardar} />
      )}
      {pdf && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-3 bg-slate-950/70">
          <div className="w-full max-w-4xl h-[94vh] flex flex-col gap-2 p-3 rounded-2xl bg-white dark:bg-slate-900">
            <div className="flex items-center justify-between font-black text-xs uppercase text-slate-700 dark:text-slate-200">
              <span>VISTA PREVIA · {pdf.nombre} <span className="font-semibold text-slate-400">(en gris, lo que ya trae el papel)</span></span>
              <button onClick={() => setPdf(null)} className="p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-5 h-5" /></button>
            </div>
            <iframe src={pdf.url} title="Vista previa" className="flex-1 w-full rounded-lg border border-slate-200 dark:border-slate-700" />
          </div>
        </div>
      )}
    </div>
  );
};

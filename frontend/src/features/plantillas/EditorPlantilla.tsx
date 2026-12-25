import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlignCenter, AlignLeft, AlignRight, ArrowLeft, Bold, Copy, Eye, EyeOff, Italic, Minus, Plus, Printer,
  Save, Search, Trash2, Type, Undo2, X, Database,
} from 'lucide-react';
import type { Capilla, CampoCertificado, ElementoPlantilla, PlantillaCertificado, TipoPlantilla } from '../../domain/types';
import { plantillasService, type PlantillaPayload } from '../../services/plantillas';
import { mensajeErrorApi } from '../../services/bautismos';
import { LienzoCertificado } from './LienzoCertificado';
import { CAMPO_CAPILLA, HOJA, TIPOS_PLANTILLA, duplicarElemento, etiquetaTipo, nuevoElemento, redondear } from './lienzo';
import { Cargando } from '../../components/common/Cargando';
import { Logo } from '../../components/common/Logo';

const lbl = 'block text-[10px] font-bold text-slate-400 uppercase mb-1';
const inputSm = 'w-full px-2 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs text-slate-900 dark:text-slate-100';
const btnHerr = (activo = false) =>
  `h-8 px-2 rounded-lg flex items-center justify-center gap-1 text-[11px] font-bold cursor-pointer border transition-colors ${
    activo
      ? 'bg-blue-600 border-blue-600 text-white'
      : 'bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700'
  }`;

const enCampo = (t: EventTarget | null) =>
  t instanceof HTMLElement && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable);

interface Props {
  titulo: string;
  inicial: PlantillaPayload & { id?: string };
  /** Solo al crear se elige el sacramento */
  tipoEditable: boolean;
  campos: Record<TipoPlantilla, CampoCertificado[]>;
  /** Elementos de la base de cada sacramento (al cambiar de sacramento en una plantilla nueva) */
  bases: Partial<Record<TipoPlantilla, ElementoPlantilla[]>>;
  capillas: Capilla[];
  plantillas: PlantillaCertificado[];
  guardando: boolean;
  onClose: () => void;
  onGuardar: (d: PlantillaPayload) => void;
}

/**
 * Editor de plantilla tipo lienzo: textos fijos, campos de la partida y líneas que se arrastran
 * sobre la hoja. Los elementos "solo guía" representan lo que ya trae impreso el papel
 * membretado: ayudan a ubicar los datos pero no se imprimen.
 */
export const EditorPlantilla: React.FC<Props> = ({
  titulo, inicial, tipoEditable, campos, bases, capillas, plantillas, guardando, onClose, onGuardar,
}) => {
  const [datos, setDatos] = useState<PlantillaPayload>(inicial);
  const [elementos, setElementos] = useState<ElementoPlantilla[]>(inicial.elementos);
  const [historial, setHistorial] = useState<ElementoPlantilla[][]>([]);
  const [sel, setSel] = useState<string | null>(null);
  const [guias, setGuias] = useState(true);
  const [escala, setEscala] = useState(() => Math.max(1.6, Math.min(4, (window.innerHeight - 150) / HOJA.alto)));
  const [buscar, setBuscar] = useState('');
  const [descartar, setDescartar] = useState(false);
  const [error, setError] = useState('');
  const [previa, setPrevia] = useState<{ url: string; cargando: boolean; guias: boolean } | null>(null);
  const zona = useRef<HTMLDivElement>(null);
  const actual = useRef(elementos);
  const teclado = useRef<(ev: KeyboardEvent) => void>(() => undefined);

  const tipo = datos.tipo_sacramento;
  const catalogo = useMemo(() => campos[tipo] || [], [campos, tipo]);
  const valores = useMemo(() => Object.fromEntries(catalogo.map((c) => [c.clave, c.ejemplo])), [catalogo]);
  const nombresCampo = useMemo(() => Object.fromEntries(catalogo.map((c) => [c.clave, c.etiqueta])), [catalogo]);
  const elegido = elementos.find((e) => e.id === sel) || null;
  const sucio = JSON.stringify(elementos) !== JSON.stringify(inicial.elementos) || JSON.stringify(datos) !== JSON.stringify(inicial);

  useEffect(() => {
    actual.current = elementos;
  }, [elementos]);

  const registrar = () => setHistorial((h) => [...h.slice(-79), actual.current]);
  const deshacer = () => {
    if (!historial.length) return;
    setElementos(historial[historial.length - 1]);
    setHistorial(historial.slice(0, -1));
    setSel(null);
  };
  const cambiar = (id: string, cambios: Partial<ElementoPlantilla>) =>
    setElementos((es) => es.map((e) => (e.id === id ? { ...e, ...cambios } : e)));
  const cambiarElegido = (cambios: Partial<ElementoPlantilla>) => {
    if (!elegido) return;
    registrar();
    cambiar(elegido.id, cambios);
  };
  const eliminar = (id: string) => {
    registrar();
    setElementos((es) => es.filter((e) => e.id !== id));
    setSel(null);
  };
  const duplicar = (id: string) => {
    const e = actual.current.find((x) => x.id === id);
    if (!e) return;
    registrar();
    const copia = duplicarElemento(e, actual.current);
    setElementos((es) => [...es, copia]);
    setSel(copia.id);
  };
  const agregar = (t: ElementoPlantilla['tipo'], campo?: string) => {
    const z = zona.current;
    const y = z ? redondear(Math.min(HOJA.alto - 20, Math.max(10, (z.scrollTop + z.clientHeight / 2) / escala - 20))) : 40;
    registrar();
    const nuevo = nuevoElemento(t, actual.current, 25, y, campo);
    setElementos((es) => [...es, nuevo]);
    setSel(nuevo.id);
  };

  useEffect(() => {
    teclado.current = (ev: KeyboardEvent) => {
      if (enCampo(ev.target)) return;
      const ctrl = ev.ctrlKey || ev.metaKey;
      if (ctrl && ev.key.toLowerCase() === 'z') {
        ev.preventDefault();
        deshacer();
        return;
      }
      if (!sel) return;
      const e = actual.current.find((x) => x.id === sel);
      if (!e) return;
      if (ctrl && ev.key.toLowerCase() === 'd') {
        ev.preventDefault();
        duplicar(sel);
      } else if (ev.key === 'Delete' || ev.key === 'Backspace') {
        ev.preventDefault();
        eliminar(sel);
      } else if (ev.key === 'Escape') {
        setSel(null);
      } else if (ev.key.startsWith('Arrow')) {
        ev.preventDefault();
        const paso = ev.shiftKey ? 5 : 0.5;
        const dx = ev.key === 'ArrowLeft' ? -paso : ev.key === 'ArrowRight' ? paso : 0;
        const dy = ev.key === 'ArrowUp' ? -paso : ev.key === 'ArrowDown' ? paso : 0;
        registrar();
        cambiar(sel, { x: redondear(e.x + dx, 0.1), y: redondear(e.y + dy, 0.1) });
      }
    };
  });

  useEffect(() => {
    const h = (ev: KeyboardEvent) => teclado.current(ev);
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, []);

  useEffect(() => () => {
    if (previa?.url) URL.revokeObjectURL(previa.url);
  }, [previa?.url]);

  const cambiarTipo = (t: TipoPlantilla) => {
    setDatos((d) => ({ ...d, tipo_sacramento: t, capillas_ids: [] }));
    registrar();
    setElementos((bases[t] || []).map((e) => ({ ...e })));
    setSel(null);
  };

  const verPdf = async (conGuias: boolean) => {
    setPrevia({ url: '', cargando: true, guias: conGuias });
    try {
      const blob = await plantillasService.vistaPreviaBorrador({
        tipo_sacramento: tipo, elementos, presbitero_suscrito: datos.presbitero_suscrito || '', guias: conGuias,
      });
      setPrevia({ url: URL.createObjectURL(blob), cargando: false, guias: conGuias });
    } catch (err) {
      setPrevia(null);
      setError(mensajeErrorApi(err, 'NO SE PUDO GENERAR LA VISTA PREVIA'));
    }
  };

  const guardar = () => {
    if (!datos.nombre.trim()) {
      setError('ESCRIBA EL NOMBRE DE LA PLANTILLA');
      return;
    }
    setError('');
    onGuardar({ ...datos, nombre: datos.nombre.trim().toUpperCase(), elementos });
  };

  const cerrar = () => (sucio && !descartar ? setDescartar(true) : onClose());

  // Capillas: qué plantilla usan hoy para este sacramento
  const nombrePlantilla = (id?: string | null) =>
    (id && plantillas.find((p) => p.id === id && p.estado === 'ACTIVA')?.nombre) ||
    plantillas.find((p) => p.es_base && p.tipo_sacramento === tipo)?.nombre || 'BASE';
  const toggleCapilla = (id: string) =>
    setDatos((d) => ({
      ...d,
      capillas_ids: d.capillas_ids.includes(id) ? d.capillas_ids.filter((x) => x !== id) : [...d.capillas_ids, id],
    }));

  const filtrados = catalogo.filter((c) => c.etiqueta.toLowerCase().includes(buscar.toLowerCase()));
  const resumen = (e: ElementoPlantilla) =>
    e.tipo === 'linea' ? `LÍNEA ${e.ancho} MM` : e.tipo === 'texto' ? e.texto || 'TEXTO' : `${e.etiqueta ? `${e.etiqueta} ` : ''}[${nombresCampo[e.campo || ''] || e.campo}]`;

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-slate-100 dark:bg-slate-950 text-xs">
      {/* Barra superior */}
      <div className="flex flex-wrap items-center gap-2 px-3 py-2 bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800">
        <button onClick={cerrar} className={btnHerr()} title="Volver"><ArrowLeft className="w-4 h-4" /></button>
        <span className="font-black uppercase text-slate-500 hidden md:inline">{titulo}</span>
        <input value={datos.nombre} onChange={(e) => setDatos({ ...datos, nombre: e.target.value })} placeholder="NOMBRE DE LA PLANTILLA"
          className="w-64 px-2 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs text-slate-900 dark:text-slate-100 uppercase font-bold" />
        {tipoEditable ? (
          <select value={tipo} onChange={(e) => cambiarTipo(e.target.value as TipoPlantilla)} className="w-44 px-2 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold text-slate-900 dark:text-slate-100">
            {TIPOS_PLANTILLA.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </select>
        ) : (
          <span className="px-2 py-1 rounded-lg bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300 font-black">{etiquetaTipo(tipo)}</span>
        )}
        <div className="flex items-center gap-1 ml-auto">
          <button onClick={deshacer} disabled={!historial.length} className={`${btnHerr()} disabled:opacity-40`} title="Deshacer (Ctrl+Z)"><Undo2 className="w-4 h-4" /></button>
          <button onClick={() => setGuias(!guias)} className={btnHerr(guias)} title="Mostrar las guías del papel">
            {guias ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />} Guías
          </button>
          <button onClick={() => setEscala((s) => Math.max(1, s - 0.4))} className={btnHerr()} title="Alejar"><Minus className="w-4 h-4" /></button>
          <span className="w-12 text-center font-bold text-slate-500">{Math.round((escala / 3.78) * 100)}%</span>
          <button onClick={() => setEscala((s) => Math.min(7, s + 0.4))} className={btnHerr()} title="Acercar"><Plus className="w-4 h-4" /></button>
          <button onClick={() => verPdf(false)} className={btnHerr()} title="Ver el PDF que se imprimirá"><Printer className="w-4 h-4" /> PDF</button>
          {descartar ? (
            <span className="flex items-center gap-1 pl-2">
              <span className="font-bold text-amber-600">¿DESCARTAR CAMBIOS?</span>
              <button onClick={onClose} className="h-8 px-3 rounded-lg bg-rose-600 text-white font-black cursor-pointer">SÍ</button>
              <button onClick={() => setDescartar(false)} className={btnHerr()}>NO</button>
            </span>
          ) : (
            <button onClick={guardar} disabled={guardando}
              className="h-8 px-4 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold flex items-center gap-1.5 cursor-pointer">
              {guardando ? <Logo variante="simbolo" tono="blanco" alt="" aleteo className="w-5" /> : <Save className="w-4 h-4" />} Guardar
            </button>
          )}
        </div>
      </div>
      {error && (
        <div className="px-3 py-1.5 bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 font-bold flex items-center justify-between">
          {error}<button onClick={() => setError('')} className="cursor-pointer"><X className="w-4 h-4" /></button>
        </div>
      )}

      <div className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-[250px_1fr_290px]">
        {/* Panel izquierdo: agregar y lista de elementos */}
        <aside className="hidden lg:flex flex-col min-h-0 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800">
          <div className="p-3 space-y-2 border-b border-slate-200 dark:border-slate-800">
            <p className={lbl}>AGREGAR</p>
            <div className="grid grid-cols-2 gap-1.5">
              <button onClick={() => agregar('texto')} className={btnHerr()}><Type className="w-4 h-4" /> Texto</button>
              <button onClick={() => agregar('linea')} className={btnHerr()}><Minus className="w-4 h-4" /> Línea</button>
            </div>
            <p className={`${lbl} pt-1`}>DATOS DE LA PARTIDA</p>
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-2 top-2 text-slate-400" />
              <input value={buscar} onChange={(e) => setBuscar(e.target.value)} placeholder="Buscar dato" className={`${inputSm} pl-7`} />
            </div>
            <div className="max-h-56 overflow-y-auto space-y-0.5">
              {filtrados.map((c) => (
                <button key={c.clave} onClick={() => agregar('campo', c.clave)} title={`Ejemplo: ${c.ejemplo || '—'}`}
                  className="w-full text-left px-2 py-1 rounded-md hover:bg-blue-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 flex items-center gap-1.5 cursor-pointer">
                  <Database className="w-3 h-3 text-blue-500 shrink-0" /> {c.etiqueta}
                </button>
              ))}
            </div>
          </div>
          <div className="flex-1 min-h-0 overflow-y-auto p-3">
            <p className={lbl}>ELEMENTOS ({elementos.length})</p>
            {elementos.map((e) => (
              <button key={e.id} onClick={() => setSel(e.id)}
                className={`w-full text-left px-2 py-1 rounded-md truncate cursor-pointer ${sel === e.id ? 'bg-blue-600 text-white' : e.imprimir ? 'text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800' : 'text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 italic'}`}>
                {resumen(e)}
              </button>
            ))}
          </div>
        </aside>

        {/* Lienzo */}
        <div ref={zona} className="min-h-0 overflow-auto p-6 flex justify-center items-start">
          <LienzoCertificado elementos={elementos} valores={valores} escala={escala} mostrarGuias={guias} editable
            seleccionado={sel} nombresCampo={nombresCampo} onSeleccionar={setSel} onInicioCambio={registrar} onCambiar={cambiar} />
        </div>

        {/* Panel derecho: propiedades del elemento o datos de la plantilla */}
        <aside className="min-h-0 overflow-y-auto p-3 space-y-3 bg-white dark:bg-slate-900 border-l border-slate-200 dark:border-slate-800">
          {elegido ? (
            <PropiedadesElemento e={elegido} catalogo={catalogo} onCambiar={cambiarElegido}
              onDuplicar={() => duplicar(elegido.id)} onEliminar={() => eliminar(elegido.id)} onCerrar={() => setSel(null)} />
          ) : (
            <>
              <div>
                <label className={lbl}>DESCRIPCIÓN</label>
                <textarea rows={2} value={datos.descripcion || ''} onChange={(e) => setDatos({ ...datos, descripcion: e.target.value })} className={`${inputSm} normal-case`} />
              </div>
              <div>
                <label className={lbl}>PRESBÍTERO QUE SUSCRIBE (VACÍO = EL QUE CERTIFICA LA PARTIDA)</label>
                <input value={datos.presbitero_suscrito || ''} onChange={(e) => setDatos({ ...datos, presbitero_suscrito: e.target.value.toUpperCase() })} className={`${inputSm} uppercase`} />
              </div>
              <div>
                <label className={lbl}>CAPILLAS QUE USAN ESTA PLANTILLA</label>
                <p className="text-[10px] text-slate-500 mb-1.5">Al marcar una capilla deja de usar su plantilla actual de {etiquetaTipo(tipo).toLowerCase()}.</p>
                <div className="space-y-1">
                  {capillas.map((c) => {
                    const marcada = datos.capillas_ids.includes(c.id);
                    const usa = c[CAMPO_CAPILLA[tipo]];
                    const esta = inicial.id && usa === inicial.id;
                    return (
                      <label key={c.id} className={`flex items-start gap-2 p-1.5 rounded-lg cursor-pointer ${marcada ? 'bg-blue-50 dark:bg-blue-950/40' : 'hover:bg-slate-50 dark:hover:bg-slate-800'}`}>
                        <input type="checkbox" checked={marcada} onChange={() => toggleCapilla(c.id)} className="mt-0.5 accent-blue-600" />
                        <span className="uppercase font-bold text-slate-700 dark:text-slate-200">
                          {c.nombre}
                          {!esta && <span className="block text-[9px] font-semibold text-slate-400">HOY USA: {nombrePlantilla(usa)}</span>}
                        </span>
                      </label>
                    );
                  })}
                  {!capillas.length && <p className="text-slate-400">No hay capillas activas.</p>}
                </div>
              </div>
              <div className="p-2 rounded-lg bg-slate-50 dark:bg-slate-800/60 text-[10px] text-slate-500 space-y-0.5">
                <p className="font-bold text-slate-600 dark:text-slate-300">ATAJOS</p>
                <p>Arrastrar: mover (Alt: sin imán). Flechas: 0,5 mm (Mayús: 5 mm).</p>
                <p>Supr: eliminar · Ctrl+D: duplicar · Ctrl+Z: deshacer · Esc: soltar.</p>
                <p>Los elementos grises son guías: lo que ya trae impreso el papel. No se imprimen.</p>
              </div>
            </>
          )}
        </aside>
      </div>

      {previa && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-3 bg-slate-950/70">
          <div className="w-full max-w-4xl h-[94vh] flex flex-col gap-2 p-3 rounded-2xl bg-white dark:bg-slate-900">
            <div className="flex items-center justify-between font-black uppercase text-slate-700 dark:text-slate-200">
              <span>VISTA PREVIA CON DATOS DE EJEMPLO</span>
              <div className="flex items-center gap-2">
                <label className="flex items-center gap-1.5 font-bold text-[11px] cursor-pointer">
                  <input type="checkbox" checked={previa.guias} onChange={(e) => verPdf(e.target.checked)} className="accent-blue-600" /> MOSTRAR GUÍAS
                </label>
                <button onClick={() => setPrevia(null)} className="p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-5 h-5" /></button>
              </div>
            </div>
            {previa.cargando ? (
              <Cargando texto="Generando vista previa…" className="flex-1" />
            ) : (
              <iframe src={previa.url} title="Vista previa" className="flex-1 w-full rounded-lg border border-slate-200 dark:border-slate-700" />
            )}
          </div>
        </div>
      )}
    </div>
  );
};

const PropiedadesElemento: React.FC<{
  e: ElementoPlantilla;
  catalogo: CampoCertificado[];
  onCambiar: (c: Partial<ElementoPlantilla>) => void;
  onDuplicar: () => void;
  onEliminar: () => void;
  onCerrar: () => void;
}> = ({ e, catalogo, onCambiar, onDuplicar, onEliminar, onCerrar }) => {
  const num = (v: string, min: number, max: number) => Math.max(min, Math.min(max, Number(v) || 0));
  const titulo = e.tipo === 'linea' ? 'LÍNEA' : e.tipo === 'texto' ? 'TEXTO FIJO' : 'DATO DE LA PARTIDA';
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="font-black text-slate-700 dark:text-slate-200 uppercase">{titulo}</p>
        <button onClick={onCerrar} className="p-1 rounded-md text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"><X className="w-4 h-4" /></button>
      </div>

      {e.tipo === 'texto' && (
        <div>
          <label className={lbl}>TEXTO</label>
          <textarea rows={3} value={e.texto || ''} onChange={(ev) => onCambiar({ texto: ev.target.value })} className={`${inputSm} normal-case`} />
        </div>
      )}
      {e.tipo === 'campo' && (
        <>
          <div>
            <label className={lbl}>DATO</label>
            <select value={e.campo} onChange={(ev) => onCambiar({ campo: ev.target.value })} className={inputSm}>
              {catalogo.map((c) => <option key={c.clave} value={c.clave}>{c.etiqueta}</option>)}
            </select>
          </div>
          <div>
            <label className={lbl}>TEXTO ANTES DEL DATO (OPCIONAL)</label>
            <input value={e.etiqueta || ''} onChange={(ev) => onCambiar({ etiqueta: ev.target.value })} placeholder="Ej.: Padre:" className={`${inputSm} normal-case`} />
            {!!e.etiqueta && (
              <label className="flex items-center gap-1.5 mt-1 text-[11px] text-slate-600 dark:text-slate-300 cursor-pointer">
                <input type="checkbox" checked={e.etiqueta_negrita !== false} onChange={(ev) => onCambiar({ etiqueta_negrita: ev.target.checked })} className="accent-blue-600" /> En negrita
              </label>
            )}
          </div>
        </>
      )}

      <div className="grid grid-cols-3 gap-2">
        <div><label className={lbl}>X (MM)</label><input type="number" step={0.5} value={e.x} onChange={(ev) => onCambiar({ x: num(ev.target.value, -10, 220) })} className={inputSm} /></div>
        <div><label className={lbl}>Y (MM)</label><input type="number" step={0.5} value={e.y} onChange={(ev) => onCambiar({ y: num(ev.target.value, -10, 307) })} className={inputSm} /></div>
        <div><label className={lbl}>{e.tipo === 'linea' ? 'LARGO' : 'ANCHO'}</label><input type="number" step={0.5} value={e.ancho} onChange={(ev) => onCambiar({ ancho: num(ev.target.value, 0, 210) })} className={inputSm} /></div>
      </div>
      {e.tipo !== 'linea' && !e.ancho && <p className="text-[10px] text-slate-400 -mt-2">Ancho 0: una sola línea. Con ancho, el texto se acomoda en la caja y se puede centrar.</p>}

      {e.tipo === 'linea' ? (
        <div className="grid grid-cols-2 gap-2">
          <div><label className={lbl}>GROSOR (PT)</label><input type="number" step={0.1} min={0.1} max={5} value={e.grosor ?? 0.5} onChange={(ev) => onCambiar({ grosor: num(ev.target.value, 0.1, 5) })} className={inputSm} /></div>
          <label className="flex items-end gap-1.5 pb-2 text-[11px] font-bold text-slate-600 dark:text-slate-300 cursor-pointer">
            <input type="checkbox" checked={!!e.punteada} onChange={(ev) => onCambiar({ punteada: ev.target.checked })} className="accent-blue-600" /> PUNTEADA
          </label>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2">
            <div><label className={lbl}>TAMAÑO (PT)</label><input type="number" step={0.5} min={4} max={72} value={e.tamano ?? 11} onChange={(ev) => onCambiar({ tamano: num(ev.target.value, 4, 72) })} className={inputSm} /></div>
            <div>
              <label className={lbl}>LETRA</label>
              <select value={e.fuente || 'Helvetica'} onChange={(ev) => onCambiar({ fuente: ev.target.value as ElementoPlantilla['fuente'] })} className={inputSm}>
                <option value="Helvetica">Helvetica (Arial)</option>
                <option value="Times">Times</option>
              </select>
            </div>
          </div>
          <div className="flex flex-wrap gap-1">
            <button onClick={() => onCambiar({ negrita: !e.negrita })} className={btnHerr(!!e.negrita)} title="Negrita"><Bold className="w-4 h-4" /></button>
            <button onClick={() => onCambiar({ cursiva: !e.cursiva })} className={btnHerr(!!e.cursiva)} title="Cursiva"><Italic className="w-4 h-4" /></button>
            <span className="w-2" />
            {([['izquierda', AlignLeft], ['centro', AlignCenter], ['derecha', AlignRight]] as const).map(([a, Icono]) => (
              <button key={a} disabled={!e.ancho} onClick={() => onCambiar({ alineacion: a })}
                className={`${btnHerr((e.alineacion || 'izquierda') === a)} disabled:opacity-40`} title={`Alinear a la ${a}`}><Icono className="w-4 h-4" /></button>
            ))}
          </div>
          {e.tipo === 'campo' && (
            <label className={`flex items-center gap-1.5 text-[11px] font-bold text-slate-600 dark:text-slate-300 ${e.ancho ? 'cursor-pointer' : 'opacity-40'}`}>
              <input type="checkbox" disabled={!e.ancho} checked={!!e.ajustar} onChange={(ev) => onCambiar({ ajustar: ev.target.checked })} className="accent-blue-600" />
              ACHICAR LA LETRA SI NO CABE EN UNA LÍNEA
            </label>
          )}
          {e.tipo === 'campo' && (
            <label className={`flex items-center gap-1.5 text-[11px] font-bold text-slate-600 dark:text-slate-300 ${e.ancho ? 'cursor-pointer' : 'opacity-40'}`}>
              <input type="checkbox" disabled={!e.ancho} checked={!!e.crece} onChange={(ev) => onCambiar({ crece: ev.target.checked })} className="accent-blue-600" />
              SI OCUPA VARIAS LÍNEAS, BAJAR LO QUE SIGUE
            </label>
          )}
        </>
      )}

      <div className="grid grid-cols-2 gap-1.5 p-1 rounded-xl bg-slate-100 dark:bg-slate-800">
        <button onClick={() => onCambiar({ imprimir: true })} className={`py-1.5 rounded-lg font-black cursor-pointer ${e.imprimir ? 'bg-white dark:bg-slate-700 text-blue-700 dark:text-blue-300 shadow-sm' : 'text-slate-500'}`}>Se imprime</button>
        <button onClick={() => onCambiar({ imprimir: false })} className={`py-1.5 rounded-lg font-black cursor-pointer ${!e.imprimir ? 'bg-white dark:bg-slate-700 text-slate-700 dark:text-slate-200 shadow-sm' : 'text-slate-500'}`}>Solo guía</button>
      </div>
      {!e.imprimir && <p className="text-[10px] text-slate-400 -mt-1">Ya viene impreso en el papel: sirve para ubicar los datos y no sale en el certificado.</p>}

      <div className="flex gap-2 pt-1">
        <button onClick={onDuplicar} className={`${btnHerr()} flex-1`}><Copy className="w-4 h-4" /> Duplicar</button>
        <button onClick={onEliminar} className="h-8 px-2 flex-1 rounded-lg bg-rose-600 hover:bg-rose-500 text-white font-bold flex items-center justify-center gap-1 cursor-pointer"><Trash2 className="w-4 h-4" /> Eliminar</button>
      </div>
    </div>
  );
};


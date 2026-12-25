import React, { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ExternalLink, FileText, Printer, X } from 'lucide-react';
import type { ImpresionCertificado, PrecioCertificadoVigente } from '../../domain/types';
import { partidasService } from '../../services/partidas';
import { mensajeErrorApi } from '../../services/bautismos';
import { inputCls, labelCls } from './utils';
import { bs } from '../eventos/calendario';
import { Cargando } from '../../components/common/Cargando';

/**
 * Los navegadores de celular (Chrome Android, Safari iOS) no muestran un PDF dentro de un iframe:
 * ahí la vista previa se abre en el visor de PDF del teléfono, en otra pestaña.
 */
const pdfEnIframe = () =>
  (navigator as Navigator & { pdfViewerEnabled?: boolean }).pdfViewerEnabled !== false
  && !/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);

interface Props {
  /** Ruta del API: 'bautismos' | 'matrimonios' | 'comuniones' | 'confirmaciones' */
  ruta: string;
  partidaId: string;
  descripcion: string;
  onClose: () => void;
  /** Tras registrar la impresión (para avisar al usuario) */
  onImpreso: (numeroPapel: string) => void;
}

/**
 * Imprimir certificado en dos pasos:
 * 1) vista previa del PDF (con la plantilla de la capilla);
 * 2) Nº del papel membretado y Nº de recibo: se registra (papel único), el backend anota el ingreso en
 *    contabilidad y la impresión en la auditoría, y recién entonces se envía a la impresora.
 */
export const ImprimirCertificadoModal: React.FC<Props> = ({ ruta, partidaId, descripcion, onClose, onImpreso }) => {
  const [url, setUrl] = useState('');
  const [error, setError] = useState('');
  const [paso, setPaso] = useState<1 | 2>(1);
  const [numero, setNumero] = useState('');
  const [recibo, setRecibo] = useState('');
  const [precio, setPrecio] = useState<PrecioCertificadoVigente | null>(null);
  const [registrando, setRegistrando] = useState(false);
  const [anteriores, setAnteriores] = useState<ImpresionCertificado[]>([]);
  const [registrado, setRegistrado] = useState('');
  const iframe = useRef<HTMLIFrameElement>(null);
  const [enModal] = useState(pdfEnIframe);
  const abrirPdf = () => window.open(url, '_blank');

  useEffect(() => {
    let objeto = '';
    partidasService.obtenerCertificado(ruta, partidaId)
      .then((blob) => { objeto = URL.createObjectURL(blob); setUrl(objeto); })
      .catch(() => setError('NO SE PUDO GENERAR LA VISTA PREVIA DEL CERTIFICADO'));
    partidasService.getImpresiones(ruta, partidaId).then(setAnteriores).catch(() => setAnteriores([]));
    partidasService.getPrecioCertificado(ruta, partidaId).then(setPrecio).catch(() => setPrecio(null));
    return () => { if (objeto) URL.revokeObjectURL(objeto); };
  }, [ruta, partidaId]);

  const imprimirPdf = () => {
    const ventana = enModal ? iframe.current?.contentWindow : null;
    if (ventana) {
      ventana.focus();
      ventana.print();
    } else {
      window.open(url, '_blank'); // algunos navegadores móviles no imprimen desde el iframe
    }
  };

  const cobra = !!precio?.configurado && Number(precio.precio) > 0;
  const sinPrecio = !!precio && !precio.configurado;
  const listo = !!numero.trim() && (!cobra || !!recibo.trim()) && !sinPrecio;

  const registrarEImprimir = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!listo) return;
    setRegistrando(true);
    setError('');
    try {
      const impresion = await partidasService.registrarImpresion(ruta, partidaId, numero, recibo);
      setRegistrado(impresion.numero_papel);
      onImpreso(impresion.numero_papel);
      imprimirPdf();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO REGISTRAR LA IMPRESIÓN'));
    } finally {
      setRegistrando(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-4 bg-slate-950/60 backdrop-blur-sm">
      <div className="w-full max-w-4xl h-[94vh] flex flex-col p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl text-xs uppercase font-bold gap-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h3 className="flex items-center gap-2 text-slate-900 dark:text-slate-100">
              <Printer className="w-4 h-4 text-blue-600" /> {paso === 1 ? 'VISTA PREVIA DEL CERTIFICADO' : 'REGISTRAR PAPEL Y RECIBO'}
            </h3>
            <p className="text-slate-500 truncate">{descripcion}</p>
          </div>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer" title="Cerrar"><X className="w-5 h-5" /></button>
        </div>

        {/* El iframe sigue montado en el paso 2: desde él se manda a imprimir */}
        <div className={`flex-1 min-h-0 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-slate-800 overflow-hidden `}>
          {url && enModal ? (
            <iframe ref={iframe} src={url} title="Vista previa del certificado" className="w-full h-full" />
          ) : url ? (
            <div className="h-full flex flex-col items-center justify-center gap-3 p-4 text-center text-slate-500">
              <FileText className="w-10 h-10 text-blue-600" />
              <p className="normal-case font-semibold">El certificado está listo. En el celular se abre en el visor de PDF.</p>
              <button type="button" onClick={abrirPdf} className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-azul-fuerte text-white font-semibold cursor-pointer flex items-center gap-2">
                <ExternalLink className="w-4 h-4" /> Ver certificado (PDF)
              </button>
            </div>
          ) : (
            <div className="h-full flex items-center justify-center text-slate-400 gap-2">
              {error ? error : <Cargando texto="Generando vista previa…" />}
            </div>
          )}
        </div>

        {paso === 1 ? (
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-[10px] text-slate-400 normal-case font-semibold">Revise los datos. Se imprime solo el cuerpo sobre la hoja membretada.</p>
            <div className="flex gap-2">
              <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">Cancelar</button>
              <button type="button" disabled={!url} onClick={() => setPaso(2)}
                className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte disabled:opacity-50 text-white font-semibold cursor-pointer flex items-center gap-2">
                <Printer className="w-4 h-4" /> Imprimir
              </button>
            </div>
          </div>
        ) : registrado ? (
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-emerald-700 dark:text-emerald-400">
              IMPRESIÓN REGISTRADA CON EL PAPEL Nº {registrado}{cobra ? ` · INGRESO DE ${bs(precio?.precio)} ANOTADO EN CONTABILIDAD` : ''}
            </p>
            <div className="flex gap-2">
              <button type="button" onClick={imprimirPdf} className="px-4 py-2 rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer flex items-center gap-1">
                <Printer className="w-4 h-4" /> {enModal ? 'Volver a abrir impresión' : 'Abrir PDF para imprimir'}
              </button>
              <button type="button" onClick={onClose} className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte text-white font-semibold cursor-pointer">Cerrar</button>
            </div>
          </div>
        ) : (
          <form onSubmit={registrarEImprimir} className="space-y-3">
            {sinPrecio && (
              <p className="p-2 rounded-lg bg-amber-50 dark:bg-amber-950/30 text-amber-700 dark:text-amber-300 text-[10px]">
                {precio?.capilla_nombre} NO TIENE PRECIO PARA ESTE CERTIFICADO. REGÍSTRELO EN «PRECIOS DE CERTIFICADOS» PARA PODER IMPRIMIR.
              </p>
            )}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-start">
              <div>
                <label className={labelCls}>Nº DEL PAPEL MEMBRETADO (IMPRESO EN LA HOJA) *</label>
                <input autoFocus required value={numero} onChange={(e) => setNumero(e.target.value.toUpperCase())}
                  placeholder="EJ. 171764" className={`${inputCls} font-mono text-base`} />
              </div>
              <div>
                <label className={labelCls}>Nº DE RECIBO {cobra ? '*' : '(OPCIONAL)'}</label>
                <input required={cobra} value={recibo} onChange={(e) => setRecibo(e.target.value.toUpperCase())}
                  placeholder="EJ. 004512" className={`${inputCls} font-mono text-base`} />
                {precio?.configurado && (
                  <p className="mt-1 text-[10px] text-slate-500 normal-case font-semibold">
                    {cobra ? `Precio ${bs(precio.precio)}: se registra como ingreso en contabilidad.` : 'Certificado gratuito: no genera ingreso.'}
                  </p>
                )}
              </div>
              <div className="text-[10px] text-slate-500">
                <p className={labelCls}>IMPRESIONES ANTERIORES</p>
                {anteriores.length === 0 ? <p className="normal-case font-semibold">Ninguna.</p> : (
                  <ul className="max-h-20 overflow-y-auto space-y-0.5">
                    {anteriores.map((i) => (
                      <li key={i.id} className="font-mono">
                        Nº {i.numero_papel}{i.numero_recibo ? ` · REC. ${i.numero_recibo}` : ''} · {new Date(i.created_at).toLocaleDateString('es-BO')} · {i.usuario_username}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
            {error && <p className="text-[10px] text-rose-600">{error}</p>}
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => { setPaso(1); setError(''); }} className="px-4 py-2 rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer flex items-center gap-1">
                <ArrowLeft className="w-4 h-4" /> Volver
              </button>
              <button type="submit" disabled={registrando || !listo}
                className="px-5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-black cursor-pointer flex items-center gap-2">
                <Printer className="w-4 h-4" /> {registrando ? 'Registrando...' : 'Registrar e imprimir'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};

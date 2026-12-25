import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { AlertTriangle, Building2, ExternalLink, MapPin, Navigation, Phone, Plus, Users } from 'lucide-react';
import type { Capilla, Parroquia } from '../../domain/types';
import { institucionService } from '../../services/institucion';
import { mensajeErrorApi } from '../../services/bautismos';
import { useActionAlert } from '../../hooks/useActionAlert';
import { useAuth } from '../../hooks/useAuth';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { FeatureSearchFilters } from '../../components/common/FeatureSearchFilters';
import { EditButton, StatusToggleButton } from '../../components/common/TableButtons';
import { CapillaFormModal, type CambiosFotos } from './CapillaFormModal';
import { CapillaFotoCard } from './CapillaFotoCard';
import { Cargando } from '../../components/common/Cargando';

// Solo ergonomía: el backend valida roles y jurisdicción
const ROLES_CREAR = ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO'];
const ROLES_EDITAR = [...ROLES_CREAR, 'RECTOR'];

export const CapillasFeature: React.FC = () => {
  const { user } = useAuth();
  const tiene = (roles: string[]) => !!user && (user.is_superuser || roles.includes(user.role || ''));
  const puedeCrear = tiene(ROLES_CREAR);
  const puedeEditar = tiene(ROLES_EDITAR);

  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [parroquias, setParroquias] = useState<Parroquia[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filtroEstado, setFiltroEstado] = useState('');
  const [modal, setModal] = useState<{ capilla: Capilla | null } | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState('');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const cargar = useCallback(
    () =>
      Promise.all([institucionService.getCapillas(), institucionService.getParroquias()])
        .then(([c, p]) => { setCapillas(c); setParroquias(p); })
        .catch((err) => triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDIERON CARGAR LAS CAPILLAS'), 3000))
        .finally(() => setLoading(false)),
    [triggerAlert]
  );

  useEffect(() => { cargar(); }, [cargar]);

  const guardar = async (datos: Record<string, unknown>, fotos: CambiosFotos) => {
    setGuardando(true);
    setError('');
    try {
      const guardada = await institucionService.guardarCapilla(datos, modal?.capilla?.id);
      // Desde aquí la capilla ya existe: si falla una foto, volver a guardar la edita en vez de duplicarla
      setModal({ capilla: { ...guardada, fotos: modal?.capilla?.fotos } });
      for (const id of fotos.quitar) await institucionService.quitarFotoCapilla(guardada.id, id);
      for (const f of fotos.subir) {
        const id = await institucionService.subirFotoCapilla(guardada.id, f.archivo);
        fotos.alSubir(f);
        setModal((m) => m && { capilla: { ...guardada, fotos: [...(m.capilla?.fotos || []), id] } });
      }
      triggerAlert(modal?.capilla ? 'editado' : 'creado', modal?.capilla ? 'CAPILLA ACTUALIZADA' : 'CAPILLA REGISTRADA');
      setModal(null);
      cargar();
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO GUARDAR LA CAPILLA'));
      cargar(); // puede haberse guardado una parte
    } finally {
      setGuardando(false);
    }
  };

  const cambiarEstado = async (c: Capilla) => {
    try {
      await institucionService.cambiarEstadoCapilla(c);
      const activa = c.estado === 'INACTIVA';
      triggerAlert(activa ? 'activo' : 'inactivo', `CAPILLA ${activa ? 'ACTIVADA' : 'DADA DE BAJA'}`);
      cargar();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CAMBIAR EL ESTADO'), 3500);
    }
  };

  const filtradas = useMemo(() => {
    const q = searchTerm.trim().toUpperCase();
    return capillas.filter(
      (c) =>
        (!filtroEstado || c.estado === filtroEstado) &&
        (!q || [c.nombre, c.direccion, c.municipio, c.ciudad, c.parroquia_nombre].some((v) => v?.toUpperCase().includes(q)))
    );
  }, [capillas, searchTerm, filtroEstado]);

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="CAPILLAS"
        description="Capillas de su jurisdicción, con su ubicación en el mapa."
        icon={Building2}
        action={puedeCrear ? (
          <button
            onClick={() => { setError(''); setModal({ capilla: null }); }}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-azul-fuerte text-white font-semibold text-sm flex items-center gap-2 cursor-pointer"
          >
            <Plus className="w-4 h-4" /> Nueva capilla
          </button>
        ) : undefined}
      />

      <FeatureSearchFilters
        searchTerm={searchTerm}
        onSearchTermChange={setSearchTerm}
        placeholder="BUSCAR POR NOMBRE, DIRECCIÓN O PARROQUIA..."
        selectFilters={[{
          value: filtroEstado,
          onChange: setFiltroEstado,
          placeholder: 'TODOS LOS ESTADOS',
          options: [{ label: 'ACTIVAS', value: 'ACTIVA' }, { label: 'INACTIVAS', value: 'INACTIVA' }],
        }]}
      />

      {loading ? (
        <Cargando texto="Cargando capillas…" />
      ) : filtradas.length === 0 ? (
        <p className="p-12 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 text-center text-sm font-bold uppercase text-slate-400">
          {capillas.length ? 'Ninguna capilla coincide con la búsqueda.' : 'Su usuario no tiene capillas asignadas.'}
        </p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filtradas.map((c) => {
            const gps = c.coordenadas_gps || c.coordenadas;
            const estado = puedeCrear ? (
              <StatusToggleButton isActive={c.estado === 'ACTIVA'} onToggle={() => cambiarEstado(c)} activeText="ACTIVA" inactiveText="INACTIVA" />
            ) : (
              <span className="text-[10px] font-bold uppercase text-slate-500">{c.estado}</span>
            );
            const editar = () => { setError(''); setModal({ capilla: c }); };
            if (c.fotos?.length) return <CapillaFotoCard key={c.id} capilla={c} estado={estado} onEditar={puedeEditar ? editar : undefined} />;
            return (
              <div key={c.id} className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-sm flex flex-col justify-between gap-4">
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase ${c.es_sede_principal
                      ? 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300'
                      : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'}`}>
                      {c.es_sede_principal ? 'SEDE PRINCIPAL' : 'CAPILLA'}
                    </span>
                    {estado}
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 uppercase">{c.nombre}</h3>
                    {c.parroquia_nombre && <p className="text-[11px] font-semibold text-blue-600 dark:text-blue-400 uppercase">{c.parroquia_nombre}</p>}
                  </div>
                  {!!c.faltantes_calendario?.length && (
                    <p className="p-2 rounded-xl bg-amber-500/10 border border-amber-500/20 text-[10px] font-bold text-amber-600 dark:text-amber-400 uppercase flex items-start gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
                      <span>NO VISIBLE EN EL CALENDARIO PÚBLICO. FALTA: {c.faltantes_calendario.join(', ')}</span>
                    </p>
                  )}
                  <div className="space-y-2 text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase">
                    <p className="flex items-start gap-2"><MapPin className="w-4 h-4 text-blue-600 flex-shrink-0" />{c.direccion || 'SIN DIRECCIÓN'}{c.ciudad ? ` (${c.ciudad})` : ''}</p>
                    <p className="flex items-center gap-2"><Phone className="w-4 h-4 text-blue-600 flex-shrink-0" />{c.telefono || 'SIN TELÉFONO'}</p>
                    <p className="flex items-center gap-2"><Users className="w-4 h-4 text-blue-600 flex-shrink-0" />CAPACIDAD: {c.capacidad_personas ?? '—'} PERSONAS</p>
                    {gps && (
                      <p className="flex items-center justify-between gap-2 text-[10px]">
                        <span className="flex items-center gap-1.5 truncate"><Navigation className="w-3.5 h-3.5 text-blue-500" />{gps}</span>
                        <a href={`https://www.google.com/maps?q=${encodeURIComponent(gps)}`} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1 text-blue-600 dark:text-blue-400 hover:underline">
                          VER MAPA <ExternalLink className="w-3 h-3" />
                        </a>
                      </p>
                    )}
                  </div>
                </div>
                {puedeEditar && (
                  <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex justify-end">
                    <EditButton title="Editar capilla" onClick={editar} />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {modal && (
        <CapillaFormModal capilla={modal.capilla} parroquias={parroquias} guardando={guardando} error={error} onClose={() => setModal(null)} onSubmit={guardar} />
      )}
    </div>
  );
};

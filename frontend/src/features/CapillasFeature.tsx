import React, { useState, useEffect } from 'react';
import { Building2, Phone, MapPin, Users, CheckCircle2 } from 'lucide-react';
import type { Capilla } from '../domain/types';
import { apiClient, apiService } from '../services/api';
import { mensajeErrorApi } from '../services/bautismos';
import { useActionAlert } from '../hooks/useActionAlert';
import ActionOverlay from '../components/common/ActionOverlay';
import TopAlert from '../components/common/TopAlert';
import { FeatureHeader } from '../components/common/FeatureHeader';

export const CapillasFeature: React.FC = () => {
  const [capillas, setCapillas] = useState<Capilla[]>([]);

  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  const fetchCapillas = async () => {
    try {
      const data = await apiService.getCapillas();
      // Ensure we always set an array for rendering
      setCapillas(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error(err);
      setCapillas([]);
    }
  };

  useEffect(() => {
    fetchCapillas();
  }, []);

  // Baja lógica real: DELETE marca INACTIVA; reactivar es PATCH. El backend valida el rol.
  const handleToggleEstadoCapilla = async (c: Capilla) => {
    const activar = c.estado === 'INACTIVA';
    try {
      if (activar) await apiClient.patch(`/sacramentos/capillas/${c.id}/`, { estado: 'ACTIVA' });
      else await apiClient.delete(`/sacramentos/capillas/${c.id}/`);
      triggerAlert(activar ? 'activo' : 'inactivo', `CAPILLA ${activar ? 'ACTIVADA' : 'DADA DE BAJA'}`);
      fetchCapillas();
    } catch (err) {
      triggerAlert('error', mensajeErrorApi(err, 'NO SE PUDO CAMBIAR EL ESTADO DE LA CAPILLA'), 3500);
    }
  };

  return (
    <div className="space-y-4">
      {/* Portals */}
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="CAPILLAS"
        description="Capillas de su jurisdicción. Activar o dar de baja solo lo pueden hacer párroco y administración."
        icon={Building2}
      />

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {capillas.map((c) => (
          <div
            key={c.id}
            className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800 shadow-sm flex flex-col justify-between space-y-4 hover:border-blue-500/50 transition-all"
          >
            <div>
              <div className="flex items-start justify-between">
                <span
                  className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase ${
                    c.es_sede_principal
                      ? 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300 border border-blue-200 dark:border-blue-800'
                      : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {c.es_sede_principal ? 'SEDE PRINCIPAL' : 'CAPILLA DEPENDIENTE'}
                </span>
                <span className={`flex items-center gap-1 text-[10px] font-bold uppercase ${c.estado === 'ACTIVA' ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-600 dark:text-rose-400'}`}>
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  {c.estado}
                </span>
              </div>

              <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 uppercase mt-3">
                {c.nombre}
              </h3>

              <div className="mt-3 space-y-2 text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase">
                <p className="flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-blue-600 flex-shrink-0" />
                  <span>{c.direccion || 'DIRECCIÓN NO ESPECIFICADA'}</span>
                </p>
                <p className="flex items-center gap-2">
                  <Phone className="w-4 h-4 text-blue-600 flex-shrink-0" />
                  <span>TELÉFONO: {c.telefono || '—'}</span>
                </p>
                <p className="flex items-center gap-2">
                  <Users className="w-4 h-4 text-blue-600 flex-shrink-0" />
                  <span>CAPACIDAD: {c.capacidad_personas} PERSONAS</span>
                </p>
              </div>
            </div>

            <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
              {c.coordenadas_gps && (
                <span className="text-[10px] font-bold text-slate-400 uppercase">
                  GPS: {c.coordenadas_gps}
                </span>
              )}

              <button
                onClick={() => handleToggleEstadoCapilla(c)}
                className="px-3 py-1.5 rounded-xl bg-blue-50 dark:bg-slate-800 hover:bg-blue-600 hover:text-white text-blue-700 dark:text-slate-300 text-[10px] font-bold uppercase transition-all cursor-pointer ml-auto"
              >
                {c.estado === 'INACTIVA' ? 'ACTIVAR' : 'DAR DE BAJA'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

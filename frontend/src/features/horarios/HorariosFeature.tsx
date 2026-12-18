import React, { useEffect, useState } from 'react';
import { Clock } from 'lucide-react';
import type { Capilla } from '../../domain/types';
import { institucionService } from '../../services/institucion';
import { useAuth } from '../../hooks/useAuth';
import { useActionAlert } from '../../hooks/useActionAlert';
import ActionOverlay from '../../components/common/ActionOverlay';
import TopAlert from '../../components/common/TopAlert';
import { FeatureHeader } from '../../components/common/FeatureHeader';
import { SelectBuscador } from '../../components/common/SelectBuscador';
import { PanelAtencion } from './components/PanelAtencion';
import { PanelMisas } from './components/PanelMisas';
import { PanelBloqueos } from './components/PanelBloqueos';

type Pestana = 'atencion' | 'misas' | 'bloqueos';
const PESTANAS: { id: Pestana; label: string }[] = [
  { id: 'atencion', label: 'ATENCIÓN Y DESCANSOS' },
  { id: 'misas', label: 'GRILLA DE MISAS' },
  { id: 'bloqueos', label: 'BLOQUEOS Y FERIADOS' },
];

/**
 * Horarios por capilla: atención/descansos por día, grilla de misas y bloqueos.
 * Solo ergonomía: el backend restringe a administración en todo y párroco/rector en sus capillas.
 */
export const HorariosFeature: React.FC = () => {
  const { user } = useAuth();
  const esAdmin = !!user && (user.is_superuser || ['SUPERADMIN', 'ADMINISTRADOR'].includes(user.role || ''));
  const [capillas, setCapillas] = useState<Capilla[]>([]);
  const [capilla, setCapilla] = useState('');
  const [pestana, setPestana] = useState<Pestana>('atencion');
  const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

  useEffect(() => {
    institucionService.getCapillas()
      .then((c) => {
        const activas = c.filter((x) => x.estado === 'ACTIVA').sort((a, b) => a.nombre.localeCompare(b.nombre));
        setCapillas(activas);
        if (activas.length) setCapilla((actual) => actual || activas[0].id);
      })
      .catch(() => setCapillas([]));
  }, []);

  const capillaActual = capillas.find((c) => c.id === capilla);

  return (
    <div className="space-y-4">
      <ActionOverlay isVisible={isVisible} type={alertType} />
      <TopAlert show={isVisible} type={alertType} message={alertMessage} />

      <FeatureHeader
        title="HORARIOS Y BLOQUEOS"
        icon={Clock}
        description="Horario de atención, misas fijas de la semana y días bloqueados de cada capilla."
      />

      <div className="flex flex-col md:flex-row md:items-center gap-3 p-3 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">
        <div className="md:w-96">
          <SelectBuscador value={capilla} onChange={setCapilla} placeholder="SELECCIONE UNA CAPILLA"
            opciones={capillas.map((c) => ({ value: c.id, label: c.nombre }))} />
        </div>
        <div className="flex flex-wrap gap-1">
          {PESTANAS.map((p) => (
            <button key={p.id} type="button" onClick={() => setPestana(p.id)}
              className={`px-3 py-1.5 rounded-xl text-[11px] font-black cursor-pointer transition-all ${pestana === p.id ? 'bg-amber-500 text-slate-950 shadow-md' : 'text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800'}`}>
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {!capilla && <p className="p-10 text-center text-xs font-bold text-slate-400 rounded-2xl bg-white dark:bg-slate-900 border border-blue-100 dark:border-slate-800">SELECCIONE UNA CAPILLA.</p>}
      {capilla && pestana === 'atencion' && <PanelAtencion key={capilla} capilla={capilla} triggerAlert={triggerAlert} />}
      {capilla && pestana === 'misas' && <PanelMisas key={capilla} capilla={capilla} triggerAlert={triggerAlert} />}
      {capilla && pestana === 'bloqueos' && (
        <PanelBloqueos key={capilla} capilla={capilla} capillaNombre={capillaActual?.nombre || ''} esAdmin={esAdmin} triggerAlert={triggerAlert} />
      )}
    </div>
  );
};

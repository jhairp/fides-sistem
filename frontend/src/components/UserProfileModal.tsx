import React, { useState } from 'react';
import { Check, Church, KeyRound, Mail, User, X } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiService } from '../services/api';
import { capillasVisibles, NOMBRE_ROL } from '../utils/cuenta';
import type { UserRole } from '../utils/navigationConfig';
import { nombrePropio, oracion } from '../utils/texto';
import { Avatar } from './common/Avatar';
import { Button } from './common/Button';

interface UserProfileModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const PERMISOS: Record<UserRole, string[]> = {
  SUPERADMIN: [
    'Gestionar todas las parroquias y capillas',
    'Crear y asignar roles y permisos',
    'Crear, modificar y rectificar partidas',
    'Leer actas con foto y revisar el resultado',
    'Emitir certificados en PDF con código QR',
    'Ver todo el historial de auditoría',
  ],
  ADMINISTRADOR: [
    'Crear y abrir libros sacramentales',
    'Gestionar las capillas y su capacidad',
    'Emitir reportes y estadísticas parroquiales',
  ],
  PARROCO: [
    'Firmar partidas y certificados',
    'Emitir notas marginales y decretos',
    'Aprobar rectificaciones y nulidades',
  ],
  RECTOR: [
    'Inscribir partidas de bautismo y matrimonio',
    'Administrar la agenda litúrgica',
  ],
  SECRETARIO: [
    'Inscribir y buscar personas',
    'Leer actas con foto y revisar el resultado',
    'Emitir certificados impresos con código QR',
  ],
  SACERDOTE: [
    'Inscribir y buscar partidas de todas las capillas de su parroquia',
    'Consultar los horarios de misas',
  ],
  FELIGRES: [
    'Solicitar intenciones en línea',
    'Consultar los horarios de las capillas',
  ],
};

const campoCls = 'w-full h-10 px-3 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-texto dark:text-slate-100 text-base';
const tituloCls = 'font-titulo text-lg font-extrabold';

export const UserProfileModal: React.FC<UserProfileModalProps> = ({ isOpen, onClose }) => {
  const { user } = useAuth();
  const [showChangePassword, setShowChangePassword] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [passwordMsg, setPasswordMsg] = useState('');
  const [passwordSuccess, setPasswordSuccess] = useState(false);
  const [saving, setSaving] = useState(false);

  if (!isOpen || !user) return null;

  const role = (user.role || (user.is_superuser ? 'SUPERADMIN' : 'FELIGRES')) as UserRole;
  const nombre = nombrePropio(user.persona?.nombre_completo) || user.username;
  const capillas = capillasVisibles(role, user);
  const permisos = PERMISOS[role] ?? PERMISOS.FELIGRES;
  const datos = [
    { icono: User, rotulo: 'Usuario', valor: user.username },
    { icono: Mail, rotulo: 'Correo', valor: user.email || 'Sin correo registrado' },
    ...(capillas.length ? [{ icono: Church, rotulo: role === 'SACERDOTE' ? 'Parroquia' : capillas.length > 1 ? 'Capillas' : 'Capilla', valor: capillas.join(', ') }] : []),
  ];

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setPasswordMsg('');
    setPasswordSuccess(false);
    try {
      await apiService.changePassword(currentPassword, newPassword);
      setPasswordMsg('Contraseña actualizada.');
      setPasswordSuccess(true);
      setCurrentPassword('');
      setNewPassword('');
      setTimeout(() => setShowChangePassword(false), 2000);
    } catch (err: unknown) {
      const error = err as { response?: { data?: { error?: string } } };
      setPasswordMsg(error.response?.data?.error || 'No se pudo cambiar la contraseña. Revise la contraseña actual.');
      setPasswordSuccess(false);
    }
    setSaving(false);
  };

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center p-4 bg-slate-950/45 animate-fade-in"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
      onKeyDown={(e) => e.key === 'Escape' && onClose()}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="perfil-nombre"
        className="relative w-full max-w-md max-h-[90vh] overflow-y-auto rounded-2xl bg-white dark:bg-slate-900 text-texto dark:text-slate-100 shadow-2xl"
      >
        <button
          autoFocus
          onClick={onClose}
          aria-label="Cerrar"
          className="absolute top-3 right-3 z-10 w-10 h-10 grid place-items-center rounded-lg text-texto dark:text-slate-100 hover:bg-white/60 dark:hover:bg-slate-700 transition-colors cursor-pointer"
        >
          <X className="w-5 h-5" />
        </button>

        {/* La foto va dentro del mismo arco que la pantalla de ingreso */}
        <div className="h-32 flex items-end justify-center overflow-hidden bg-ingreso dark:bg-slate-800">
          <div className="w-40 h-28 pt-3 px-3 rounded-t-full bg-blue-300 dark:bg-slate-700">
            <Avatar
              nombre={nombre}
              foto={user.foto_url}
              className="w-full h-full rounded-t-full bg-white dark:bg-slate-900 text-azul dark:text-blue-300 font-titulo text-4xl"
            />
          </div>
        </div>

        <div className="px-6 pt-4 pb-6 space-y-5">
          <div className="text-center">
            <h2 id="perfil-nombre" className="font-titulo text-2xl font-extrabold text-balance">{nombre}</h2>
            <p className="text-base text-gris dark:text-slate-400">{NOMBRE_ROL[role] ?? role}</p>
          </div>

          <dl className="divide-y divide-cielo dark:divide-slate-800 border-y border-cielo dark:border-slate-800 text-base">
            {datos.map(({ icono: Icono, rotulo, valor }) => (
              <div key={rotulo} className="py-2.5 flex items-start gap-3">
                <Icono className="w-4.5 h-4.5 mt-0.5 shrink-0 text-azul dark:text-blue-300" />
                <dt className="w-20 shrink-0 text-gris dark:text-slate-400">{rotulo}</dt>
                <dd className="min-w-0 font-medium break-words">{valor}</dd>
              </div>
            ))}
          </dl>

          {showChangePassword ? (
            <form onSubmit={handleChangePassword} className="p-4 rounded-xl bg-menu dark:bg-slate-800/60 space-y-3">
              <h3 className={tituloCls}>Cambiar contraseña</h3>
              <label className="block text-sm font-medium">
                <span className="block mb-1">Contraseña actual</span>
                <input type="password" autoComplete="current-password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className={campoCls} />
              </label>
              <label className="block text-sm font-medium">
                <span className="block mb-1">Contraseña nueva</span>
                <input type="password" autoComplete="new-password" required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className={campoCls} />
              </label>
              {passwordMsg && (
                <p role="status" className={`text-sm font-medium ${passwordSuccess ? 'text-azul-fuerte dark:text-blue-300' : 'text-anulada dark:text-rose-300'}`}>
                  {oracion(passwordMsg)}
                </p>
              )}
              <div className="flex justify-end gap-2">
                <Button type="button" variant="secondary" onClick={() => setShowChangePassword(false)}>Cancelar</Button>
                <Button type="submit" disabled={saving}>{saving ? 'Guardando…' : 'Guardar contraseña'}</Button>
              </div>
            </form>
          ) : (
            <>
              <section>
                <h3 className={tituloCls}>Qué puede hacer</h3>
                <ul className="mt-2 space-y-1.5 text-base">
                  {permisos.map((permiso) => (
                    <li key={permiso} className="flex items-start gap-2.5">
                      <Check className="w-4 h-4 mt-0.5 shrink-0 text-azul dark:text-blue-300" />
                      {permiso}
                    </li>
                  ))}
                </ul>
              </section>
              <Button variant="secondary" onClick={() => { setPasswordMsg(''); setShowChangePassword(true); }} className="w-full">
                <KeyRound className="w-4 h-4" />
                Cambiar contraseña
              </Button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

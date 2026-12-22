import React, { useState } from 'react';
import { Bell, Check, Trash2, Info, CheckCircle2, ScanLine, FileText } from 'lucide-react';

export interface NotificationItem {
  id: string;
  tipo: 'OCR' | 'REGISTRO' | 'NOTA' | 'SISTEMA';
  titulo: string;
  descripcion: string;
  tiempo: string;
  leido: boolean;
}

interface NotificationCenterProps {
  /** Clases de posición del panel; por defecto se abre debajo del botón. */
  posicionPanel?: string;
}

export const NotificationCenter: React.FC<NotificationCenterProps> = ({ posicionPanel = 'absolute right-0 mt-3' }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  const unreadCount = notifications.filter((n) => !n.leido).length;

  const markAllAsRead = () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, leido: true })));
  };

  const clearAll = () => {
    setNotifications([]);
  };

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="relative w-11 h-11 grid place-items-center rounded-lg text-texto dark:text-slate-200 hover:bg-azul-suave dark:hover:bg-slate-800 transition-colors cursor-pointer"
        title="Notificaciones"
        aria-label="Notificaciones"
        aria-expanded={isOpen}
      >
        <Bell className="w-5 h-5" />
        {unreadCount > 0 && (
          <span className="absolute top-0 right-0 flex items-center justify-center min-w-5 h-5 px-1 text-sm font-semibold text-white bg-anulada rounded-full">
            {unreadCount}
          </span>
        )}
      </button>

      {isOpen && (
        <div className={`${posicionPanel} w-80 max-w-[calc(100vw-2rem)] rounded-xl bg-white dark:bg-slate-900 border border-linea dark:border-slate-800 shadow-xl z-50 overflow-hidden`}>
          <div className="p-4 border-b border-linea dark:border-slate-800 flex items-center justify-between gap-3">
            <h2 className="font-titulo text-xl font-extrabold">Notificaciones</h2>
            <div className="flex items-center space-x-2">
              {unreadCount > 0 && (
                <button
                  onClick={markAllAsRead}
                  className="min-h-9 text-sm font-semibold text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 px-2 rounded-lg transition-colors cursor-pointer flex items-center gap-1"
                >
                  <Check className="w-3 h-3" /> Marcar leídas
                </button>
              )}
              {notifications.length > 0 && (
                <button
                  onClick={clearAll}
                  className="min-h-9 text-sm font-semibold text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 px-2 rounded-lg transition-colors cursor-pointer"
                  title="Limpiar todas"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              )}
            </div>
          </div>

          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
            {notifications.length === 0 ? (
              <div className="p-8 text-center text-gris dark:text-slate-400 text-base flex flex-col items-center justify-center gap-2">
                <CheckCircle2 className="w-7 h-7 text-azul" />
                <span>No tienes notificaciones pendientes</span>
              </div>
            ) : (
              notifications.map((n) => (
                <div
                  key={n.id}
                  className={`p-3.5 flex items-start space-x-3 transition-colors ${
                    n.leido ? 'bg-white dark:bg-slate-900' : 'bg-blue-50/50 dark:bg-slate-800/60 font-bold'
                  }`}
                >
                  <div className="mt-0.5">
                    {n.tipo === 'OCR' && <ScanLine className="w-4 h-4 text-blue-600" />}
                    {n.tipo === 'REGISTRO' && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                    {n.tipo === 'NOTA' && <FileText className="w-4 h-4 text-amber-600" />}
                    {n.tipo === 'SISTEMA' && <Info className="w-4 h-4 text-slate-500" />}
                  </div>
                  <div className="flex-1 text-left">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-semibold">
                        {n.titulo}
                      </p>
                      <span className="text-sm text-gris dark:text-slate-400">{n.tiempo}</span>
                    </div>
                    <p className="text-sm text-gris dark:text-slate-300 mt-0.5">
                      {n.descripcion}
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

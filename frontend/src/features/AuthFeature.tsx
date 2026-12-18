import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Church, Lock, User, AlertCircle, ArrowRight, CalendarDays } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { publicoService } from '../services/publico';
import { mensajeErrorApi } from '../services/bautismos';

const campoCls = 'w-full px-3 py-2.5 rounded-xl bg-slate-800 border border-slate-700 text-white placeholder-slate-500 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-blue-500';
const etiquetaCls = 'text-[10px] font-black text-slate-400 uppercase block mb-1.5';

export const AuthFeature: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  // Registro público de feligreses (para reservar desde el calendario)
  const [registro, setRegistro] = useState(false);
  const [r, setR] = useState({ nombres: '', apellido_paterno: '', apellido_materno: '', telefono: '', email: '' });
  const setCampo = (k: keyof typeof r, v: string) => setR((x) => ({ ...x, [k]: v }));

  const registrarse = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await publicoService.registrarse({ ...r, username: username.trim(), password });
      await login(username.trim(), password);
    } catch (err) {
      setError(mensajeErrorApi(err, 'NO SE PUDO CREAR LA CUENTA'));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(username.trim(), password.trim());
    } catch (err) {
      setError(
        (err as { response?: { status?: number } })?.response?.status === 401
          ? 'Credenciales inválidas. Verifica tu usuario y contraseña.'
          : 'No se pudo conectar con el servidor o cargar tu perfil. Verifica que el backend esté iniciado e intenta de nuevo.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
      <div className="w-full max-w-lg p-8 rounded-3xl bg-slate-900 border border-blue-900/50 shadow-2xl space-y-6">
        <div className="text-center space-y-2">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-blue-600 text-white font-black shadow-lg shadow-blue-600/30">
            <Church className="w-8 h-8" />
          </div>
          <h1 className="text-2xl font-black text-white uppercase tracking-tight">
            FIDES<span className="text-blue-500">SYSTEM</span>
          </h1>
          <p className="text-xs text-slate-400 font-semibold uppercase">
            PARROQUIA SANTÍSIMA TRINIDAD — LA PAZ
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs font-bold uppercase flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={registro ? registrarse : handleSubmit} className="space-y-4 text-left">
          {registro && (
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <label className={etiquetaCls}>NOMBRES *</label>
                <input className={campoCls} value={r.nombres} onChange={(e) => setCampo('nombres', e.target.value.toUpperCase())} required />
              </div>
              <div>
                <label className={etiquetaCls}>APELLIDO PATERNO *</label>
                <input className={campoCls} value={r.apellido_paterno} onChange={(e) => setCampo('apellido_paterno', e.target.value.toUpperCase())} required />
              </div>
              <div>
                <label className={etiquetaCls}>APELLIDO MATERNO</label>
                <input className={campoCls} value={r.apellido_materno} onChange={(e) => setCampo('apellido_materno', e.target.value.toUpperCase())} />
              </div>
              <div>
                <label className={etiquetaCls}>TELÉFONO</label>
                <input className={campoCls} value={r.telefono} onChange={(e) => setCampo('telefono', e.target.value)} inputMode="tel" />
              </div>
              <div>
                <label className={etiquetaCls}>CORREO</label>
                <input type="email" className={campoCls} value={r.email} onChange={(e) => setCampo('email', e.target.value)} />
              </div>
            </div>
          )}
          <div>
            <label className="text-[10px] font-black text-slate-400 uppercase block mb-1.5">
              {registro ? 'NOMBRE DE USUARIO *' : 'USUARIO O CORREO ELECTRÓNICO'}
            </label>
            <div className="relative">
              <User className="w-5 h-5 absolute left-3.5 top-3 text-slate-500" />
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                className="w-full pl-11 pr-4 py-2.5 rounded-xl bg-slate-800 border border-slate-700 text-white placeholder-slate-500 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="juanperez o juan@gmail.com"
              />
            </div>
          </div>

          <div>
            <label className="text-[10px] font-black text-slate-400 uppercase block mb-1.5">
              CONTRASEÑA
            </label>
            <div className="relative">
              <Lock className="w-5 h-5 absolute left-3.5 top-3 text-slate-500" />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full pl-11 pr-4 py-2.5 rounded-xl bg-slate-800 border border-slate-700 text-white placeholder-slate-500 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-black text-xs uppercase tracking-wider transition-all shadow-lg shadow-blue-600/20 flex items-center justify-center gap-2 cursor-pointer mt-2"
          >
            <span>{loading ? 'ESPERE...' : registro ? 'CREAR MI CUENTA' : 'INGRESAR AL SISTEMA'}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        <div className="space-y-2 text-center">
          <button type="button" onClick={() => { setRegistro(!registro); setError(''); }}
            className="text-xs font-bold text-blue-400 hover:text-blue-300 uppercase cursor-pointer">
            {registro ? '¿Ya tienes cuenta? Inicia sesión' : '¿Eres feligrés y no tienes cuenta? Regístrate'}
          </button>
          <button type="button" onClick={() => navigate('/calendario')}
            className="w-full py-2.5 rounded-xl border border-slate-700 text-slate-300 hover:bg-slate-800 text-xs font-black uppercase flex items-center justify-center gap-2 cursor-pointer">
            <CalendarDays className="w-4 h-4" /> VER HORARIOS DE MISAS Y RESERVAR
          </button>
        </div>


      </div>
    </div>
  );
};

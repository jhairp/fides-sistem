import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, CalendarDays } from 'lucide-react';
import { Logo } from '../components/common/Logo';
import { useAuth } from '../hooks/useAuth';
import { publicoService } from '../services/publico';
import { mensajeErrorApi } from '../services/bautismos';

const campoCls = 'w-full h-[52px] px-3.5 rounded-lg bg-white border border-borde-campo text-texto text-base font-medium';
const etiquetaCls = 'text-base font-medium block mb-1.5';

export const AuthFeature: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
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

  const datoPersonal = (k: keyof typeof r, etiqueta: string, props: React.InputHTMLAttributes<HTMLInputElement> = {}, mayusculas = true) => (
    <label className="block min-w-0">
      <span className={etiquetaCls}>{etiqueta}</span>
      <input className={campoCls} value={r[k]} onChange={(e) => setCampo(k, mayusculas ? e.target.value.toUpperCase() : e.target.value)} {...props} />
    </label>
  );

  return (
    <div className="min-h-screen bg-ingreso text-texto flex flex-col lg:flex-row justify-center gap-x-[clamp(24px,7vw,120px)] px-4 sm:px-8 lg:px-20">
      <div className="flex flex-col justify-center gap-5 pt-10 lg:py-12 lg:flex-1 lg:max-w-[560px]">
        <h1><Logo tono="color" className="w-44 lg:w-full lg:max-w-[500px]" /></h1>
        <p className="text-lg lg:text-[22px] leading-snug max-w-[24em] text-balance">
          Los libros, los sacramentos y la agenda de la Parroquia Santísima Trinidad.
        </p>
        <Link to="/calendario" className="self-start min-h-12 inline-flex items-center gap-2.5 text-lg font-semibold text-azul-fuerte underline underline-offset-4">
          <CalendarDays className="w-6 h-6" />
          Ver horarios de misas y reservar
        </Link>
      </div>

      {/* Portal: el arco es la entrada del templo */}
      <div className="w-full max-w-[540px] mx-auto lg:mx-0 lg:shrink mt-8 lg:mt-14 flex rounded-t-[270px] bg-blue-300 px-4 pt-4 sm:px-10 sm:pt-10">
        <form onSubmit={registro ? registrarse : handleSubmit} className="flex-1 min-w-0 flex flex-col gap-5 rounded-t-[230px] bg-white px-5 sm:px-12 pt-16 pb-12">
          <Logo tono="color" variante="simbolo" alt="" className="w-24 self-center" />
          <h2 className="mb-1 font-titulo text-[32px] leading-none font-extrabold text-center">
            {registro ? 'Crea tu cuenta' : 'Ingresa a tu cuenta'}
          </h2>

          {error && (
            <div role="alert" className="p-3 rounded-lg bg-anulada-suave text-anulada text-base font-medium flex items-start gap-2">
              <AlertCircle className="w-5 h-5 mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {registro && (
            <>
              {datoPersonal('nombres', 'Nombres', { required: true, autoComplete: 'given-name' })}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-3 gap-y-5 items-end">
                {datoPersonal('apellido_paterno', 'Apellido paterno', { required: true })}
                {datoPersonal('apellido_materno', 'Apellido materno (opcional)')}
                {datoPersonal('telefono', 'Teléfono (opcional)', { inputMode: 'tel', autoComplete: 'tel' }, false)}
                {datoPersonal('email', 'Correo (opcional)', { type: 'email', autoComplete: 'email' }, false)}
              </div>
            </>
          )}

          <label className="block">
            <span className={etiquetaCls}>{registro ? 'Nombre de usuario' : 'Usuario o correo'}</span>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              autoComplete="username"
              autoCapitalize="none"
              className={campoCls}
            />
          </label>

          <label className="block">
            <span className={etiquetaCls}>Contraseña</span>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              autoComplete={registro ? 'new-password' : 'current-password'}
              className={campoCls}
            />
          </label>

          <button
            type="submit"
            disabled={loading}
            className="mt-1 w-full min-h-[54px] rounded-lg bg-azul hover:bg-azul-fuerte text-white text-lg font-semibold transition-colors cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {loading ? (registro ? 'Creando cuenta…' : 'Ingresando…') : registro ? 'Crear cuenta' : 'Ingresar'}
          </button>

          <p className="text-center text-base text-gris">
            {registro ? '¿Ya tienes cuenta?' : '¿Eres feligrés y no tienes cuenta?'}
            <br />
            <button
              type="button"
              onClick={() => { setRegistro(!registro); setError(''); }}
              className="min-h-11 font-semibold text-azul-fuerte underline underline-offset-4 cursor-pointer"
            >
              {registro ? 'Ingresa' : 'Regístrate'}
            </button>
          </p>
        </form>
      </div>
    </div>
  );
};

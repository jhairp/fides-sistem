import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { AlertCircle, CalendarDays, Eye, EyeOff } from 'lucide-react';
import { BotonTema } from '../components/common/BotonTema';
import { Logo } from '../components/common/Logo';
import { useAuth } from '../hooks/useAuth';
import { publicoService } from '../services/publico';
import { mensajeErrorApi } from '../services/bautismos';
import { oracion } from '../utils/texto';
import { Transicion } from '../components/common/Transicion';

const campoCls = 'w-full h-12 lg:h-11 px-3.5 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-texto dark:text-slate-100 text-base font-medium';
const etiquetaCls = 'text-sm font-medium block mb-1.5';
const pestanaCls = 'min-h-11 lg:min-h-10 rounded-md text-base font-semibold transition-colors cursor-pointer';

/** Naves de la capilla en azules, con la paloma al fondo. Es solo decoración; el alto se da en `className`. */
const Naves: React.FC<{ className?: string; volando: boolean }> = ({ className = '', volando }) => (
  <div aria-hidden="true" className={`aspect-[600/640] ${className}`}>
    <svg viewBox="0 0 600 640" className="w-full h-full">
      <path d="M0 640V300a300 300 0 0 1 600 0v340z" className="fill-blue-500" />
      <path d="M60 640V310a240 240 0 0 1 480 0v330z" className="fill-blue-400" />
      <path d="M120 640V320a180 180 0 0 1 360 0v320z" className="fill-blue-300" />
      <path d="M178 640V330a122 122 0 0 1 244 0v310z" className="fill-white dark:fill-slate-950" />
    </svg>
    <Logo variante="simbolo" alt="" aleteo={volando} className="absolute left-[35.5%] top-[48%] w-[29%]" />
  </div>
);

export const AuthFeature: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [verClave, setVerClave] = useState(false);
  const { login } = useAuth();
  // Registro público de feligreses (para reservar desde el calendario)
  const { pathname } = useLocation();
  const [registro, setRegistro] = useState(pathname === '/registro');
  const [r, setR] = useState({ nombres: '', apellido_paterno: '', apellido_materno: '', telefono: '', email: '' });
  const setCampo = (k: keyof typeof r, v: string) => setR((x) => ({ ...x, [k]: v }));

  const cambiarModo = (crear: boolean) => {
    setRegistro(crear);
    setError('');
  };

  const registrarse = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await publicoService.registrarse({ ...r, username: username.trim(), password });
      await login(username.trim(), password);
    } catch (err) {
      setError(oracion(mensajeErrorApi(err, 'No se pudo crear la cuenta. Intenta de nuevo.')));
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
          ? 'El usuario o la contraseña no coinciden. Revísalos e intenta de nuevo.'
          : 'No se pudo conectar con el sistema. Revisa tu conexión e intenta de nuevo.'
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
    <div className="min-h-dvh bg-white dark:bg-slate-950 text-texto dark:text-slate-100 lg:grid lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
      {/* En teléfono es una franja; en escritorio, la mitad de la pantalla y queda fija al desplazar el registro */}
      <section className="relative overflow-hidden bg-azul dark:bg-azul-fuerte text-white h-41 sm:h-52 lg:h-dvh lg:sticky lg:top-0 px-5 sm:px-8 lg:px-14 pt-5 sm:pt-8 lg:pt-12">
        <Naves volando={loading} className="absolute -right-8 -bottom-6 h-44 sm:right-8 sm:-bottom-10 sm:h-60 lg:bottom-0 lg:h-[58%] lg:right-auto lg:left-1/2 lg:-translate-x-1/2" />

        <div className="relative max-w-[185px] sm:max-w-sm lg:max-w-xl">
          <h1><Logo tono="blanco" className="w-32 sm:w-40 lg:w-48" /></h1>
          <p className="mt-2 lg:mt-6 font-titulo font-bold text-base sm:text-xl lg:text-[clamp(26px,2.5vw,36px)] leading-snug lg:leading-tight text-balance">
            Los libros, los sacramentos y la agenda de todas las capillas
          </p>
        </div>
      </section>

      <section className="flex flex-col px-5 sm:px-8 lg:px-14 py-6 lg:py-10">
        <div className="order-last lg:order-first self-center lg:self-end mt-6 lg:mt-0 lg:mb-6 flex items-center gap-2">
        <Link to="/calendario" className="min-h-11 inline-flex items-center gap-2 text-base font-semibold text-azul dark:text-blue-300 hover:underline underline-offset-4">
          <CalendarDays className="w-5 h-5" />
          Ver capillas y reservar misa
        </Link>
        <BotonTema />
        </div>

        <form onSubmit={registro ? registrarse : handleSubmit} className={`w-full mx-auto lg:my-auto space-y-5 ${registro ? 'max-w-lg' : 'max-w-sm 2xl:max-w-md'}`}>
          <div role="group" aria-label="Ingresar o crear una cuenta" className="grid grid-cols-2 gap-1 p-1 rounded-lg bg-cielo dark:bg-slate-900">
            {([[false, 'Ingresar'], [true, 'Crear cuenta']] as const).map(([crear, texto]) => (
              <button
                key={texto}
                type="button"
                aria-pressed={registro === crear}
                onClick={() => cambiarModo(crear)}
                className={`${pestanaCls} ${registro === crear ? 'bg-white dark:bg-slate-700 text-azul dark:text-slate-100' : 'text-gris dark:text-slate-400 hover:text-texto dark:hover:text-slate-100'}`}
              >
                {texto}
              </button>
            ))}
          </div>

          <Transicion clave={registro ? 'registro' : 'ingreso'} className="space-y-5">
          <div className="pt-1">
            <h2 className="font-titulo text-[28px] leading-tight font-extrabold">{registro ? 'Crea tu cuenta' : 'Ingresa a tu cuenta'}</h2>
            <p className="mt-1 text-base text-gris dark:text-slate-400">
              {registro ? 'Es para feligreses: reserva misas y revisa tus reservas.' : 'Usa el usuario que te dio la parroquia o el que creaste.'}
            </p>
          </div>

          {error && (
            <div role="alert" className="p-3 rounded-lg bg-anulada-suave dark:bg-rose-950/40 text-anulada dark:text-rose-300 text-base font-medium flex items-start gap-2">
              <AlertCircle className="w-5 h-5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {registro && (
            <>
              {datoPersonal('nombres', 'Nombres', { required: true, autoComplete: 'given-name' })}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-5">
                {datoPersonal('apellido_paterno', 'Apellido paterno', { required: true, autoComplete: 'family-name' })}
                {datoPersonal('apellido_materno', 'Apellido materno (opcional)')}
                {datoPersonal('telefono', 'Teléfono (opcional)', { type: 'tel', autoComplete: 'tel' }, false)}
                {datoPersonal('email', 'Correo (opcional)', { type: 'email', autoComplete: 'email' }, false)}
              </div>
            </>
          )}

          <div className={registro ? 'grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-5 pt-5 border-t border-linea dark:border-slate-700' : 'space-y-5'}>
            <label className="block min-w-0">
              <span className={etiquetaCls}>{registro ? 'Nombre de usuario' : 'Usuario o correo'}</span>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                className={campoCls}
              />
            </label>

            <div className="min-w-0">
              <label htmlFor="clave" className={etiquetaCls}>Contraseña</label>
              <div className="relative">
                <input
                  id="clave"
                  type={verClave ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={registro ? 8 : undefined}
                  autoComplete={registro ? 'new-password' : 'current-password'}
                  autoCapitalize="none"
                  spellCheck={false}
                  aria-describedby={registro ? 'clave-ayuda' : undefined}
                  className={`${campoCls} pr-12`}
                />
                <button
                  type="button"
                  onClick={() => setVerClave((v) => !v)}
                  aria-label={verClave ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                  className="absolute inset-y-0 right-0 w-12 grid place-items-center rounded-lg text-gris dark:text-slate-400 hover:text-texto dark:hover:text-slate-100 cursor-pointer"
                >
                  {verClave ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
              {registro && <p id="clave-ayuda" className="mt-1.5 text-sm text-gris dark:text-slate-400">Mínimo 8 caracteres, no solo números.</p>}
            </div>
          </div>
          </Transicion>

          <button
            type="submit"
            disabled={loading}
            className="w-full min-h-12 rounded-lg bg-azul hover:bg-azul-fuerte text-white text-lg font-semibold transition-colors cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {loading ? (registro ? 'Creando cuenta…' : 'Ingresando…') : registro ? 'Crear cuenta' : 'Ingresar'}
          </button>
        </form>
      </section>
    </div>
  );
};

import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { ThemeProvider } from './hooks/useTheme';
import { AuthProvider, useAuth } from './hooks/useAuth';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { DashboardFeature } from './features/dashboard/DashboardFeature';
import { PersonasFeature } from './features/personas/PersonasFeature';
import { BusquedaSacramentosFeature } from './features/BusquedaSacramentosFeature';
import { BautismosFeature } from './features/bautismos/BautismosFeature';
import { MatrimoniosFeature } from './features/matrimonios/MatrimoniosFeature';
import { ComunionesFeature, ConfirmacionesFeature } from './features/sacramentosSimples/SacramentoSimpleFeature';
import { PlantillasCertificadoFeature } from './features/plantillas/PlantillasCertificadoFeature';
import { PreciosCertificadoFeature } from './features/preciosCertificado/PreciosCertificadoFeature';
import { NotasMarginalesFeature } from './features/notas/NotasMarginalesFeature';
import { CapillasFeature } from './features/capillas/CapillasFeature';
import { SacerdotesFeature } from './features/sacerdotes/SacerdotesFeature';
import { EventosAsignadosFeature } from './features/eventosAsignados/EventosAsignadosFeature';
import { ParroquiasFeature } from './features/ParroquiasFeature';
import { LibrosFeature } from './features/libros/LibrosFeature';
import { OCRFeature } from './features/OCRFeature';
import { UsuariosFeature } from './features/UsuariosFeature';
import { RolesFeature } from './features/RolesFeature';
import { EventosFeature } from './features/eventos/EventosFeature';
import { TiposEventoFeature } from './features/tiposEvento/TiposEventoFeature';
import { HorariosFeature } from './features/horarios/HorariosFeature';
import { ContabilidadFeature } from './features/contabilidad/ContabilidadFeature';
import { AuditoriaFeature } from './features/AuditoriaFeature';
import { AuthFeature } from './features/AuthFeature';
import { CalendarioPublicoFeature } from './features/calendarioPublico/CalendarioPublicoFeature';
import { CapillaPublicaFeature } from './features/calendarioPublico/CapillaPublicaFeature';
import { CapillasPublicasFeature } from './features/calendarioPublico/CapillasPublicasFeature';
import { MisReservasFeature } from './features/calendarioPublico/MisReservasFeature';
import { CalendarioPublicoLayout } from './features/calendarioPublico/CalendarioPublicoLayout';
import { getRouteRoles, getDefaultPathForRole, type UserRole } from './utils/navigationConfig';
import { Transicion } from './components/common/Transicion';
import { PantallaCarga } from './components/common/Cargando';

interface ProtectedRouteProps {
  children: React.ReactNode;
  path: string;
}

const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ children, path }) => {
  const { user } = useAuth();
  
  const userRole = (user?.role || 'FELIGRES') as UserRole;
  const defaultRedirect = getDefaultPathForRole(userRole);

  if (!user) return <Navigate to={defaultRedirect} replace />;

  const allowedRoles = getRouteRoles(path);
  if (!allowedRoles.includes(userRole)) {
    return <Navigate to={defaultRedirect} replace />;
  }
  
  return <>{children}</>;
};

const MainLayout: React.FC = () => {
  const { isAuthenticated, user } = useAuth();
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const { pathname } = useLocation();

  // Sin sesión se entra por las capillas; las páginas del personal piden iniciar sesión
  if (!isAuthenticated) {
    const roles = getRouteRoles(pathname);
    const esDelPersonal = roles.length > 0 && !roles.includes('FELIGRES');
    return (
      <Routes>
        <Route path="/calendario" element={<CalendarioPublicoLayout><CapillasPublicasFeature /></CalendarioPublicoLayout>} />
        <Route path="/calendario/:id" element={<CalendarioPublicoLayout><CapillaPublicaFeature /></CalendarioPublicoLayout>} />
        <Route path="/calendario/:id/reservar" element={<CalendarioPublicoLayout><CalendarioPublicoFeature /></CalendarioPublicoLayout>} />
        <Route path="/login" element={<AuthFeature />} />
        <Route path="/registro" element={<AuthFeature key="registro" />} />
        <Route path="*" element={esDelPersonal ? <AuthFeature /> : <Navigate to="/calendario" replace />} />
      </Routes>
    );
  }

  const userRole = (user?.role || 'FELIGRES') as UserRole;
  const defaultPath = getDefaultPathForRole(userRole);

  return (
    <div className="min-h-screen bg-bruma dark:bg-slate-950 text-texto dark:text-slate-100">
      <Navbar
        isMobileMenuOpen={isMobileMenuOpen}
        setIsMobileMenuOpen={setIsMobileMenuOpen}
      />

      <div className="lg:flex">
        <Sidebar
          isMobileMenuOpen={isMobileMenuOpen}
          setIsMobileMenuOpen={setIsMobileMenuOpen}
        />

        <main className="flex-1 min-w-0 max-w-[1600px] px-4 sm:px-6 xl:px-8 py-5 lg:pt-6 lg:pb-10">
          <Transicion clave={pathname}>
          <Routes>
            <Route path="/" element={<Navigate to={defaultPath} replace />} />
            
            {/* Sección Sacramentos */}
            <Route path="/dashboard" element={<ProtectedRoute path="/dashboard"><DashboardFeature /></ProtectedRoute>} />
            <Route path="/personas" element={<ProtectedRoute path="/personas"><PersonasFeature /></ProtectedRoute>} />
            <Route path="/busqueda-sacramentos" element={<ProtectedRoute path="/busqueda-sacramentos"><BusquedaSacramentosFeature /></ProtectedRoute>} />
            <Route path="/bautismos" element={<ProtectedRoute path="/bautismos"><BautismosFeature /></ProtectedRoute>} />
            <Route path="/matrimonios" element={<ProtectedRoute path="/matrimonios"><MatrimoniosFeature /></ProtectedRoute>} />
            <Route path="/comuniones" element={<ProtectedRoute path="/comuniones"><ComunionesFeature /></ProtectedRoute>} />
            <Route path="/confirmaciones" element={<ProtectedRoute path="/confirmaciones"><ConfirmacionesFeature /></ProtectedRoute>} />
            <Route path="/notas" element={<ProtectedRoute path="/notas"><NotasMarginalesFeature /></ProtectedRoute>} />

            {/* Sección Herramientas */}
            <Route path="/ocr" element={<ProtectedRoute path="/ocr"><OCRFeature /></ProtectedRoute>} />
            <Route path="/capillas" element={<ProtectedRoute path="/capillas"><CapillasFeature /></ProtectedRoute>} />
            <Route path="/parroquias" element={<ProtectedRoute path="/parroquias"><ParroquiasFeature /></ProtectedRoute>} />
            <Route path="/sacerdotes" element={<ProtectedRoute path="/sacerdotes"><SacerdotesFeature /></ProtectedRoute>} />
            <Route path="/eventos-asignados" element={<ProtectedRoute path="/eventos-asignados"><EventosAsignadosFeature /></ProtectedRoute>} />
            <Route path="/plantillas-certificado" element={<ProtectedRoute path="/plantillas-certificado"><PlantillasCertificadoFeature /></ProtectedRoute>} />
            <Route path="/precios-certificado" element={<ProtectedRoute path="/precios-certificado"><PreciosCertificadoFeature /></ProtectedRoute>} />
            <Route path="/libros" element={<ProtectedRoute path="/libros"><LibrosFeature /></ProtectedRoute>} />
            <Route path="/eventos" element={<ProtectedRoute path="/eventos"><EventosFeature /></ProtectedRoute>} />
            <Route path="/tipos-evento" element={<ProtectedRoute path="/tipos-evento"><TiposEventoFeature /></ProtectedRoute>} />
            <Route path="/horarios" element={<ProtectedRoute path="/horarios"><HorariosFeature /></ProtectedRoute>} />
            <Route path="/calendario" element={<ProtectedRoute path="/calendario"><CapillasPublicasFeature /></ProtectedRoute>} />
            <Route path="/calendario/:id" element={<ProtectedRoute path="/calendario"><CapillaPublicaFeature /></ProtectedRoute>} />
            <Route path="/calendario/:id/reservar" element={<ProtectedRoute path="/calendario"><CalendarioPublicoFeature /></ProtectedRoute>} />
            <Route path="/mis-reservas" element={<ProtectedRoute path="/mis-reservas"><MisReservasFeature /></ProtectedRoute>} />
            <Route path="/contabilidad" element={<ProtectedRoute path="/contabilidad"><ContabilidadFeature /></ProtectedRoute>} />
            
            {/* Sección Administración */}
            <Route path="/usuarios" element={<ProtectedRoute path="/usuarios"><UsuariosFeature /></ProtectedRoute>} />
            <Route path="/roles" element={<ProtectedRoute path="/roles"><RolesFeature /></ProtectedRoute>} />
            <Route path="/auditoria" element={<ProtectedRoute path="/auditoria"><AuditoriaFeature /></ProtectedRoute>} />
            
            <Route path="*" element={<Navigate to={defaultPath} replace />} />
          </Routes>
          </Transicion>
        </main>
      </div>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <MainLayout />
        </BrowserRouter>
        <PantallaCarga />
      </AuthProvider>
    </ThemeProvider>
  );
};

export default App;

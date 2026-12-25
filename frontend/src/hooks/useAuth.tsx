import React, { createContext, useContext, useState, useEffect } from 'react';
import type { AuthUser } from '../domain/types';
import { apiService } from '../services/api';

interface AuthContextType {
  user: AuthUser | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (username: string, password_hash: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('token'));
  const [user, setUser] = useState<AuthUser | null>(() => {
    const saved = localStorage.getItem('user');
    return saved ? JSON.parse(saved) : null;
  });

  const logout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  };

  useEffect(() => {
    const handleUnauthorized = () => {
      logout();
    };
    window.addEventListener('auth-unauthorized', handleUnauthorized);
    return () => {
      window.removeEventListener('auth-unauthorized', handleUnauthorized);
    };
  }, []);

  // El perfil (rol, capillas) siempre viene del backend; si no se puede cargar, se cierra la sesión
  const refreshUser = () =>
    apiService
      .getCurrentUser()
      .then((currentUser: AuthUser) => {
        setUser(currentUser);
        localStorage.setItem('user', JSON.stringify(currentUser));
      })
      .catch(() => logout());

  // Al abrir la app con una sesión guardada, refrescar el perfil (evita roles vacíos o desactualizados)
  useEffect(() => {
    if (localStorage.getItem('token')) refreshUser();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const login = async (username: string, password_hash: string) => {
    const data = await apiService.login(username, password_hash);
    const accessToken = data.access;
    localStorage.setItem('token', accessToken);

    // Cargar el perfil real del usuario desde el backend
    try {
      const currentUser = await apiService.getCurrentUser();
      setUser(currentUser);
      // La sesión se abre ya con el rol: antes, el personal caía en la vista de los feligreses
      setToken(accessToken);
      localStorage.setItem('user', JSON.stringify(currentUser));
    } catch {
      // Sin perfil real no hay rol: no se inventa un usuario de respaldo
      logout();
      throw new Error('PERFIL_NO_DISPONIBLE');
    }
  };

  return (
    <AuthContext.Provider value={{ user, token, isAuthenticated: !!token, login, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth debe ser usado dentro de un AuthProvider');
  }
  return context;
};

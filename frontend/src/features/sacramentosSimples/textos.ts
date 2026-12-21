import type { TipoSacramentoSimple } from '../../domain/types';

export interface TextosSimple {
  nombre: string;        // "PRIMERA COMUNIÓN"
  titular: string;       // leyenda del titular en el formulario
  columna: string;       // encabezado de la columna del titular
  libro: string;         // etiqueta del selector de libro
  titulo: string;        // título de la pantalla
  nuevo: string;         // botón de nueva partida
}

export const TEXTOS_SIMPLE: Record<TipoSacramentoSimple, TextosSimple> = {
  COMUNION: {
    nombre: 'PRIMERA COMUNIÓN',
    titular: 'COMULGANTE',
    columna: 'Comulgante',
    libro: 'LIBRO DE PRIMERAS COMUNIONES',
    titulo: 'REGISTRO DE PARTIDAS DE PRIMERA COMUNIÓN',
    nuevo: 'NUEVA PARTIDA DE PRIMERA COMUNIÓN',
  },
  CONFIRMACION: {
    nombre: 'CONFIRMACIÓN',
    titular: 'CONFIRMADO',
    columna: 'Confirmado',
    libro: 'LIBRO DE CONFIRMACIONES',
    titulo: 'REGISTRO DE PARTIDAS DE CONFIRMACIÓN',
    nuevo: 'NUEVA PARTIDA DE CONFIRMACIÓN',
  },
};

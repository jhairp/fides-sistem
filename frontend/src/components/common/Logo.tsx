import React from 'react';

interface LogoProps {
  /** `completo`: la palabra con la paloma como tilde. `simbolo`: solo la paloma (menos de 72 px de ancho). */
  variante?: 'completo' | 'simbolo';
  /** Texto alternativo; vacío cuando el nombre ya está escrito al lado. */
  alt?: string;
  /** `auto` pasa a blanco en modo oscuro; `color` es siempre café (fondos claros) y `blanco`, siempre blanco (fondo café). */
  tono?: 'auto' | 'color' | 'blanco';
  /** La paloma aletea (cargas y cambios de página); se queda quieta si la persona pidió menos movimiento. */
  aleteo?: boolean;
  className?: string;
}

const LETRAS =
  'M0 150C0 115.48 27.98 87.5 62.5 87.5C80.34 87.5 96.44 94.98 107.83 106.97L88.96 123.43C82.18 116.67 72.83 112.5 62.5 112.5C41.79 112.5 25 129.29 25 150C25 170.71 41.79 187.5 62.5 187.5C72.83 187.5 82.18 183.33 88.96 176.57L107.83 193.03C96.44 205.02 80.34 212.5 62.5 212.5C27.98 212.5 0 184.52 0 150ZM123.5 150C123.5 115.48 151.48 87.5 186 87.5C220.52 87.5 248.5 115.48 248.5 150C248.5 184.52 220.52 212.5 186 212.5C151.48 212.5 123.5 184.52 123.5 150ZM148.5 150C148.5 170.71 165.29 187.5 186 187.5C206.71 187.5 223.5 170.71 223.5 150C223.5 129.29 206.71 112.5 186 112.5C165.29 112.5 148.5 129.29 148.5 150ZM265.5 87.5H290.5V96.2Q303.47 87.5 320 87.5Q342.66 87.5 358.64 103.86Q374.5 120.1 374.5 143V212.5H349.5V143Q349.5 130.28 340.76 121.33Q332.13 112.5 320 112.5Q307.87 112.5 299.24 121.33Q290.5 130.28 290.5 143V212.5H265.5ZM482 70.5H470Q461.92 70.5 456.21 76.21Q450.5 81.92 450.5 90V99.5H478V124.5H450.5V212.5H425.5V124.5H402V99.5H425.5V90Q425.5 71.57 438.53 58.53Q451.57 45.5 470 45.5H482ZM489.5 150C489.5 115.48 517.48 87.5 552 87.5C582.94 87.5 608.63 109.98 613.62 139.5C614.2 142.91 614.5 146.42 614.5 150C614.5 153.93 614.14 157.77 613.44 161.5H516.3C521.15 176.58 535.3 187.5 552 187.5C563.58 187.5 573.94 182.25 580.82 174L601.24 188.49C589.8 203.11 572 212.5 552 212.5C517.48 212.5 489.5 184.52 489.5 150ZM588.01 139.5C583.47 123.9 569.07 112.5 552 112.5C534.93 112.5 520.53 123.9 515.99 139.5H588.01Z';

const PALOMA_TILDE = {
  cuerpo: 'M517.69 74.72C540.96 66.48 552.92 51.71 562.67 34.27C569.16 22.49 574.79 11.76 585.14 9.23C592.68 7.47 598.81 10.69 603.28 16.49C595.69 17.77 592.42 23.42 590.84 31.31C585.71 55.98 561.26 75.93 517.69 74.72Z',
  alaMayor: 'M568.83 19.64Q565.75 24.19 561.34 32.21Q560.97 32.89 560.79 33.22Q558.17 37.9 555.47 41.97C539.3 32.51 532.22 14.17 536.75 -10.3C553.02 -2.73 565.26 7.75 568.83 19.64Z',
  alaMenor: 'M554.25 43.77Q551.24 48.13 548.13 51.73C531.71 46.77 518.92 35.71 513.88 20.1C521.42 19.3 529.38 20.55 536.87 23.63Q537.06 24.1 537.26 24.56Q542.61 36.95 554.25 43.77Z',
};

const PALOMA_SIMBOLO = {
  cuerpo: 'M6 176C56 164 84 136 108 102C124 79 138 58 160 55C176 53 188 61 196 74C180 75 172 86 167 102C151 152 96 188 6 176Z',
  alaMayor: 'M123.93 73.02Q116.57 81.78 105.69 97.44Q104.77 98.77 104.32 99.4Q97.88 108.53 91.4 116.38C59.96 93.25 49.27 53.71 64 4C96.06 23.24 119.13 47.62 123.93 73.02Z',
  alaMenor: 'M88.48 119.85Q81.3 128.21 74.07 135.01C41.12 121.14 17.04 95.45 10 62C25.79 62 42 66.31 56.85 74.33Q57.14 75.34 57.45 76.34Q65.84 103.18 88.48 119.85Z',
};

/** Logo de Confé. El tamaño se da con el ancho en `className` (por ejemplo, `w-32`). */
export const Logo: React.FC<LogoProps> = ({ variante = 'completo', alt = 'Confé', tono = 'auto', aleteo = false, className = '' }) => {
  const completo = variante === 'completo';
  const paloma = completo ? PALOMA_TILDE : PALOMA_SIMBOLO;
  const relleno = { auto: 'fill-azul dark:fill-white', color: 'fill-azul', blanco: 'fill-white' }[tono];
  // Cada ala gira desde donde se une al cuerpo
  const ala = aleteo ? 'animate-aleteo motion-reduce:animate-none [transform-box:fill-box]' : '';
  return (
    <svg
      viewBox={completo ? '0 -12 616 226' : '4 2 194 178'}
      className={`block h-auto shrink-0 ${aleteo ? 'overflow-visible animate-planeo motion-reduce:animate-none' : ''} ${className}`}
      role={alt ? 'img' : undefined}
      aria-label={alt || undefined}
      aria-hidden={alt ? undefined : true}
    >
      {completo && <path className={relleno} d={LETRAS} />}
      <path className={relleno} d={paloma.cuerpo} />
      <path className={`${{ auto: 'fill-blue-400 dark:fill-blue-200', color: 'fill-blue-400', blanco: 'fill-blue-200' }[tono]} origin-[85%_100%] ${ala}`} d={paloma.alaMayor} />
      <path className={`fill-blue-300 origin-[95%_95%] [animation-delay:80ms] ${ala}`} d={paloma.alaMenor} />
    </svg>
  );
};

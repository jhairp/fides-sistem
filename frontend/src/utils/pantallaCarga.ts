// Estado de la pantalla de carga (`PantallaCarga`). Varias esperas a la vez comparten una sola pantalla
const MINIMO_MS = 700; // un aleteo completo: evita el parpadeo

let esperas: { texto: string }[] = [];
let texto: string | undefined;
let desde = 0;
let cierre: ReturnType<typeof setTimeout> | undefined;
const oyentes = new Set<() => void>();

const mostrar = (nuevo?: string) => {
  texto = nuevo;
  oyentes.forEach((avisar) => avisar());
};

/** Oscurece la pantalla de inmediato. Devuelve la función que termina la espera; se cierra al terminar todas. */
export const esperar = (mensaje = 'Cargando…') => {
  const espera = { texto: mensaje };
  esperas.push(espera);
  clearTimeout(cierre);
  desde = Date.now();
  mostrar(mensaje);
  return () => {
    esperas = esperas.filter((e) => e !== espera);
    clearTimeout(cierre);
    if (esperas.length === 0) cierre = setTimeout(mostrar, Math.max(0, desde + MINIMO_MS - Date.now()));
  };
};

export const suscribirCarga = (avisar: () => void) => {
  oyentes.add(avisar);
  return () => { oyentes.delete(avisar); };
};
export const textoCarga = () => texto;

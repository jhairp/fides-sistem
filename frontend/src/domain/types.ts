export type EstadoPersona = 'ACTIVO' | 'INACTIVO' | 'FALLECIDO';

export interface Persona {
  id?: string;
  estado?: EstadoPersona;
  nombres: string;
  apellido_paterno: string;
  apellido_materno?: string;
  ci?: string;
  fecha_nacimiento?: string;
  lugar_nacimiento?: string;
  sexo?: 'M' | 'F';
  estado_civil?: string;
  domicilio?: string;
  telefono?: string;
  nombre_completo?: string;
  tipo_persona?: string;
  reg_civil_oficialia?: string;
  reg_civil_libro?: string;
  reg_civil_partida?: string;
}

export interface Capilla {
  id: string;
  nombre: string;
  parroquia?: string;
  parroquia_nombre?: string;
  telefono?: string;
  whatsapp?: string | null;
  es_sede_principal?: boolean;
  ciudad?: string;
  municipio?: string;
  provincia?: string | null;
  pais?: string;
  direccion?: string;
  coordenadas_gps?: string;
  coordenadas?: string;
  capacidad_personas?: number;
  estado: string;
  /** Qué le falta para aparecer en el calendario público ([] = visible) */
  faltantes_calendario?: string[];
  /** Ids de sus fotos (ver `urlFoto`); la primera es la portada */
  fotos?: string[];
  /** Creada solo con el nombre desde una partida (lugar de bautismo) */
  registro_minimo?: boolean;
  /** Plantilla de certificado por sacramento (vacío = la base) */
  plantilla_bautismo?: string | null;
  plantilla_matrimonio?: string | null;
  plantilla_comunion?: string | null;
  plantilla_confirmacion?: string | null;
}

/** Lugar de bautismo: cualquier capilla, solo id y nombre. */
export interface CapillaOpcion {
  id: string;
  nombre: string;
  registro_minimo?: boolean;
}

/** Motivo obligatorio al editar una partida. */
export type TipoMotivoEdicion = 'ERROR_DIGITACION' | 'CORRECCION_ARZOBISPADO' | 'ACTUALIZACION';
export interface MotivoEdicion {
  tipo: TipoMotivoEdicion;
  detalle: string;
}

export type TipoPlantilla = 'BAUTISMO' | 'MATRIMONIO' | 'COMUNION' | 'CONFIRMACION';

/** Elemento del lienzo de una plantilla (posición en mm sobre A4, origen arriba a la izquierda). */
export interface ElementoPlantilla {
  id: string;
  tipo: 'texto' | 'campo' | 'linea';
  x: number;
  y: number;
  /** Ancho de la caja (0 = una línea libre). En una línea, su largo. */
  ancho: number;
  texto?: string;
  campo?: string;
  etiqueta?: string;
  etiqueta_negrita?: boolean;
  tamano?: number;
  fuente?: 'Helvetica' | 'Times';
  negrita?: boolean;
  cursiva?: boolean;
  alineacion?: 'izquierda' | 'centro' | 'derecha';
  /** Reduce la letra para que el dato quepa en una línea */
  ajustar?: boolean;
  /** Si el dato ocupa varias líneas, baja lo que se imprime debajo (solo en el PDF) */
  crece?: boolean;
  grosor?: number;
  punteada?: boolean;
  /** false = guía (texto que ya trae el papel): se ve en el editor, no se imprime */
  imprimir: boolean;
}

export interface CampoCertificado {
  clave: string;
  etiqueta: string;
  ejemplo: string;
}

export interface PlantillaCertificado {
  id: string;
  nombre: string;
  descripcion?: string | null;
  tipo_sacramento: TipoPlantilla;
  es_base: boolean;
  elementos: ElementoPlantilla[];
  presbitero_suscrito?: string | null;
  estado: 'ACTIVA' | 'INACTIVA';
  /** Capillas que la usan (en la base: las que no tienen una propia) */
  capillas: { id: string; nombre: string }[];
}

export interface ImpresionCertificado {
  id: string;
  partida: string;
  numero_papel: string;
  numero_recibo?: string;
  /** Precio cobrado en Bs */
  monto?: string;
  plantilla_nombre?: string | null;
  usuario_username?: string;
  created_at: string;
}

/** Precio del certificado de un sacramento en una capilla (su ingreso va a la cuenta indicada). */
export interface PrecioCertificado {
  id: string;
  capilla: string;
  capilla_nombre?: string;
  tipo_sacramento: TipoPlantilla;
  precio: string;
  cuenta_contable: string | null;
  cuenta_codigo?: string | null;
  cuenta_nombre?: string | null;
  estado: 'ACTIVO' | 'INACTIVO';
}

export interface PrecioCertificadoVigente {
  configurado: boolean;
  precio: string | null;
  capilla_nombre: string;
  tipo_sacramento: TipoPlantilla;
}

export interface Parroquia {
  id: string;
  nombre: string;
  diocesis?: string;
  telefono?: string;
  direccion?: string;
  estado: string;
  /** El usuario trabaja en alguna de sus capillas (o es administración) */
  en_jurisdiccion?: boolean;
}

/** PROPIO: sacerdote de la parroquia. INVITADO: de otra; celebra, pero no certifica ni autoriza notas. */
export type VinculoSacerdote = 'PROPIO' | 'INVITADO';

/** Solo el ACTIVO recibe eventos; los demás siguen disponibles en los registros sacramentales. */
export type EstadoSacerdote = 'ACTIVO' | 'INACTIVO' | 'FALLECIDO';

export interface SacerdoteParroquia {
  id: string;
  persona: string;
  nombre_completo: string;
  parroquia: string;
  vinculo: VinculoSacerdote;
  estado: EstadoSacerdote;
  parroquia_origen: string | null;
  /** Partidas que celebró y la fecha de la más reciente */
  registros: number;
  ultimo_registro: string | null;
}

export interface OpcionSacerdote {
  id: string;
  nombre_completo: string;
  vinculo: VinculoSacerdote;
  estado: EstadoSacerdote;
}

export interface LibroSacramental {
  id: string;
  capilla: string;
  capilla_nombre?: string;
  tipo_sacramento: 'BAUTISMO' | 'COMUNION' | 'CONFIRMACION' | 'MATRIMONIO';
  numero_libro: string;
  fecha_apertura: string;
  fecha_cierre?: string;
  estado: 'ABIERTO' | 'CERRADO' | 'ARCHIVADO';
  /** Capacidad del libro físico: páginas y partidas que entran en cada una. */
  paginas: number;
  partidas_por_pagina: number;
  total_partidas?: number;
  /** Lugares sin partida; null si no se pidió la ocupación. */
  lugares_vacios?: number | null;
}

/** Capacidad que parece tener un libro según sus registros. */
export type SugerenciaCapacidad = Pick<LibroSacramental, 'id' | 'paginas' | 'partidas_por_pagina'>;

export interface PaginasDeLibro {
  libro: LibroSacramental;
  /** Solo las páginas con registros. */
  registros: { pagina: number; partidas: { folio: string; partida: string }[] }[];
  /** Folios que no son ninguna página del libro. */
  fuera: { folio: string; partida: string }[];
}

export interface PartidaBase {
  id: string;
  libro: string;
  capilla?: string;
  libro_numero?: string;
  capilla_nombre?: string;
  numero_folio: string;
  numero_partida: string;
  fecha_sacramento: string;
  sacerdote_celebrante?: string;
  sacerdote_nombre?: string;
  sacerdote_certificador?: string | null;
  sacerdote_certificador_nombre?: string | null;
  observaciones?: string;
  nota_interna?: string | null;
  imagen_escaneada_url?: string;
  estado_partida: 'ACTIVA' | 'RECTIFICADA' | 'ANULADA';
  registrado_por?: string;
  modificado_por?: string;
  created_at?: string;
}

export interface PartidaBautismo {
  partida: string;
  partida_detalle?: PartidaBase;
  bautizado: string;
  bautizado_detalle?: Persona;
  padre?: string;
  madre?: string;
  padrino?: string;
  madrina?: string;
  padre_detalle?: PersonaNombre | null;
  madre_detalle?: PersonaNombre | null;
  padrino_detalle?: PersonaNombre | null;
  madrina_detalle?: PersonaNombre | null;
  padre_nombre?: string | null;
  madre_nombre?: string | null;
  padrino_nombre?: string | null;
  madrina_nombre?: string | null;
  hijo_legitimo: boolean;
}

/** Padres y padrinos: solo nombre (datos incompletos permitidos). */
export interface PersonaNombre {
  nombres: string;
  apellido_paterno?: string;
  apellido_materno?: string;
}

/** El bautizado exige CI y sexo. */
export interface BautizadoDatos extends PersonaNombre {
  apellido_paterno: string;
  ci: string;
  sexo: 'M' | 'F' | '';
  fecha_nacimiento?: string | null;
  lugar_nacimiento?: string;
  reg_civil_oficialia?: string;
  reg_civil_libro?: string;
  reg_civil_partida?: string;
}

/** Sacerdote existente (id) o nuevo explícito, para no duplicarlo en cada partida. */
export type SacerdoteRef = { id: string };

export interface BautismoPayload {
  libro: string;
  numero_folio: string;
  numero_partida: string;
  fecha_sacramento: string;
  sacerdote_celebrante?: SacerdoteRef | null;
  sacerdote_certificador?: SacerdoteRef | null;
  observaciones?: string;
  nota_interna?: string;
  hijo_legitimo: boolean;
  bautizado: BautizadoDatos;
  padre?: PersonaNombre | null;
  madre?: PersonaNombre | null;
  padrino?: PersonaNombre | null;
  madrina?: PersonaNombre | null;
  motivo_edicion?: MotivoEdicion | null;
}

export interface PartidaMatrimonio {
  partida: string;
  partida_detalle?: PartidaBase;
  novio: string;
  novio_detalle?: Persona;
  novia: string;
  novia_detalle?: Persona;
  testigo_1?: string;
  testigo_2?: string;
  padrino?: string;
  madrina?: string;
  padrino_detalle?: PersonaNombre | null;
  madrina_detalle?: PersonaNombre | null;
  testigo_1_detalle?: PersonaNombre | null;
  testigo_2_detalle?: PersonaNombre | null;
  reg_civil_oficialia?: string;
  reg_civil_libro?: string;
  reg_civil_partida?: string;
  reg_civil_fecha?: string;
  reg_civil_lugar?: string | null;
  padre_novio_detalle?: PersonaNombre | null;
  madre_novio_detalle?: PersonaNombre | null;
  padre_novia_detalle?: PersonaNombre | null;
  madre_novia_detalle?: PersonaNombre | null;
  capilla_bautismo_novio?: string | null;
  capilla_bautismo_novia?: string | null;
  capilla_bautismo_novio_nombre?: string | null;
  capilla_bautismo_novia_nombre?: string | null;
}

/** Novio y novia: CI y fecha de nacimiento obligatorios (el sexo lo pone el backend). */
export interface ContrayenteDatos extends PersonaNombre {
  apellido_paterno: string;
  ci: string;
  fecha_nacimiento: string;
  lugar_nacimiento?: string;
}

export interface MatrimonioPayload {
  libro: string;
  numero_folio: string;
  numero_partida: string;
  fecha_sacramento: string;
  sacerdote_celebrante?: SacerdoteRef | null;
  sacerdote_certificador?: SacerdoteRef | null;
  observaciones?: string;
  nota_interna?: string;
  novio: ContrayenteDatos;
  novia: ContrayenteDatos;
  padrino?: PersonaNombre | null;
  madrina?: PersonaNombre | null;
  testigo_1?: PersonaNombre | null;
  testigo_2?: PersonaNombre | null;
  reg_civil_oficialia?: string;
  reg_civil_libro?: string;
  reg_civil_partida?: string;
  reg_civil_fecha?: string | null;
  reg_civil_lugar?: string;
  padre_novio?: PersonaNombre | null;
  madre_novio?: PersonaNombre | null;
  padre_novia?: PersonaNombre | null;
  madre_novia?: PersonaNombre | null;
  capilla_bautismo_novio?: string | null;
  capilla_bautismo_novia?: string | null;
  bautismo_novio?: string | null;
  bautismo_novia?: string | null;
  motivo_edicion?: MotivoEdicion | null;
}

/** Primera comunión y confirmación: misma estructura, cambia el nombre del titular. */
export type TipoSacramentoSimple = 'COMUNION' | 'CONFIRMACION';
export type TitularSimple = 'comulgante' | 'confirmado';

export interface TitularSimpleDatos extends PersonaNombre {
  apellido_paterno: string;
  ci: string;
  sexo: 'M' | 'F' | '';
  fecha_nacimiento?: string | null;
  lugar_nacimiento?: string;
}

export interface PartidaSimple {
  partida: string;
  partida_detalle?: PartidaBase;
  comulgante_detalle?: Persona;
  confirmado_detalle?: Persona;
  padre_detalle?: PersonaNombre | null;
  madre_detalle?: PersonaNombre | null;
  padrino_detalle?: PersonaNombre | null;
  madrina_detalle?: PersonaNombre | null;
  capilla_bautismo?: string | null;
  capilla_bautismo_nombre?: string | null;
}

export interface PartidaSimplePayload {
  libro: string;
  numero_folio: string;
  numero_partida: string;
  fecha_sacramento: string;
  sacerdote_celebrante?: SacerdoteRef | null;
  sacerdote_certificador?: SacerdoteRef | null;
  observaciones?: string;
  nota_interna?: string;
  titular: TitularSimpleDatos;
  padre?: PersonaNombre | null;
  madre?: PersonaNombre | null;
  padrino?: PersonaNombre | null;
  madrina?: PersonaNombre | null;
  capilla_bautismo?: string | null;
  motivo_edicion?: MotivoEdicion | null;
}

export interface NotaMarginal {
  id?: string;
  partida_bautismo?: string;
  tipo_anotacion: 'MATRIMONIO' | 'CONFIRMACION' | 'ORDEN_SACERDOTAL' | 'RECTIFICACION' | 'NULIDAD';
  partida_origen?: string;
  descripcion: string;
  fecha_decreto: string;
  autorizado_por: string;
  autorizado_por_nombre?: string;
  bautizado_nombre?: string | null;
  ubicacion?: string | null;
  created_at?: string;
}

export type TipoAnotacion = NotaMarginal['tipo_anotacion'];

export interface NotaMarginalPayload {
  partida_bautismo: string;
  tipo_anotacion: TipoAnotacion;
  descripcion: string;
  fecha_decreto: string;
  autorizado_por: SacerdoteRef | null;
}

export interface AuthUser {
  id?: string;
  username: string;
  email: string;
  is_staff?: boolean;
  is_superuser?: boolean;
  capillas?: { id: string; nombre: string }[];
  /** Solo SACERDOTE: pertenece a la parroquia, sin capillas asignadas */
  parroquia?: { id: string; nombre: string } | null;
  capilla_asignada?: string;
  capilla_nombre?: string;
  role?: string;
  foto_url?: string;
  persona?: {
    id: string;
    nombres: string;
    apellido_paterno: string;
    apellido_materno?: string;
    ci?: string;
    sexo?: string;
    telefono?: string;
    nombre_completo?: string;
  };
}

export interface UserAccount {
  id: string;
  username: string;
  email: string;
  role: string;
  capillas?: { id: string; nombre: string }[];
  /** Solo SACERDOTE: pertenece a la parroquia, sin capillas asignadas */
  parroquia?: { id: string; nombre: string } | null;
  capilla_asignada?: string;
  capilla_nombre?: string;
  foto_url?: string;
  is_active: boolean;
  is_staff?: boolean;
  is_superuser?: boolean;
  date_joined?: string;
  persona?: {
    id: string;
    nombres: string;
    apellido_paterno: string;
    apellido_materno?: string;
    ci?: string;
    sexo?: string;
    telefono?: string;
    nombre_completo?: string;
    tipo_persona?: string;
  };
}

export interface Permiso {
  id: number;
  name: string;
  codename: string;
}

export interface Rol {
  id: number;
  codigo: string;
  nombre: string;
  descripcion: string;
  permiso_ids?: number[];
}

export type CategoriaTipoEvento = 'MISA' | 'SACRAMENTO' | 'BENDICION' | 'OTRO';
export type EstadoTipoEvento = 'ACTIVO' | 'INACTIVO';

/** Catálogo general de tipos de evento (solo SUPERADMIN/ADMINISTRADOR lo editan) */
export interface TipoEvento {
  id: string;
  codigo: string;
  nombre: string;
  categoria: CategoriaTipoEvento;
  es_comun: boolean;
  duracion_minutos: number;
  admite_varias_intenciones: boolean;
  precio_base: string; // decimal en Bs
  cuenta_contable: string | null; // cuenta de ingreso; vacía = 1.1.14 Donación
  cuenta_contable_codigo?: string | null;
  cuenta_contable_nombre?: string | null;
  estado: EstadoTipoEvento;
}

/** Tipo de evento ofrecido por una capilla, con su precio */
export interface TipoEventoCapilla {
  id: string;
  capilla: string;
  capilla_nombre: string;
  tipo_evento: string;
  tipo_codigo: string;
  tipo_nombre: string;
  categoria: CategoriaTipoEvento;
  es_comun: boolean;
  admite_varias_intenciones: boolean;
  tipo_estado: EstadoTipoEvento;
  precio: string; // decimal en Bs
  duracion_minutos: number | null;
  duracion_efectiva: number;
  estado: EstadoTipoEvento;
  cuenta_contable: string | null;
  /** Solo lo ofrece esta capilla: se puede cambiar su nombre y categoría sin afectar a otras */
  tipo_propio: boolean;
}
export type EstadoEvento = 'PROGRAMADO' | 'CELEBRADO' | 'CANCELADO';

/** OCASIONAL: solo el personal puede registrar eventos en esa franja; no se ofrece a los feligreses */
export type ClaseHorario = 'ATENCION' | 'DESCANSO' | 'OCASIONAL';
export type MotivoBloqueo = 'CANCELACION' | 'FERIADO' | 'RETIRO' | 'MANTENIMIENTO' | 'OTRO';

/** Franja semanal de atención o descanso (dia_semana 0 = lunes) */
export interface HorarioAtencion {
  id: string;
  capilla: string;
  capilla_nombre: string;
  dia_semana: number;
  hora_inicio: string; // HH:MM:SS
  hora_fin: string;
  clase: ClaseHorario;
  estado: EstadoTipoEvento;
}

/** Misa fija de la grilla semanal */
export interface HorarioMisa {
  id: string;
  capilla: string;
  capilla_nombre: string;
  dia_semana: number;
  hora: string;
  tipo_evento_capilla: string;
  tipo_codigo: string;
  tipo_nombre: string;
  precio_tipo: string;
  precio_intencion: string | null;
  admite_varias_intenciones: boolean;
  vigente_desde: string;
  vigente_hasta: string | null;
  estado: EstadoTipoEvento;
}

/** Feriado, retiro o indisponibilidad (capilla null = toda la parroquia) */
export interface BloqueoCalendario {
  id: string;
  capilla: string | null;
  capilla_nombre: string | null;
  inicio: string;
  fin: string;
  motivo: MotivoBloqueo;
  descripcion: string;
  registrado_por_username: string | null;
  estado: 'ACTIVO' | 'ANULADO';
}

/** Respuesta de /liturgia/disponibilidad/ (fechas ISO con zona) */
export interface Disponibilidad {
  capilla: string;
  capilla_nombre: string;
  desde: string;
  hasta: string;
  configurado: boolean;
  libres: { inicio: string; fin: string }[];
  descansos: { inicio: string; fin: string }[];
  misas: {
    horario_misa: string;
    inicio: string;
    fin: string;
    tipo_evento_capilla: string;
    tipo_codigo: string;
    tipo_nombre: string;
    precio: string;
    admite_varias_intenciones: boolean;
  }[];
  bloqueos: { id: string; inicio: string; fin: string; motivo: MotivoBloqueo; descripcion: string; toda_la_parroquia: boolean }[];
}

/** Evento que impide crear un bloqueo (respuesta 400 del backend) */
export interface EventoQueImpide {
  id: string;
  titulo: string;
  tipo: string;
  capilla: string;
  fecha: string;
  hora: string;
}

export interface EventoLiturgico {
  id: string;
  capilla: string;
  capilla_nombre: string;
  tipo_evento_capilla: string;
  tipo_codigo: string;
  tipo_nombre: string;
  precio: string;
  titulo: string;
  fecha_hora_inicio: string;
  fecha_hora_fin: string;
  duracion_minutos: number;
  sacerdote?: string | null;
  sacerdote_nombre?: string | null;
  estado: EstadoEvento;
  observaciones?: string;
  registrado_por_username?: string;
  /** null = celebración sin reservas; las solicitudes sin pago no llegan al calendario */
  estado_pago: EstadoReserva | null;
  intenciones?: number; // solo personal
  saldo?: string; // solo personal
}

/** Evento que celebra el sacerdote de la cuenta; sin solicitantes ni montos */
export interface EventoAsignado {
  id: string;
  capilla_nombre: string;
  capilla_direccion: string | null;
  capilla_coordenadas: string | null;
  tipo_codigo: string;
  tipo_nombre: string;
  duracion_minutos: number;
  titulo: string;
  fecha_hora_inicio: string;
  fecha_hora_fin: string;
  estado: EstadoEvento;
  intenciones: { intencion: string; cantidad: number; confirmada: boolean }[];
  /** Solicitud sin pago: todavía no aparta el horario */
  por_confirmar: boolean;
  /** Se lo pidió a otro sacerdote, que aún no responde */
  intercambio: { id: string; sacerdote: string; mensaje: string } | null;
  /** Sacerdote que se lo pasó por un intercambio */
  recibido_de: string | null;
}

export interface AvisosSacerdote {
  /** Le piden celebrar */
  recibidos: Intercambio[];
  /** Respuestas a sus pedidos que aún no vio */
  respuestas: Intercambio[];
  /** Eventos que le asignaron y aún no vio */
  nuevos: EventoAsignado[];
}

export interface DestinoIntercambio {
  id: string;
  nombre: string;
  /** Ya celebra otro evento a esa hora */
  ocupado: boolean;
}

export interface Intercambio {
  id: string;
  solicitante_nombre: string;
  destino_nombre: string;
  mensaje: string;
  estado: 'PENDIENTE' | 'ACEPTADO' | 'RECHAZADO' | 'RETIRADO';
  evento: EventoAsignado;
}

export type EstadoReserva = 'SOLICITADA' | 'PAGO_PARCIAL' | 'PAGADA' | 'CANCELADA';
export type MetodoPago = 'QR' | 'EFECTIVO';

/** Intención o solicitud sobre un evento; el monto se congela al crearla */
export interface Reserva {
  id: string;
  evento: string;
  evento_titulo: string;
  evento_inicio: string;
  evento_estado: EstadoEvento;
  capilla: string;
  capilla_nombre: string;
  tipo_evento_capilla: string;
  tipo_codigo: string;
  tipo_nombre: string;
  solicitante_nombre: string;
  solicitante_telefono: string;
  usuario: number | null;
  persona: string | null;
  intencion: string;
  cantidad: number;
  monto_total: string;
  pagado: string;
  saldo: string;
  estado: EstadoReserva;
  origen: 'PRESENCIAL' | 'WEB' | 'WHATSAPP';
  observaciones: string;
  registrado_por_username: string | null;
  created_at: string;
}

export interface PagoReserva {
  id: string;
  reserva: string;
  monto: string;
  fecha: string;
  metodo: MetodoPago;
  nro_recibo: string;
  registrado_por_username: string | null;
  estado: 'VALIDO' | 'ANULADO';
  motivo_anulacion: string;
  anulado_por_username: string | null;
  created_at: string;
}

export interface ReservaPayload {
  evento: string;
  solicitante_nombre: string;
  solicitante_telefono: string;
  intencion: string;
  cantidad: number;
  origen: 'PRESENCIAL' | 'WHATSAPP';
}

export interface PagoPayload {
  monto: string;
  metodo: MetodoPago;
  nro_recibo: string;
}

export interface EventoPayload {
  capilla: string;
  tipo_evento_capilla: string;
  titulo: string;
  fecha_hora_inicio: string;
  duracion_minutos: number;
  sacerdote: string | null;
  estado?: 'PROGRAMADO' | 'CELEBRADO';
  observaciones: string;
}

export interface AuditLog {
  id: string;
  usuario_username: string;
  accion: 'CREACION' | 'MODIFICACION' | 'ACTIVACION' | 'DESACTIVACION' | 'RECTIFICACION' | 'ANULACION' | 'ELIMINACION' | 'IMPRESION';
  modulo: string;
  /** Qué se cambió: «PARTIDA DE BAUTISMO», «CAPILLA», «USUARIO»... */
  elemento: string;
  /** Solo en las partidas */
  tipo_sacramento: string | null;
  ubicacion: string;
  motivo_justificacion?: string | null;
  datos_anteriores?: Record<string, unknown> | null;
  datos_nuevos?: Record<string, unknown> | null;
  ip_origen?: string | null;
  created_at: string;
}

export interface OCRScanResult {
  imagen_url: string;
  confianza: number;
  nombres_detectados: string;
  apellido_paterno_detectado: string;
  apellido_materno_detectado: string;
  fecha_detectada: string;
  numero_libro_detectado: number;
  numero_folio_detectado: number;
  numero_partida_detectado: number;
}


export interface SacramentoSearchResult {
  id: string;
  partida_id: string;
  tipo_sacramento: 'BAUTISMO' | 'COMUNION' | 'CONFIRMACION' | 'MATRIMONIO' | string;
  numero_libro: string;
  numero_folio: string;
  numero_partida: string;
  fecha_sacramento: string;
  capilla_nombre: string;
  capilla_id?: string;
  sacerdote_nombre?: string;
  /** true: partida de otra iglesia; el backend solo envía nombres, libro, folio, partida, fechas e iglesia. */
  acceso_restringido?: boolean;
  titular_principal: string;
  titular_ci?: string;
  titular_secundario?: string;
  titular_fecha_nacimiento?: string | null;
  titular_secundario_fecha_nacimiento?: string | null;
  detalles_adicionales?: {
    padre?: string;
    madre?: string;
    padrino?: string;
    madrina?: string;
    hijo_legitimo?: boolean;
    novia_ci?: string;
    testigo_1?: string;
    testigo_2?: string;
    reg_civil_oficialia?: string;
    reg_civil_libro?: string;
    reg_civil_partida?: string;
    reg_civil_fecha?: string;
  };
  estado_partida?: 'ACTIVA' | 'RECTIFICADA' | 'ANULADA' | string;
  observaciones?: string;
}


export interface PaginatedResponse<T> {
  count: number;
  total_pages: number;
  current_page: number;
  page_size: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// ── Contabilidad ──
export type TipoCuenta = 'INGRESO' | 'EGRESO';
export type GrupoCuenta = 'INGRESOS_GENERALES' | 'EGRESOS_ADMINISTRATIVOS' | 'EGRESOS_OPERATIVOS';

export interface CuentaContable {
  id: string;
  codigo: string;
  nombre: string;
  tipo: TipoCuenta;
  grupo: GrupoCuenta;
  estado: 'ACTIVA' | 'INACTIVA';
}

export interface MovimientoContable {
  id: string;
  capilla: string;
  capilla_nombre: string;
  cuenta: string;
  cuenta_codigo: string;
  cuenta_nombre: string;
  tipo: TipoCuenta;
  fecha: string;
  monto: string;
  detalle: string;
  glosa: string;
  nro_comprobante: string;
  origen: 'RESERVA' | 'MANUAL' | 'IMPORTACION' | 'CERTIFICADO';
  reserva: string | null;
  registrado_por_username: string | null;
  estado: 'VALIDO' | 'ANULADO';
  motivo_anulacion: string;
  anulado_por_username: string | null;
  created_at: string;
}

export interface MovimientoPayload {
  capilla: string;
  cuenta: string;
  fecha: string;
  monto: string;
  detalle: string;
  glosa: string;
  nro_comprobante: string;
}

export interface CierreMensual {
  id: string;
  capilla: string;
  capilla_nombre: string;
  anio: number;
  mes: number;
  total_ingresos: string;
  total_egresos: string;
  saldo_anterior: string;
  saldo_final: string;
  estado: 'CERRADO' | 'REABIERTO';
  cerrado_por_username: string | null;
  fecha: string;
}

export interface InformeMensual {
  anio: number;
  mes: number;
  capilla: string | null;
  saldo_anterior: string;
  grupos: { grupo: GrupoCuenta; tipo: TipoCuenta; total: string; cuentas: { codigo: string; nombre: string; total: string }[] }[];
  total_ingresos: string;
  total_egresos: string;
  saldo: string;
  cierre: CierreMensual | null;
}

export interface InformeAnual {
  anio: number;
  meses: { mes: number; ingresos: string; egresos: string; saldo: string }[];
}

export interface InformePorTipo {
  desde: string;
  hasta: string;
  tipos: { tipo: string; cantidad: number; total: string }[];
}

/** Calendario público (sin sesión): capilla completa con sus tipos de evento y precios */
export interface OfertaPublica {
  id: string;
  tipo_codigo: string;
  tipo_nombre: string;
  precio: string;
  admite_varias_intenciones: boolean;
  duracion_minutos: number;
}

export interface CapillaPublica {
  id: string;
  nombre: string;
  direccion: string;
  coordenadas_gps: string;
  telefono: string;
  whatsapp: string;
  parroquia_nombre: string;
  /** Ids de sus fotos (ver `urlFoto`) */
  fotos: string[];
  /** Horas de inicio de misa por día, de lunes a domingo */
  horas_misa: string[][];
  ofertas: OfertaPublica[];
}

/** Semana pública: sin intenciones, solicitantes ni montos de terceros */
export interface SemanaPublica {
  capilla: string;
  capilla_nombre: string;
  desde: string;
  hasta: string;
  configurado: boolean;
  libres: { inicio: string; fin: string }[];
  descansos: { inicio: string; fin: string }[];
  misas: { inicio: string; fin: string; tipo_evento_capilla: string; tipo_codigo: string; tipo_nombre: string; precio: string; admite_varias_intenciones: boolean }[];
  bloqueos: { inicio: string; fin: string; motivo: MotivoBloqueo }[];
  eventos: {
    id: string; inicio: string; fin: string; estado: EstadoEvento; tipo_evento_capilla: string; tipo_codigo: string; tipo_nombre: string;
    admite_varias_intenciones: boolean; estado_pago: 'PAGO_PARCIAL' | 'PAGADA' | 'SOLICITADA' | null;
  }[];
}

export interface RegistroFeligresPayload {
  username: string;
  password: string;
  email: string;
  nombres: string;
  apellido_paterno: string;
  apellido_materno: string;
  telefono: string;
}

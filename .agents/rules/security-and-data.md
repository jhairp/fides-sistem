---
name: Security and Personal Data Protection
description: Reglas permanentes de seguridad, privacidad de datos sacramentales, protección del secreto canónico, manejo de secretos y autenticación estricta en FidesSystem.
trigger: always_on
---

# Seguridad y Protección de Datos Personales (FidesSystem)

Aplica a cualquier operación que involucre credenciales, variables de entorno, autenticación, datos sacramentales y archivos legados. Cubre secreto canónico, protección de datos personales, endpoints protegidos y auditoría.

---

## 1. Protección de Datos Sacramentales y Secreto Canónico

Los registros eclesiásticos de bautismos, matrimonios, filiación y notas marginales contienen datos sensibles protegidos por el secreto canónico y normativas de protección de datos:

- **Prohibición de Exposición:** Está terminantemente prohibido imprimir, registrar en logs de aplicación, volcar en la consola o commitear datos personales reales de feligreses (nombres de bautizados, padres, padrinos, cédulas de identidad, fechas de nacimiento o notas de legitimación).
- **Prohibición de Acceso a Archivos Legados:**
  - **PROHIBIDO** leer, abrir, procesar, mostrar o versionar archivos dentro de `backend/legacy_exports/` (archivos `.csv` con exportaciones reales) o la base de datos `backend/access_legacy_workcopy.mdb` sin la autorización explícita previa del desarrollador.
  - Dichos archivos deben mantenerse permanentemente fuera del índice de Git mediante `.gitignore`.

---

## 2. Gestión Estricta de Secretos y Configuración

- **Cero Secretos en el Repositorio:** Prohibido escribir contraseñas, claves privadas, tokens JWT o credenciales de base de datos en código fuente, scripts de semillas, pruebas o archivos de documentación (README, Markdown).
- **Variables de Entorno Obligatorias:**
  - `SECRET_KEY`: Obligatoria en producción (`DEBUG=False`). El servidor debe fallar inmediatamente (`ImproperlyConfigured`) si no se define. Se permite un valor cómodo predeterminado **únicamente** para desarrollo local (`DEBUG=True`).
  - `ALLOWED_HOSTS`: Debe leerse de variables de entorno, sin comodines abiertos (`'*'`) en producción.
  - `CORS_ALLOWED_ORIGINS`: Debe restringir los orígenes permitidos explícitamente en producción (`CORS_ALLOW_ALL_ORIGINS = False`).
- **Semillas de Datos:** Todo script de poblamiento (`seed_data.py`) debe leer las contraseñas de cuentas de prueba desde la variable de entorno `SEED_DEFAULT_PASSWORD`. En los formularios del frontend, el campo de contraseña debe iniciar siempre vacío.

---

## 3. Autenticación y Autorización en Endpoints DRF

- **Base del Proyecto:** `REST_FRAMEWORK['DEFAULT_PERMISSION_CLASSES']` está configurado obligatoriamente como `IsAuthenticated`.
- **Protección de ViewSets:**
  - Todo ViewSet sacramental, de personas, capillas y roles debe exigir explícitamente `permission_classes = [IsAuthenticated]`.
  - **PROHIBIDO** el uso de `IsAuthenticatedOrReadOnly` en datos de negocio (evita la exposición pública no autenticada de actas de la Iglesia).
  - **PROHIBIDO** el uso de `AllowAny`, con la **única excepción** de los endpoints de autenticación JWT (`/api/auth/token/` y `/api/auth/token/refresh/`), y las tres excepciones públicas de la vista del feligrés (decisiones 2026-12-18 y 2026-12-25):
    - `/api/liturgia/publico/capillas/` y `/api/liturgia/publico/capillas/{id}/semana/`: **solo lectura** (`GET`), limitados por throttle, únicamente capillas completas. La lista trae contacto, parroquia, fotos, horas de misa por día y precios; la semana, misas fijas, bloqueos (inicio, fin, motivo), espacios libres y eventos (hora, tipo, estado de pago), **nunca** intenciones, solicitantes, teléfonos ni montos.
    - `/api/sacramentos/fotos-capilla/{id}/`: **solo lectura** (`GET`), la imagen de una foto activa de capilla. Al subirla se vuelve a codificar en JPEG, sin metadatos (ubicación GPS del celular). No subir fotos de personas identificables sin su permiso.
    - `/api/auth/registro/`: alta de cuentas `FELIGRES` (sin capilla), con throttle de 10 por hora y validación de contraseña de Django.
- **Autorización por Rol:** Las acciones de mutación (crear, editar, baja lógica) deben estar custodiadas por clases de permiso que verifiquen el rol del usuario solicitante (`request.user`).

---

## 4. Trazabilidad y Pista de Auditoría (`auditoria_partidas`)

- Toda acción que altere los libros sacramentales (creación, modificación, rectificación o anulación de partidas) debe registrarse obligatoriamente en la tabla `auditoria_partidas` (`AuditoriaPartidaModel`), capturando:
  - Usuario que ejecuta la acción.
  - Partida afectada.
  - Tipo de acción (`CREACION`, `MODIFICACION`, `RECTIFICACION`, `ANULACION`).
  - `datos_anteriores` y `datos_nuevos` en formato JSON.
  - IP de origen y justificación canónica.

### Resto del sistema (`auditoria_cambios`, decisión 2026-12-26)

- Todo lo que se crea, edita, da de baja o borra en una petición queda en `auditoria_cambios` (`AuditoriaCambioModel`) con usuario, IP y valores de antes y después. Lo hace `backend/apps/common/auditoria.py` sin que cada vista lo pida; los comandos, migraciones e importaciones no se registran.
- **Modelo nuevo:** debe tener `AuditoriaManager` (lo hereda de `BaseModel`), un `__str__` legible y su tabla en `MODULO_DE_TABLA` (o en `SIN_AUDITAR`, con motivo); si no, falla `test_auditoria_sistema`. Prohibido escribir con SQL directo: no se auditaría.
- Las contraseñas nunca se guardan: solo consta que cambiaron. Tampoco el contenido de las fotos.
- `/api/sacramentos/auditorias/` une las dos tablas (solo lectura, `SUPERADMIN` a `RECTOR`). Lo que no pertenece a una capilla (personas, cuentas, roles) lo ven la administración, quien lo hizo y el `PARROCO` o `RECTOR` que tiene todas las capillas del autor.
- Queda prohibido eliminar o truncar ambas tablas.

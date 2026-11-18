---
name: API Contracts and Automated Testing Standards
description: Contratos de comunicación API REST entre Django y React, estándares de serialización, suite de pruebas automatizadas e independencia del entorno local.
trigger: always_on
---

# Contratos de API y Pruebas Automatizadas (FidesSystem)

Aplica al diseñar endpoints, serializadores, contratos de comunicación backend-frontend y escribir pruebas automatizadas. Cubre nombres snake_case, formato de respuestas, aislamiento de tests y suite mínima.

---

## 1. Contratos de Comunicación API REST

Para garantizar la interoperabilidad fluida entre Django REST Framework y la aplicación React con TypeScript:

### 1. Convención de Claves (Strict `snake_case`)
- Todos los campos de entrada y salida JSON en la API deben estar en `snake_case` (ej. `fecha_sacramento`, `numero_folio`, `apellido_paterno`).
- Está prohibido mezclar camelCase en los payloads del backend.

### 2. Correspondencia Estricta de Tipos con `domain/types.ts`
Los tipos devueltos por los serializadores de DRF deben coincidir con la definición de TypeScript:
- **Identificadores de Libros y Actas:** Los campos `numero_libro`, `numero_folio` y `numero_partida` son de tipo **`string`** (para dar soporte a folios históricos alfanuméricos como "1-A", "10-Bis", etc.). En TypeScript deben ser `string`, **nunca `number`**.
- **Fechas:** Siempre en formato ISO 8601 (`YYYY-MM-DD`).
- **Nulos vs Indefinidos:** Campos opcionales sin valor deben retornarse como `null`, no omitirse.

### 3. Paginación Estandarizada (`SacramentoPagination`)
Todo listado paginado devuelve la siguiente estructura JSON uniforme:
```json
{
  "count": 120,
  "total_pages": 3,
  "current_page": 1,
  "page_size": 50,
  "next": "http://api/endpoint/?page=2",
  "previous": null,
  "results": [ ... ]
}
```

### 4. Formato Uniforme de Respuestas de Error
- **Error de Validación de Formulario (HTTP 400):** Diccionario mapeando el campo al arreglo de mensajes:
  `{ "username": ["Este nombre de usuario ya está registrado."] }`
- **Error de Operación o Regla de Negocio (HTTP 400 / 404 / 405):** Objeto con clave `detail`:
  `{ "detail": "El borrado físico no está permitido." }`

---

## 2. Estándares de Pruebas en el Backend

### 1. Estructura de Pruebas por Aplicación
Cada aplicación de Django debe alojar sus pruebas dentro de una subcarpeta `tests/` con su respectivo `__init__.py`:

```
backend/apps/<app>/
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_views.py
    └── test_permissions.py
```

### 2. Ejecución Estándar
Las pruebas deben ejecutarse utilizando el runner nativo de Django mediante el comando:
```bash
python backend/manage.py test apps.<app>
```

### 3. Independencia Absoluta del Archivo `.env` Local
- Las pruebas automatizadas **deben ser completamente independientes del contenido del archivo `.env` local**.
- La suite nunca debe fallar por variables locales existentes ni asumir credenciales de desarrollo. Cualquier configuración de prueba debe aislarse en el entorno del test runner.

---

## 3. Pruebas Mínimas Obligatorias por Módulo Nuevo

Todo nuevo módulo o endpoint creado en el backend debe incluir obligatoriamente al menos las siguientes **4 pruebas unitarias/integración**:

1. **Rechazo a Petición Anónima (HTTP 401):**
   Una solicitud sin cabecera `Authorization: Bearer <token>` a cualquier endpoint protegido debe recibir `HTTP 401 Unauthorized`.
2. **Rechazo a Rol No Autorizado (HTTP 403):**
   Un usuario con rol no autorizado (ej. `FELIGRES` intentando crear una partida o `SECRETARIO` intentando gestionar usuarios) debe recibir `HTTP 403 Forbidden`.
3. **Bloqueo de Borrado Físico:**
   Una petición HTTP `DELETE` debe ejecutar la baja lógica del registro (cambiando su estado) o retornar `HTTP 405 Method Not Allowed`. La base de datos nunca debe ejecutar un `DELETE` físico.
4. **Validación de Campos Únicos y Obligatorios (HTTP 400):**
   El envío de datos incompletos o que violen restricciones de unicidad (ej. duplicidad de libro/folio/partida) debe ser rechazado con `HTTP 400 Bad Request`.

---

## 4. Propuesta de Reorganización de Tests Existentes

Actualmente existen varios archivos de prueba sueltos en las raíces de las apps (`apps/authentication/tests.py`, `apps/authentication/tests_sec06_sec07.py`, `apps/sacramentos/tests_sec03_sec04.py`, `apps/sacramentos/tests_sec05.py`).

**Propuesta planificada para una tarea posterior dedicada:**
- Mover los tests de autenticación a `apps/authentication/tests/`:
  - `test_user_roles.py` (antiguo tests.py)
  - `test_env_security.py` (antiguo tests_sec06_sec07.py)
- Mover los tests sacramentales a `apps/sacramentos/tests/`:
  - `test_permissions.py` (antiguo tests_sec03_sec04.py)
  - `test_soft_delete.py` (antiguo tests_sec05.py)
- Añadir `__init__.py` en cada carpeta `tests/`.
*(Nota: este movimiento se ejecutará de forma aislada en la fase de pruebas, sin alterar el código hoy).*

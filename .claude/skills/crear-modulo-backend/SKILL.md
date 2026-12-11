---
name: crear-modulo-backend
description: Scaffolding guiado para crear un nuevo módulo en el backend de FidesSystem, evaluando previamente si requiere Arquitectura Hexagonal o DRF Clásico e incorporando suite de pruebas.
---

# Procedimiento: Crear Nuevo Módulo Backend (FidesSystem)

Aplica cuando el desarrollador solicite crear una nueva funcionalidad o módulo en el backend de Django (ej. "Crea el backend para Misas e Intenciones" o "Crea el módulo para Catálogo de Parroquias").

Sigue estrictamente estos pasos:

---

## Paso 0: Clasificación Arquitectónica (Preguntar al Desarrollador)

Antes de crear ningún archivo, evalúa el módulo contra `backend-architecture.md`:

1. **¿Contiene reglas canónicas de la Iglesia, cálculos o emisión de certificados oficiales?**
   - **SÍ:** Corresponde a **Arquitectura Hexagonal** (ej. bautizos, matrimonios, notas marginales, misas, contabilidad).
2. **¿Es un catálogo directo o CRUD administrativo simple sin lógica de negocio?**
   - **SÍ:** Corresponde a **DRF Clásico** (ej. capillas, libros, diócesis).
3. **Regla Obligatoria:** Ante la duda, presenta la clasificación al desarrollador y **espera su confirmación** antes de iniciar el scaffolding.

---

## Opción A: Flujo para Módulo Hexagonal

Sigue este orden estricto de capas:

### 1. Dominio (`apps/<modulo>/domain/`)
- Crea `entities.py` con `@dataclass` puras de Python.
- Crea `exceptions.py` con excepciones de negocio personalizadas.
- **Regla:** CERO dependencias de Django o DRF en esta capa.

### 2. Puertos (`apps/<modulo>/ports/`)
- Crea `repositories.py` con clases abstractas (`abc.ABC`) que definan los métodos de persistencia requeridos.

### 3. Casos de Uso (`apps/<modulo>/application/`)
- Crea `use_cases.py` orquestando las reglas de negocio.
- Inyecta el puerto del repositorio en el constructor `__init__`.
- Recibe y retorna DTOs o primitivas, nunca instancias del ORM ni `request`.

### 4. Adaptadores Secundarios / Persistencia (`apps/<modulo>/adapters/secondary/`)
- Crea `models.py` siguiendo `database-rules.md`:
  - Sufijo `*Model`, `db_table` en minúsculas/plural/snake_case.
  - Clave primaria `UUIDField`.
  - Integridad referencial con `PROTECT` o `RESTRICT` (prohibido `CASCADE`).
  - Hereda de `BaseModel` si aplica.
- Crea `repositories.py` implementando el puerto mediante el ORM de Django.
- En la raíz de la app (`apps/<modulo>/models.py`), reexporta los modelos para Django.

### 5. Adaptadores Primarios / API (`apps/<modulo>/adapters/primary/`)
- Crea `serializers.py` para validación de entrada/salida.
- Crea `views.py` conectando la vista con el caso de uso mediante una fábrica simple fuera de la vista.
- Atrapa excepciones de dominio y tradúcelas a códigos HTTP adecuados (400, 404, 409).
- Exige `permission_classes = [IsAuthenticated]`.
- Bloquea el borrado físico en `destroy()` convirtiéndolo en baja lógica o retornando HTTP 405.

---

## Opción B: Flujo para Módulo DRF Clásico (CRUD Simple)

### 1. Modelo ORM (`apps/<modulo>/adapters/secondary/models.py`)
- Define el modelo con `UUIDField`, `db_table` explícito y campos de estado oficiales (`'ACTIVA'`, `'INACTIVA'`, etc. según `database-rules.md`).
- Reexporta en `apps/<modulo>/models.py`.

### 2. Serializador (`apps/<modulo>/serializers.py`)
- Crea `ModelSerializer` de DRF validando campos en `snake_case`.

### 3. Vista (`apps/<modulo>/views.py`)
- Hereda de `viewsets.ModelViewSet`.
- Define `permission_classes = [IsAuthenticated]`.
- **Sobrescribe obligatoriamente `destroy()`** para ejecutar baja lógica sobre el campo de estado o devolver HTTP 405 si el modelo no tiene estado. Prohibido permitir borrado físico.

---

## Paso Final Común: URLs, Migraciones y Pruebas Mínimas

1. **Registrar y Enrutar:**
   - Registra la app en `INSTALLED_APPS` en `config/settings.py` si es nueva.
   - Conecta las rutas en `urls.py` de la app y enlázala en `config/urls.py`.
2. **Migraciones:**
   - Ejecuta `python backend/manage.py makemigrations <modulo>` y `python backend/manage.py migrate <modulo>`.
3. **Suite de Pruebas Automatizadas (Obligatoria):**
   - Crea `apps/<modulo>/tests/test_<modulo>.py` con las 4 pruebas mínimas requeridas por `api-and-testing.md`:
     1. Solicitud anónima = 401.
     2. Rol no autorizado = 403.
     3. Petición DELETE = baja lógica o 405 (sin SQL DELETE).
     4. Datos inválidos/duplicados = 400.
4. **Verificación:**
   - Ejecuta `python backend/manage.py check` y `python backend/manage.py test apps.<modulo>`.

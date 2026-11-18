# Registro de Cambios en Reglas y Skills (.agents/) — FidesSystem

Este documento detalla la reestructuración completa del sistema de directrices, reglas de arquitectura y habilidades operativas (`.agents/rules/` y `.agents/skills/`) del proyecto **FidesSystem**, alineándolas con el estado real del repositorio tras la Etapa 1 de Seguridad y estableciendo estándares claros para el desarrollo futuro por parte de un único desarrollador.

---

## 1. Resumen de la Reestructuración

Antes de esta actualización, las reglas de agente asumían una arquitectura hexagonal teórica estricta en todo el backend y frontend (`RGL-01`), prohibían el uso de `CASCADE` de forma absoluta impidiendo la herencia multi-tabla de Django (`RGL-02`), carecían de normativas de pruebas, contratos y datos personales (`RGL-03`), y omitían las decisiones reales de permisos del rol Secretario (`FNT-02`).

Con esta actualización:
1. Se respalda el estado previo en `.agents_backup/`.
2. Se formaliza una **Arquitectura Híbrida** (Hexagonal solo para lógica compleja; DRF Clásico para CRUDs simples).
3. Se unifican los estados de modelos reales y la política de cero borrado físico (HTTP 405 y bajas lógicas).
4. Se consagra la **Clean Feature Architecture** en el frontend con prohibición absoluta de botones simulados.
5. Se crean 5 nuevas reglas que cubren seguridad de datos, contratos de API y pruebas, migración de datos legados, Git y protocolo del agente.
6. Se actualizan los skills de backend y frontend para incorporar la decisión de arquitectura y la suite obligatoria de pruebas.

---

## 2. Detalle de Cambios por Archivo y Trazabilidad con Hallazgos

| Archivo en `.agents/` | Tipo de Acción | Hallazgos Atendidos | Justificación y Principales Modificaciones |
| :--- | :--- | :--- | :--- |
| **`rules/backend-architecture.md`** | **Modificado** | `RGL-01`, `ARC-01`, `ARC-05` | Sustituye la exigencia de hexagonal puro por **Arquitectura Híbrida**. Define criterios verificables con ejemplos de cuándo usar Hexagonal (sacramentos, notas, certificados, OCR) y cuándo DRF clásico (parroquias, capillas, libros). Prohíbe que el agente decida solo sin consultar. Estandariza la ubicación de modelos en `adapters/secondary/models.py`. Documenta que `authentication` y `roles` son excepciones históricas. |
| **`rules/database-rules.md`** | **Modificado** | `RGL-02`, `DAT-01`, `DAT-02`, `SEC-05` | Ajusta la regla de `CASCADE`: prohibido en relaciones ordinarias, pero permitido exclusivamente en el `OneToOneField` de herencia multi-tabla (`PartidaBautismo` y `PartidaMatrimonio` a `PartidaBase`). Define la **Tabla Oficial de Estados** especificando el género femenino de `'ACTIVA'`/`'INACTIVA'`, y anota la situación pendiente de `PersonaModel`. Fija a `User` y `RolModel` como excepciones permanentes con ID numérico. Propone `BaseModel` en `apps/common/models.py`. |
| **`rules/frontend-architecture.md`** | **Modificado** | `FNT-01`, `FNT-04`, `FNT-11` | Desecha cualquier noción de hexagonal en frontend y adopta **Clean Feature Architecture** (`domain/`, `services/`, `hooks/`, `features/`, `components/common/`). Fija un límite orientativo de ~350 líneas para dividir componentes simples en archivos planos y complejos en carpetas con subcomponentes/modales. Prohíbe terminantemente botones con funciones simuladas (`FNT-01`). Mantiene las invariantes de auto-MAYÚSCULAS y Tailwind puro. |
| **`rules/role-permissions.md`** | **Modificado** | `FNT-02`, `SEC-02`, `SEC-04` | Incorpora al **Secretario** como digitador autorizado para buscar, crear y editar partidas y personas (sin permisos de administración de usuarios ni capillas). Define la matriz completa Rol x Acción. Enfatiza que los permisos se validan y aplican en el **Backend** (`apps/authentication/permissions.py`) y el frontend solo oculta. Documenta la jurisdicción horizontal: sede Santísima Trinidad vs datos históricos del Santuario Gran Poder. |
| **`rules/ui-components.md`** | **Modificado** | `FNT-12`, `SEC-05` | Sincroniza los estados en filtros y botones con la base de datos real (`'ACTIVA'`, `'INACTIVA'`, `'ANULADA'`). Estandariza la estructura visual de modales flotantes (backdrop blur, dimensiones, botones). Refuerza la regla de no duplicar en la búsqueda textual los campos que ya cuentan con dropdown. |
| **`rules/security-and-data.md`** | **Creado** | `SEC-01`, `SEC-03`, `SEC-06`, `SEC-07`, `SEC-09`, `SEC-10` | Regla permanente de confidencialidad y secreto canónico: prohibición absoluta de leer, abrir o procesar `backend/legacy_exports/` o `*.mdb` sin autorización. Prohibición de imprimir secretos o datos personales en logs. Variables obligatorias en producción (`SECRET_KEY`, `ALLOWED_HOSTS`, `CORS`). Exigencia de `IsAuthenticated` en todo ViewSet. Obligatoriedad de auditoría inmutable en partidas. |
| **`rules/api-and-testing.md`** | **Creado** | `OPS-01`, `FNT-08`, `INT-01` | Establece contratos en `snake_case`, respuestas de error y paginación uniforme, y correspondencia de tipos con `types.ts` (`numero_libro`, `folio`, `partida` como strings). Define estructura de testing `apps/<app>/tests/test_*.py` con independencia del archivo `.env` local. Fija las 4 pruebas mínimas obligatorias por módulo nuevo. Propone la reorganización de los tests sueltos actuales. |
| **`rules/legacy-data.md`** | **Creado** | `DAT-06`, `SEC-01` | Prohíbe la ejecución de `migrate_access_to_fides.py` sin autorización explícita, respaldo de BD y parametrización de capilla. Documenta la asignación histórica obligatoria al **Santuario Jesús del Gran Poder** y registra los defectos conocidos del script (pérdida de apellido materno y capilla fija). |
| **`rules/git-workflow.md`** | **Creado** | `OPS-02`, Guía general | Flujo de Git adaptado a un desarrollador individual: rama por tarea (`fix/...`, `feat/...`), commits atómicos con Conventional Commits, prohibición absoluta de `push --force`, rebase destructivo y merge directo a `main`. |
| **`rules/agent-protocol.md`** | **Creado** | Guía general | Protocolo obligatorio para Antigravity: lectura previa de reglas, prohibición de inventar dependencias, orden estricto de capas (dominio a UI), consulta obligatoria ante cambios destructivos, verificación con `manage.py check` y suite de tests, y reporte final de reglas aplicadas. |
| **`skills/crear-modulo-backend/SKILL.md`** | **Modificado** | `RGL-01`, `OPS-01` | Añade el **Paso 0 Obligatorio** para consultar y clasificar el módulo entre Hexagonal o DRF Clásico. Provee scaffolding específico para ambos casos e incorpora la creación de la suite de pruebas con los 4 casos mínimos. |
| **`skills/crear-modulo-frontend/SKILL.md`** | **Modificado** | `RGL-01`, `FNT-01`, `FNT-04` | Reemplaza menciones a hexagonal por Clean Feature Architecture. Estructura el componente según el límite de ~350 líneas (archivo plano vs carpeta). Obliga a usar servicios en `services/` y prohíbe funciones simuladas. |

---

## 3. Lista de Verificación (Checklist) para un Módulo Nuevo

Cada vez que el desarrollador o el agente construyan un nuevo módulo en el sistema, debe validarse contra este checklist antes de considerarlo terminado:

### En el Backend:
- [ ] **Clasificación Arquitectónica:** Se consultó al desarrollador y se determinó si el módulo es Hexagonal o DRF Clásico (`backend-architecture.md`).
- [ ] **Modelado y Nomenclatura:** Clase termina en `Model`, `db_table` en español/minúsculas/plural/snake_case (`database-rules.md`).
- [ ] **Clave Primaria:** Usa `UUIDField` como primary key (salvo excepciones autorizadas de `User` y `RolModel`).
- [ ] **Integridad Referencial:** Ninguna relación ordinaria usa `on_delete=models.CASCADE` (usa `RESTRICT`, `PROTECT` o `SET_NULL`).
- [ ] **Cero Borrado Físico:** El método `destroy()` del ViewSet ejecuta baja lógica cambiando el estado o retorna HTTP 405 Method Not Allowed.
- [ ] **Seguridad de Endpoint:** ViewSet tiene `permission_classes = [IsAuthenticated, <PermisoPorRol>]`. Ningún endpoint nuevo usa `AllowAny` ni `IsAuthenticatedOrReadOnly`.
- [ ] **Contrato de API:** Campos de salida en `snake_case`, números de libro/folio/partida serializados como `string`.
- [ ] **Suite de Pruebas Automatizadas:** Existe archivo `tests/test_<modulo>.py` que pasa limpiamente con:
  1. Prueba de rechazo anónimo (HTTP 401).
  2. Prueba de rol no autorizado (HTTP 403).
  3. Prueba de bloqueo de borrado físico / baja lógica (sin SQL DELETE).
  4. Prueba de validación de campos obligatorios/únicos (HTTP 400).
- [ ] **Verificación Global:** `python backend/manage.py check` arroja 0 errores.

### En el Frontend:
- [ ] **Tipado en Dominio:** Tipos declarados en `frontend/src/domain/types.ts` coincidiendo estrictamente con la API.
- [ ] **Servicio Desacoplado:** Métodos HTTP implementados en un archivo de servicio en `services/` aplicando auto-MAYÚSCULAS en el payload (salvo email/password/username).
- [ ] **Estructura según Complejidad:** Si supera orientativamente las ~350 líneas o requiere múltiples modales, está organizado como carpeta `features/<nombre>/` con subcomponentes separados.
- [ ] **Componentes Comunes:** Utiliza obligatoriamente `<FeatureHeader>`, `<FeatureTable>`, `<FeatureSearchFilters>` y botones de `TableButtons.tsx`.
- [ ] **Búsqueda Coherente:** El buscador textual no incluye campos que ya disponen de selector desplegable propio.
- [ ] **Cero Lógica Simulada:** Todos los botones de acción realizan peticiones reales a la API. Si es un prototipo, lleva la insignia `[PROTOTIPO]`.
- [ ] **Feedback Visual:** Utiliza `useActionAlert` montando `<ActionOverlay />` para informar el resultado de la operación.
- [ ] **Diseño Puro:** Cero archivos `.css` nuevos y cero estilos inline (100% Tailwind CSS).

---

## 4. Registro de Decisiones y Preguntas Pendientes

### Decisiones Ya Incorporadas a las Reglas:
1. **Secretario Parroquial:** Autorizado para buscar y digitar (crear/editar) partidas y personas. Sin permisos de administración de usuarios ni capillas.
2. **Excepciones de ID Numérico:** `User` y `RolModel` se mantienen permanentemente con clave numérica entera y no se migrarán a UUID.
3. **Clase Base de Modelos:** Se ubicará en `backend/apps/common/models.py` bajo el nombre `BaseModel` (con `id` UUID, `created_at` y `updated_at`).
4. **Reorganización de Pruebas:** Se aprueba la estructura `apps/<app>/tests/test_*.py`; el traslado de archivos se ejecutará en una tarea dedicada posterior.
5. **Apps `authentication` y `roles`:** Permanecen como excepciones históricas y no se refactorizarán sin orden expresa.
6. **Ubicación de Permisos:** Centralizados exclusivamente en `backend/apps/authentication/permissions.py`.
7. **Jurisdicción Parroquial:** Sede en Santísima Trinidad; datos históricos vinculados canónicamente al Santuario Jesús del Gran Poder.

### Preguntas y Asuntos Pendientes para el Desarrollador:
1. **Fecha para migración de `PersonaModel`:** ¿Deseas programar la adición del campo `estado` (`'ACTIVO'`, `'INACTIVO'`, `'FALLECIDO'`) en la próxima tarea de Base de Datos (junto a los índices de `DAT-04`), para poder habilitar la baja lógica completa de personas?
2. **Prioridad de la siguiente etapa:** Con las reglas y la seguridad de la Etapa 1 concluidas, ¿deseas abordar la corrección de permisos y rutas en el frontend (`FNT-02`, `role-permissions`), la activación de las llamadas reales en Bautismos/Matrimonios (`FNT-01`), o la reorganización de la suite de pruebas (`OPS-01`)?

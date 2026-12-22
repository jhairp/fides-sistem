---
name: Frontend Architecture and React Standards
description: Reglas de arquitectura y diseño para el frontend de FidesSystem. Define Clean Feature Architecture, estructura por tamaño de componentes, feedback visual obligatorio y consistencia de UI.
trigger: always_on
---

# Arquitectura del Frontend (FidesSystem)

Aplica al diseñar, crear o modificar componentes, páginas, servicios y hooks en `frontend/src/`. Cubre la Clean Feature Architecture, límites orientativos de tamaño, feedback visual y consistencia de UI.

Actúa como un Desarrollador Frontend Senior especializado en React, TypeScript y TailwindCSS.

---

## 1. Filosofía: Clean Feature Architecture (NO Hexagonal)

El frontend de FidesSystem **NO** es hexagonal. Intentar forzar puertos y adaptadores en el cliente web introduce capas innecesarias y fricción para un solo desarrollador.

Se adopta formalmente la **Clean Feature Architecture**, estructurada estrictamente en estas carpetas:

```
frontend/src/
├── domain/                  # Tipos e interfaces puras de TypeScript (types.ts)
├── services/                # Clientes HTTP desacoplados con Axios (divididos por dominio)
├── hooks/                   # Custom hooks reutilizables (useAuth, useActionAlert, useTheme)
├── components/common/       # Componentes visuales genéricos y estandarizados del sistema
└── features/                # Módulos de nivel de página/funcionalidad completa
```

---

## 2. Organización de Features por Tamaño y Complejidad

Para evitar componentes monolíticos gigantescos (como archivos de más de 900 líneas que mezclan modales, tablas y lógica), se estandariza el siguiente criterio:

### A. Módulos Simples (Límite orientativo: < 350 líneas)
- Se implementan como un único archivo plano: `frontend/src/features/[Nombre]Feature.tsx`.
- Adecuado para CRUDs sencillos con un único modal pequeño o sin modales anidados (ej. `CapillasFeature.tsx`, `RolesFeature.tsx`).

### B. Módulos Complejos (Límite orientativo: > 350 líneas o múltiples modales)
- Se implementan obligatoriamente como una **carpeta dedicada**:
  ```
  frontend/src/features/[nombre]/
  ├── [Nombre]Feature.tsx      # Componente principal (estado de página, filtros y tabla)
  ├── components/              # Subcomponentes exclusivos del módulo
  │   └── [DetalleCard].tsx
  └── modals/                  # Modales extraídos en archivos independientes
      ├── [Nombre]FormModal.tsx
      └── [Nombre]DetailModal.tsx
  ```
- Adecuado para `BusquedaSacramentosFeature`, `UsuariosFeature`, `BautismosFeature`, `MatrimoniosFeature`.

> [!NOTE]
> El umbral de **350 líneas es una guía orientativa**, no una regla rígida. La meta es mantener los archivos legibles, mantenibles y fáciles de auditar por una sola persona.

---

## 3. Invariantes de Interfaz y Lógica de Negocio

### 1. Auto-MAYÚSCULAS en Formularios y Textos
- Todo campo de texto ingresado por el usuario debe transformarse automáticamente a **MAYÚSCULAS** (tanto en el valor visual del input mediante `toUpperCase()` como en el payload enviado al backend).
- **Excepciones Estrictas (deben respetar formato original):**
  - Correo electrónico (`email`)
  - Contraseñas (`password`, `new_password`, etc.)
  - Nombres de usuario (`username`)
  - URLs o enlaces web (`foto_url`)

### 2. Feedback Visual Constante con `useActionAlert`
Toda mutación exitosa sobre datos (creación, edición, baja lógica o cambio de estado) debe disparar la experiencia visual unificada:
```tsx
const { isVisible, alertType, alertMessage, triggerAlert } = useActionAlert();

// Al tener éxito en la llamada API:
triggerAlert('creado', 'Registro guardado exitosamente.');
// o: triggerAlert('editado', '...'), triggerAlert('eliminado', '...'), triggerAlert('activo', '...')

// En el JSX del componente principal:
<ActionOverlay isVisible={isVisible} type={alertType} message={alertMessage} />
```

### 3. Cero Archivos CSS y Cero Estilos Inline
- **PROHIBIDO** crear archivos `.css`, `.scss` o usar `style={{}}`.
- El 100% del diseño, espaciados, colores y transiciones debe lograrse con utilidades de **Tailwind CSS** y librerías especializadas ya instaladas (`framer-motion`, `lucide-react`).

### 4. Prohibición Absoluta de Funciones Simuladas
- **PROHIBIDO** dejar botones de "Guardar", "Anular" o "Desactivar" que muestren alertas de éxito sin ejecutar una llamada real a la API (`apiService` o cliente HTTP).
- Si un componente es un prototipo visual o boceto temporal en desarrollo, debe incluir obligatoriamente un badge visual prominente en la interfaz:
  `<span className="px-2 py-1 text-xs bg-amber-500/20 text-amber-500 rounded-md font-bold">[PROTOTIPO / NO PERSISTIDO]</span>`.

---

## 4. Consistencia Visual: Qué es IDÉNTICO vs Qué PUEDE VARIAR

Para que el sistema se sienta como un producto profesional único sin sacrificar las necesidades de cada sacramento:

### Elementos que deben ser IDÉNTICOS en todos los módulos:
- **Cabecera de Página:** Uso de `<FeatureHeader title="..." description="..." onAdd={...} />`.
- **Estructura de Tabla:** Uso de `<FeatureTable />` con botón de estado `StatusToggleButton` y edición `EditButton`.
- **Barra de Búsqueda y Filtros:** Uso de `<FeatureSearchFilters />`.
- **Modales Flotantes:**
  - Fondo backdrop: `fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm`.
  - Contenedor modal: `bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl`.
  - Botones de acción modal: Cancelar a la izquierda (gris/outline), Guardar a la derecha (`azul` de la marca, ver `ui-components.md`).
- **Manejo de Errores:** Errores de validación (HTTP 400) dentro de la modal en texto rojo/banner superior; errores 500 en alerta general.

### Elementos que PUEDEN VARIAR (con mecanismo permitido):
- **Capillas:** Integración de mapa geográfico (Google Maps o OpenStreetMap) encapsulado dentro de una pestaña o tarjeta dedicada.
- **Sacramentos / OCR:** Visor de imagen escaneada histórica o captura de cámara encapsulado en `CertificatePreviewModal` o visor lateral dividido.
- **Misas / Intenciones:** Selector de vista de calendario o agenda semanal.
- **Mecanismo Permitido:** Cualquier control especializado debe encapsularse en un subcomponente propio dentro de la carpeta `components/` o `modals/` de la feature, sin romper el contenedor principal de la página.

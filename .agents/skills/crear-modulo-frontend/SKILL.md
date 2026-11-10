---
name: crear-modulo-frontend
description: Scaffolding guiado para crear un nuevo módulo visual en React en FidesSystem usando Clean Feature Architecture, componentes comunes y conexión real con la API.
---

# Procedimiento: Crear Nuevo Módulo Frontend (FidesSystem)

Aplica cuando el desarrollador solicite crear una nueva pantalla o módulo en el frontend de React (ej. "Crea la pantalla para Gestión de Misas" o "Crea la interfaz de Bautismos").

Sigue estrictamente estos pasos:

---

## Paso 1: Tipos del Dominio (`frontend/src/domain/types.ts`)
1. Define las interfaces TypeScript puras correspondientes al módulo.
2. Asegura la coherencia con el backend:
   - `numero_libro`, `numero_folio`, `numero_partida` deben ser `string`.
   - Claves estrictamente en `snake_case` coincidiendo con el serializador DRF.

---

## Paso 2: Servicio API Desacoplado (`frontend/src/services/`)
1. Crea o extiende un cliente de servicio por dominio (ej. `misasService.ts`, `sacramentosService.ts`), evitando sobrecargar `api.ts`.
2. Implementa los métodos HTTP con Axios:
   - Aplica `.toUpperCase()` a los campos de texto en el payload antes de enviarlos (salvo `email`, `password`, `username`).
   - Maneja respuestas y propagación de errores.

---

## Paso 3: Estructura del Feature según Complejidad

Evalúa el tamaño orientativo del componente:

- **Módulo Simple (< 350 líneas, CRUD directo):**
  - Crea un único archivo: `frontend/src/features/[Nombre]Feature.tsx`.
- **Módulo Complejo (> 350 líneas, múltiples modales o lógica pesada):**
  - Crea una carpeta estructurada:
    ```
    frontend/src/features/[nombre]/
    ├── [Nombre]Feature.tsx
    ├── components/
    │   └── [NombreCard].tsx
    └── modals/
        ├── [Nombre]FormModal.tsx
        └── [Nombre]DetailModal.tsx
    ```

---

## Paso 4: Reutilización Obligatoria de Componentes UI Comunes

Está **PROHIBIDO** crear tablas HTML directas o barras de búsqueda sueltas. Debes importar y usar:
1. `<FeatureHeader title="..." description="..." onAdd={...} />` para el encabezado.
2. `<FeatureSearchFilters />` para filtros y buscador textual (no filtrar por texto campos que ya tienen dropdown selector).
3. `<FeatureTable data={...} columns={...} />` para el listado tabular.
4. `StatusToggleButton` y `EditButton` de `components/common/TableButtons` para las acciones de cada fila (centradas con `className: 'text-center'`).

---

## Paso 5: Feedback Visual y Conexión Real (PROHIBIDO SIMULAR)

1. **Cero Lógica Simulada:**
   - Todo botón de "Guardar", "Anular" o "Desactivar" debe invocar un endpoint real mediante el servicio de Axios.
   - Si se trata de un prototipo en desarrollo, añade obligatoriamente la etiqueta visible:
     `<span className="text-xs bg-amber-500/20 text-amber-500 px-2 py-0.5 rounded font-bold">[PROTOTIPO]</span>`.
2. **Feedback Unificado:**
   - Importa `useActionAlert` y monta `<ActionOverlay isVisible={isVisible} type={alertType} message={alertMessage} />`.
   - Dispara `triggerAlert('creado', '...')` al recibir respuesta exitosa del servidor.
3. **Manejo de Errores:**
   - Muestra errores HTTP 400 dentro del modal en el campo respectivo o en un banner superior.

---

## Paso 6: Verificación de Estilos
1. Verifica que no se hayan creado archivos `.css` ni usado estilos inline `style={{}}`.
2. Comprueba que la vista sea totalmente responsiva y compatible con modo oscuro (`dark:`).

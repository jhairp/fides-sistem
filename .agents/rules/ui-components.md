---
name: Frontend UI Components Guideline
description: Guía de uso obligatorio para componentes visuales comunes de React en FidesSystem (tablas, botones de acción, filtros y modales estandarizados).
trigger: always_on
---

# Guía de Componentes UI Comunes (FidesSystem)

Aplica al crear o modificar vistas con tablas, formularios y filtros en React (`frontend/src/`). Cubre el uso obligatorio de los componentes compartidos de `frontend/src/components/common/`.

---

## 1. Obligatoriedad de Componentes Genéricos

Al construir o modificar pantallas en el frontend de FidesSystem, está **PROHIBIDO** maquetar tablas HTML manuales, botones con clases Tailwind repetidas o barras de búsqueda ad-hoc. Siempre debes reutilizar los componentes estandarizados de `frontend/src/components/common/`.

---

## 2. Componentes Comunes Disponibles

### A. Cabecera Estándar (`FeatureHeader.tsx`)
Renderiza el título de la página, descripción y el botón de acción principal ("Nuevo Registro"):
```tsx
import { FeatureHeader } from '../components/common/FeatureHeader';

<FeatureHeader
  title="Gestión de Bautismos"
  description="Registro canónico y emisión de partidas sacramentales"
  onAdd={() => setShowCreateModal(true)}
  addLabel="REGISTRAR BAUTISMO"
/>
```

### B. Barra de Búsqueda y Filtros (`FeatureSearchFilters.tsx`)
Unifica el cuadro de búsqueda textual con uno o más selectores desplegables:
```tsx
import { FeatureSearchFilters } from '../components/common/FeatureSearchFilters';

<FeatureSearchFilters
  searchTerm={searchTerm}
  onSearchTermChange={setSearchTerm}
  placeholder="BUSCAR POR NOMBRE, CI O FOLIO..."
  selectFilters={[
    {
      value: filterEstado,
      onChange: setFilterEstado,
      placeholder: 'TODOS LOS ESTADOS',
      options: [
        { label: 'ACTIVAS', value: 'ACTIVA' },
        { label: 'ANULADAS', value: 'ANULADA' }
      ]
    }
  ]}
/>
```

> [!IMPORTANT]
> **Regla de Búsqueda Exclusiva:** Los campos que tengan un filtro selector dedicado (como "Estado", "Rol" o "Capilla") **NO deben incluirse** en la búsqueda textual de `searchTerm`. La búsqueda de texto se reserva para nombres, números de cédula, folios o descripciones.

### C. Tabla de Registros (`FeatureTable.tsx`)
Componente base para el renderizado paginado o continuo de filas con estados y acciones:
```tsx
import { FeatureTable } from '../components/common/FeatureTable';
import type { TableColumn } from '../components/common/FeatureTable';

<FeatureTable
  title="Partidas Registradas"
  data={partidas}
  columns={columns}
  loading={loading}
/>
```

### D. Botones de Tabla Estandarizados (`TableButtons.tsx`)
Ubicados en las celdas de la columna "Acciones" (la cual debe estar siempre centrada con `className: 'text-center'`):

1. **`StatusToggleButton`:** Para alternar estados activos/inactivos respetando la nomenclatura del modelo:
   ```tsx
   import { StatusToggleButton } from '../components/common/TableButtons';

   // Para modelos en femenino (Capillas, Parroquias):
   <StatusToggleButton
     isActive={item.estado === 'ACTIVA'}
     onToggle={() => handleToggle(item.id)}
     activeText="ACTIVA"
     inactiveText="INACTIVA"
   />
   ```
2. **`EditButton`:** Botón cuadrado estandarizado amarillo con ícono de lápiz:
   ```tsx
   import { EditButton } from '../components/common/TableButtons';

   <EditButton onClick={() => handleEdit(item)} title="Editar Registro" />
   ```

---

## 3. Estándar de Modales Flotantes (Formularios)

Todo modal de creación o edición debe respetar exactamente la estructura visual del proyecto:
- **Backdrop:** `fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in`
- **Contenedor:** `relative w-full max-w-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6`
- **Inputs:** `w-full p-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-amber-500`
- **Botones del Pie de Modal:**
  - Cancelar: `px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800`
  - Guardar: `px-5 py-2 text-sm font-bold rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 shadow-md`

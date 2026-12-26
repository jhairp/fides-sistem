---
name: Frontend UI Components Guideline
description: Guía de uso obligatorio para componentes visuales comunes de React en FidesSystem (tablas, botones de acción, filtros y modales estandarizados).
trigger: always_on
---

# Guía de Componentes UI Comunes (Confé)

Aplica al crear o modificar vistas con tablas, formularios y filtros en React (`frontend/src/`). Cubre el uso obligatorio de los componentes compartidos de `frontend/src/components/common/`.

---

## 1. Obligatoriedad de Componentes Genéricos

Al construir o modificar pantallas en el frontend de FidesSystem, está **PROHIBIDO** maquetar tablas HTML manuales, botones con clases Tailwind repetidas o barras de búsqueda ad-hoc. Siempre debes reutilizar los componentes estandarizados de `frontend/src/components/common/`.

---

## Marca Confé

- **Colores:** la paleta es café y blanco. Los tokens conservan el nombre de la paleta azul anterior: `azul` es el café principal, `celeste` el caramelo y `blue-*` la escala café. Usar los tokens de `frontend/src/index.css` (`azul`, `azul-fuerte`, `texto`, `gris`, `linea`, `cielo`, `bruma`, etc.). El ámbar y los degradados no se usan en tablas, indicadores ni botones. `anulada` es solo para partidas anuladas y errores.
- **Fuentes:** `font-titulo` (Alegreya Sans) para títulos, nombres de personas y números de libro, folio y partida; Archivo para el resto. La base es de 14 px (`text-base`) y ningún texto nuevo baja de 12 px (`text-xs`).
- **Rótulos:** títulos, etiquetas y botones con mayúscula inicial, no en mayúsculas. Los datos se siguen guardando en MAYÚSCULAS; para mostrarlos como nombre propio se usa `nombrePropio` de `utils/texto.ts`.
- **Barra superior y menú:** `Navbar.tsx` va en `azul` (café) con el logo en blanco, la capilla al centro (`CapillasBarra.tsx`), las notificaciones, el tema y la cuenta; `Sidebar.tsx` lleva solo las opciones. En teléfono, la cuenta pasa al menú.
- **Logo:** siempre con `components/common/Logo.tsx`. Con la palabra, mínimo 72 px de ancho; por debajo, solo la paloma (`variante="simbolo"`).
- **Cargas y cambios de página:** toda espera de datos usa `components/common/Cargando.tsx`: mientras está montado, `PantallaCarga` (una sola, en `App.tsx`) oscurece toda la pantalla y la paloma del logo aletea al centro, sin texto visible. Todo cambio de pestaña va dentro de `components/common/Transicion.tsx` (muestra la misma pantalla en el instante del cambio, al menos 0,7 s). Las páginas ya lo tienen desde `App.tsx`. No usar spinners ni textos sueltos de «Cargando».
- **Arco:** la forma `rounded-t-full` sobre `ingreso` se reserva para el ingreso, el inicio y el perfil.
- **Gráficos:** bautismos en `azul` y matrimonios en `celeste` (en modo oscuro, `blue-400` y `celeste`).
- **Libros:** en la biblioteca, el lomo lleva el color de su sacramento: tokens `libro-bautismo` (café), `libro-comunion` (oliva), `libro-confirmacion` (vino) y `libro-matrimonio` (caramelo).
- **Libro, folio y partida:** siempre con `components/common/Signatura.tsx`.

---

## 2. Componentes Comunes Disponibles

### A. Cabecera Estándar (`FeatureHeader.tsx`)
Renderiza el título de la página, descripción y el botón de acción principal ("Nuevo Registro"):
```tsx
import { FeatureHeader } from '../components/common/FeatureHeader';

<FeatureHeader
  title="Bautismos"
  description="Partidas de su capilla."
  action={<Button onClick={() => setFormAbierto(true)}>Nueva partida</Button>}
/>
```
El título va grande y sin ícono. Es corto y coincide con el nombre de la opción en el menú.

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
2. **`EditButton`:** Ícono de lápiz en `azul` (café) sin relleno, de 36 × 36 px. Las demás acciones de ícono (ver, imprimir) usan `btnIcono` de `features/partidas/utils.ts`, con el mismo tamaño y color:
   ```tsx
   import { EditButton } from '../components/common/TableButtons';

   <EditButton onClick={() => handleEdit(item)} title="Editar Registro" />
   ```

---

## 3. Estándar de Modales Flotantes (Formularios)

Todo modal de creación o edición debe respetar exactamente la estructura visual del proyecto:
> Los formularios largos de partidas pasarán a página propia (guía de diseño de Confé). Los demás siguen en modal.

- **Backdrop:** `fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in`
- **Contenedor:** `relative w-full max-w-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl p-6`
- **Inputs:** `w-full p-2.5 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-texto dark:text-slate-100` (el foco visible es global, en `index.css`)
- **Botones del Pie de Modal:**
  - Cancelar: `px-4 py-2 text-sm font-semibold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800`
  - Guardar: `px-5 py-2 text-sm font-semibold rounded-lg bg-azul hover:bg-azul-fuerte text-white`

# Pendientes y prototipos (FidesSystem)

Registro obligatorio de pantallas marcadas `[PROTOTIPO / NO PERSISTIDO]` y de trabajo pendiente conocido.
Actualizar al cerrar cada fase.

## Prototipos visibles (sin persistencia)

| Pantalla | Archivo | Qué falta | Fase |
| :--- | :--- | :--- | :--- |
| Eventos / intenciones de misa | `frontend/src/features/EventosFeature.tsx` | Modelo, API y calendario real (preguntar librería) | 5 |
| Comprobantes | `frontend/src/features/ComprobantesFeature.tsx` | Certificado de ejemplo fijo; recibos de pago reales. Los certificados reales ya se imprimen desde Bautismos y Matrimonios | 4 |
| OCR | `frontend/src/features/OCRFeature.tsx` | Lectura simulada; no hay motor OCR (requiere decidir dependencia) | sin fase |

## Pendientes conocidos

- **Capillas:** modal de alta/edición y mapa (rama `feat/capillas`, 5 commits sin fusionar). Fase 2.1.
- **Parroquias y Libros:** sin pantalla propia (la API ya existe). Fase 2.2.
- **Usuarios:** el formulario asigna una sola capilla; párroco, rector y sacerdote necesitan varias. Fase 2.3.
- **Notificaciones:** el centro de notificaciones está vacío (sin fuente de datos). Fase 3.
- **Certificado de matrimonio:** formato provisional hasta tener el modelo oficial de la parroquia.
- **Rol FELIGRÉS:** no hay vínculo usuario ↔ ficha de persona; hoy no ve partidas ni personas.
- **DAT-01:** `AuditoriaPartidaModel.partida` usa `on_delete=CASCADE` (contradice database-rules.md §3). Corregir requiere migración: pedir aprobación.
- **Personas huérfanas:** al editar una partida cambiando datos de una persona se crea una ficha nueva; la anterior queda sin partida.
- **`services/api.ts`:** funciones sin uso y tipos `any` (errores de lint previos).

---
name: Role Hierarchy, Permissions Matrix and Jurisdiction
description: Jerarquía de roles canónicos de FidesSystem, matriz de permisos Rol x Acción, reglas de restricción vertical, ubicación única de permisos y filtrado territorial.
trigger: always_on
---

# Jerarquía de Roles y Permisos (FidesSystem)

Aplica al definir control de acceso, permisos en endpoints DRF, serializadores y visibilidad en frontend. Cubre la jerarquía canónica de roles, matriz de permisos, restricción vertical y jurisdicción horizontal.

---

## 1. Principio Fundamental de Seguridad

> [!IMPORTANT]
> **El Backend Gobierna la Seguridad:** Todos los permisos, restricciones verticales y filtros de jurisdicción deben ser validados y aplicados obligatoriamente en el **Backend** mediante clases de permiso DRF (`BasePermission`), lógica en vistas y serializadores.
> 
> El **Frontend solo oculta o deshabilita elementos visuales** (botones, menús del Sidebar) para mejorar la experiencia de usuario (ergonomía), **nunca como mecanismo de seguridad**.

---

## 2. Ubicación Única de Clases de Permisos

Todas las clases de permisos personalizadas para el backend deben residir de manera centralizada y reutilizable en:

```
backend/apps/authentication/permissions.py
```

### Clases Existentes y Estandarizadas:
- `CanManageUsersPermission`: Permite administrar cuentas de usuario (`list`, `create`, `update`, `partial_update`, `destroy`, `toggle_active`) únicamente a roles con atribuciones de gobierno (`SUPERADMIN`, `ADMINISTRADOR`, `PARROCO`, `RECTOR` o superusuario).
- Los módulos nuevos deben importar y reutilizar las clases de este archivo o añadir nuevas clases generales allí, en lugar de dispersar permisos en archivos locales.

---

## 3. El Rol de SECRETARIO

Por decisión eclesiástica y operativa de la parroquia:
- **Atribuciones:** El Secretario es el encargado principal de la digitación parroquial. Puede **buscar, crear y editar** partidas sacramentales (bautismo, matrimonio), notas marginales y fichas de personas.
- **Límites:** Tiene **CERO permisos de administración sobre usuarios** (no puede listar usuarios, crearlos ni modificar contraseñas de terceros) y sobre la configuración institucional de **capillas o parroquias**.

---

### Sacerdote y Rector (decisión 2026-12-24)

| | `SACERDOTE` | `RECTOR` |
| :--- | :--- | :--- |
| **Pertenece a** | Su parroquia, y por ella a todas sus capillas. No tiene capillas asignadas (`user.capillas` vacío). | Una capilla, siempre: la cuenta no se guarda sin ella. |
| **Registros** (partidas, notas, personas, libros) | De todas las capillas de su parroquia. | De su capilla. |
| **Información interna de la capilla** (dashboard, ingresos y egresos, eventos y misas, reservas, pagos, horarios y precios de eventos) | **No la ve** (HTTP 403). Consulta los horarios en el calendario público y ve los eventos que le asignaron a él. | La ve completa, solo de su capilla. |

- Un sacerdote puede ser rector: su cuenta pasa al rol `RECTOR` con su capilla asignada y conserva su vínculo con la parroquia. Cada cuenta tiene un solo rol.
- La parroquia de la cuenta `SACERDOTE` es la del vínculo `PROPIO` activo de su persona (`sacerdotes_parroquia`, `User.parroquia_sacerdote`). Si se le quita de la parroquia, la cuenta deja de ver sus registros. Ser `INVITADO` en otra parroquia no da acceso a ella.
- Al crear la cuenta se indica la parroquia; el párroco solo puede indicar la de sus capillas. Un sacerdote ya registrado se vincula, no se vuelve a registrar.

---

## 4. Matriz Completa de Permisos (Rol x Acción)

| Rol Canónico | Sacramentos (Partidas) | Personas (Fieles) | Libros Sacramentales | Capillas / Parroquias | Gestión de Usuarios | Auditoría / Logs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`SUPERADMIN`** | Total (`add`, `change`, `soft-del`, `view`) | Total | Total | Total | Total (cualquier rol) | Total (`view`) |
| **`ADMINISTRADOR`** | Total (`add`, `change`, `soft-del`, `view`) | Total | Total | Total | Crear/Editar (solo roles eclesiásticos) | Solo lectura básica |
| **`PARROCO`** | Total (en su parroquia/capillas) | Total | Total | Total | Crear/Editar (`RECTOR`, `SACERDOTE`, `SECRETARIO`) | Solo lectura jurisdicción |
| **`RECTOR`** | Total (en su capilla asignada) | Total | Total (su capilla) | Editar (su capilla) | Crear/Editar (`SECRETARIO` en su capilla) | Solo lectura su capilla |
| **`SACERDOTE`** | `add`, `change`, `view` (todas las capillas de su parroquia) | `add`, `change`, `view` | `view` y `add` (capillas de su parroquia) | Solo lectura (`view`) | Cero permisos | Sin acceso |
| **`SECRETARIO`** | `add`, `change`, `view` | `add`, `change`, `view` | `view` y `add` (solo en su capilla) | Solo lectura (`view`) | Cero permisos | Sin acceso |
| **`FELIGRES`** | Solo `view` de sus partidas | Solo `view` de su perfil | Sin acceso | Solo lectura (`view`) | Cero permisos | Sin acceso |

*Nota: La acción `soft-del` corresponde a la baja lógica o anulación; el borrado físico está prohibido para todos los roles.*

---

## 5. Reglas de Restricción Vertical (Prevención de Escalada de Privilegios)

Nadie puede asignar un rol igual o superior al suyo:
1. **`SUPERADMIN`:** Puede crear o asignar cualquier rol.
2. **`ADMINISTRADOR`:** Puede asignar `PARROCO`, `RECTOR`, `SACERDOTE`, `SECRETARIO`, `FELIGRES`. Prohibido crear `SUPERADMIN` o `ADMINISTRADOR`.
3. **`PARROCO`:** Solo puede asignar `RECTOR`, `SACERDOTE` y `SECRETARIO`.
4. **`RECTOR`:** Solo puede asignar `SECRETARIO` para su propia capilla.
5. **Otros Roles (`SACERDOTE`, `SECRETARIO`, `FELIGRES`):** Bloqueados con `HTTP 403 Forbidden` al intentar gestionar usuarios.

Lo mismo vale para editar, activar o desactivar cuentas: solo las de rol inferior al propio (HTTP 403). Un `RECTOR` no puede desactivar al `PARROCO`.

La asignación se valida en `UserCreateUpdateSerializer.validate()` y el cambio de cuentas existentes en `CanManageUsersPermission.has_object_permission()`; ambos usan `ROLES_ADMINISTRABLES` de `permissions.py`.

---

## 6. Reglas de Jurisdicción Horizontal y Contexto Parroquial

- **Contexto Parroquial Real:**
  - **Sede Principal:** Parroquia Santísima Trinidad.
  - **Registros Históricos:** Los más de 22,800 registros legados corresponden históricamente al **Santuario Jesús del Gran Poder**.
- **Asignación Multi-Capilla:** Los usuarios eclesiásticos (`PARROCO`, `RECTOR`) pueden estar vinculados a múltiples capillas mediante la relación `User.capillas`. El `SACERDOTE` se vincula a la parroquia (ver «Sacerdote y Rector»).
- **Regla de Filtrado:** Todo usuario autenticado que no sea superusuario ni tenga rol `SUPERADMIN` o `ADMINISTRADOR` ve y escribe **única y exclusivamente** en las partidas, libros y capillas de su jurisdicción. La jurisdicción es estricta por capilla asignada (la del `SACERDOTE`, todas las capillas de su parroquia): ser sede principal no otorga acceso a las demás capillas de la parroquia. La única vista que abarca todas las capillas es Búsqueda de Sacramentos (solo lectura, personal parroquial; `FELIGRES` no accede): de las partidas fuera de la jurisdicción del usuario el backend devuelve solo nombres y apellidos del titular (y cónyuge), libro, página, partida, fechas de nacimiento y celebración, tipo de sacramento e iglesia (`acceso_restringido: true`); las de su jurisdicción, completas (decisión 2026-12-17). La lógica vive en un único helper:
  ```python
  from apps.authentication.permissions import capillas_en_jurisdiccion
  ids = capillas_en_jurisdiccion(request.user)  # None = sin restricción
  if ids is not None:
      qs = qs.filter(libro__capilla_id__in=ids)
  ```
- **Anulación de partidas:** solo `SUPERADMIN`, `ADMINISTRADOR`, `PARROCO` y `RECTOR` (`CanManageSacramentosPermission`). `SACERDOTE` y `SECRETARIO` crean y editan, pero no anulan.
- **Capillas y parroquias (decisión 2026-12-12):** el `PARROCO` crea capillas solo en la parroquia de sus capillas (y queda asignado a la nueva), edita solo sus capillas y la parroquia de estas; crear o dar de baja parroquias es solo de `SUPERADMIN` y `ADMINISTRADOR`. El `RECTOR` edita su capilla pero no la da de baja. Dar de baja por `PATCH estado` exige los mismos roles que `DELETE`.
- **Capillas por usuario:** `PARROCO` y `RECTOR` pueden tener varias (el `RECTOR`, al menos una); `SECRETARIO` solo una; `SACERDOTE` y `FELIGRES`, ninguna. Nadie asigna capillas fuera de su jurisdicción.
- **Feligreses:** El rol `FELIGRES` no tiene capilla asignada (`user.capillas` siempre vacío).
- **Tipos de evento y precios por capilla (decisión 2026-12-18):** el catálogo general (`/api/liturgia/tipos-evento/`) lo ven y editan solo `SUPERADMIN` y `ADMINISTRADOR` (y superusuario). Los tipos y precios de cada capilla (`/api/liturgia/tipos-evento-capilla/`) los editan ellos y, desde las decisiones 2026-12-25 y 2026-12-26, el `RECTOR` y el `PARROCO` en sus capillas: cambian precio, duración y estado, y crean tipos que solo ofrece esa capilla (`nuevo-tipo/`). El nombre y la categoría de un tipo se cambian desde la capilla solo si ninguna otra lo ofrece (`tipo_propio`); habilitar un tipo del catálogo es de la administración. Leer las ofertas por capilla: el personal de la capilla (no el `SACERDOTE`) y `FELIGRES` solo las activas. Los tipos comunes se ofrecen en toda capilla nueva; los específicos (ej. MISA DE PRESTES MAYORES, en el Santuario y la sede) solo donde el administrador los habilite.
  Precios (decisión 2026-12-25, `liturgia.0019`): la sede ofrece solo los 8 tipos que dictó Jhair; en el Santuario la misa de salud cuesta 300 Bs; los tipos sin precio quedaron `INACTIVO` en todas las capillas.
  Duración y certificados (decisión 2026-12-26): todos los tipos de evento duran 60 minutos (`liturgia.0020`); los certificados de la sede y del Santuario cuestan 70 Bs (`sacramentos.0017`).
  Las parroquias externas importadas de Access (`legacy_source`) reciben esas ofertas en `INACTIVO`.
- **Sacerdotes por parroquia (decisión 2026-12-24):** cada sacerdote es `PROPIO` de una sola parroquia y puede ser `INVITADO` en otras (`/api/sacramentos/sacerdotes-parroquia/`); todas las capillas de la parroquia los comparten. Enlazar o quitar propios es de `SUPERADMIN`, `ADMINISTRADOR` y `PARROCO`; agregar o quitar invitados, de todo el personal; siempre en la parroquia de sus capillas. Partidas, notas marginales y eventos solo admiten sacerdotes de la parroquia de la capilla (sin parroquia, cualquiera). El invitado celebra, pero no certifica ni autoriza notas. Un sacerdote ya asignado se conserva al editar.
- **Estado de los sacerdotes (decisión 2026-12-24):** módulo Sacerdotes. `ACTIVO` recibe eventos y figura en los registros; `INACTIVO` (ya no ejerce) y `FALLECIDO` no reciben eventos, pero se siguen eligiendo en bautizos, matrimonios, notas y demás registros. Lo ve todo el personal; lo cambian `SUPERADMIN`, `ADMINISTRADOR` y `PARROCO` (este, no el de un invitado que pertenece a otra parroquia). No se puede quitar del estado `ACTIVO` a quien tiene eventos por celebrar (HTTP 400). `PARROCO` y `RECTOR` también son sacerdotes: su persona queda como `PROPIO` de la parroquia de su capilla.
- **Eventos asignados (decisión 2026-12-24):** todo evento o reserva que se crea sin sacerdote va al `RECTOR` de su capilla; en la sede, al `PARROCO` si está asignado a ella y, si no, a su rector. Si falta el primero, no está activo o celebra en otra capilla a esa hora, va al otro; si no hay ninguno, queda sin asignar. El personal de la capilla puede cambiarlo. `/api/liturgia/eventos-asignados/` muestra a `SACERDOTE`, `RECTOR` y `PARROCO` únicamente los suyos, con las intenciones y sin solicitantes, teléfonos ni montos; las solicitudes sin pago salen «por confirmar».
- **Intercambio de eventos (decisión 2026-12-24):** el sacerdote asignado pide a otro que celebre su evento y el evento cambia de sacerdote solo cuando el otro acepta (`/api/liturgia/eventos-asignados/{id}/intercambiar/`, `/api/liturgia/intercambios/`). Puede recibirlo un `SACERDOTE`, `RECTOR` o `PARROCO` con cuenta activa, persona `ACTIVO`, de la parroquia de la capilla y libre a esa hora. Hay un solo pedido pendiente por evento; lo retira quien lo pidió, y caduca si el evento pasó, se canceló o el personal lo reasignó. Los avisos salen en la campana de ambos.
- **Aviso de evento nuevo (decisión 2026-12-24):** al registrarse un evento en el calendario, la campana avisa al sacerdote asignado (normalmente el rector) hasta que lo ve; si se reasigna, avisa al nuevo. No se avisa lo que registró él mismo, y una solicitud sin pago se avisa cuando se paga. En Eventos asignados, lo que ya terminó pasa a «Anteriores», aunque sea de hoy.
- **Horarios, grilla de misas y bloqueos (decisión 2026-12-18):** `SUPERADMIN` y `ADMINISTRADOR` en todas las capillas; `PARROCO` y `RECTOR` solo en sus capillas (no pueden bloquear toda la parroquia); el resto solo lectura, salvo el `SACERDOTE`, que no accede. Un bloqueo se impide (HTTP 400 con la lista) mientras haya eventos no cancelados en su rango. El horario de atención, los descansos y la grilla de misas son permanentes (se repiten cada semana, sin vencimiento); cancelar un día u horario concreto se registra aparte como bloqueo con motivo `CANCELACION` (puede ser de día completo), sin tocar la grilla (decisión 2026-12-18).
- **Horarios de misa (decisión 2026-12-25):** toda misa (tipo de categoría `MISA`) empieza en hora en punto y dura exactamente 1 hora; el backend rechaza lo demás (HTTP 400) al crear, mover o cambiar de tipo un evento, en la grilla y en la duración de los tipos. Los demás eventos no tienen esa regla. Horas de inicio, guardadas en `horarios_atencion` (`liturgia.0018`): Santuario, lunes, miércoles y viernes 10, 11, 12, 16, 17 y 18; martes y jueves 16 y 17; sábado 10, 11 y 12; domingo 7, 9, 10, 11 y 12. Sede, lunes a viernes 10, 11, 12, 16, 17 y 18. La franja de clase `OCASIONAL` (Santuario, 19:00 de lunes, miércoles y viernes) solo la usa el personal: no se ofrece a los feligreses, que sí pueden sumar su intención a la misa que el personal abra ahí. Un día sin franjas no se ofrece en línea, pero el personal puede registrar en él.
- **Reservas y pagos (decisión 2026-12-18):** el personal de la capilla (`SUPERADMIN` a `RECTOR` y `SECRETARIO`; no el `SACERDOTE`) crea y edita reservas y registra pagos (método obligatorio QR o EFECTIVO, nunca más que el saldo) en su jurisdicción; anular un pago, con motivo, es solo de `SUPERADMIN`, `ADMINISTRADOR`, `PARROCO` y `RECTOR`. `FELIGRES` crea solicitudes (origen WEB, o WHATSAPP si además abre el chat de la capilla) solo en capillas completas y ve y cancela solo las suyas sin pagos; no ve intenciones ajenas ni saldos. Una solicitud sin pago no aparta el horario ni aparece en el calendario (va a la bandeja de solicitudes); si un horario exclusivo ya está pagado, otro pago se rechaza.
- **Calendario público y capilla completa (decisión 2026-12-18):** el calendario se ve sin iniciar sesión; reservar exige cuenta `FELIGRES` (registro público). Solo aparecen y reciben solicitudes en línea las capillas completas: `ACTIVA`, no importada de Access (`legacy_source` vacío), con WhatsApp, teléfono, dirección o coordenadas y al menos un usuario activo `PARROCO` o `RECTOR` asignado (el `SACERDOTE` ya no cuenta: no atiende las solicitudes de una capilla). El módulo Capillas muestra al personal qué falta (`faltantes_calendario`).
- **Fotos de capillas (decisión 2026-12-25):** las agregan y quitan los mismos roles que editan la capilla (`SUPERADMIN` a `RECTOR`, en su jurisdicción), solo JPG, PNG o WEBP, hasta 10 por capilla y 10 MB cada una. Se guardan en la base (`fotos_capilla`), no en disco: el del servidor de despliegue se borra en cada publicación. La vista de feligreses, con o sin cuenta, es `/calendario` (un cuadro por capilla), `/calendario/{id}` (la capilla) y `/calendario/{id}/reservar` (su calendario).
- **Contabilidad (decisión 2026-12-18):** `SUPERADMIN` y `ADMINISTRADOR` en todas las capillas; `PARROCO`, `RECTOR` y `SECRETARIO` en las suyas. El `SECRETARIO` registra movimientos manuales y ve informes, pero no anula ni cierra meses; anular (con motivo) y cerrar el mes es de `SUPERADMIN` a `RECTOR`, y reabrir un mes cerrado solo de `SUPERADMIN` y `ADMINISTRADOR`. `SACERDOTE` y `FELIGRES` no acceden. Un mes cerrado no admite movimientos nuevos ni anulaciones en sus fechas. Cuando una reserva queda `PAGADA` se registra en la misma transacción un ingreso por su monto total en la cuenta de su tipo de evento (sin cuenta: 1.1.14 Donación); si deja de estar pagada, ese ingreso se anula. Los anticipos (`PAGO_PARCIAL`) aún no son ingreso.
- **Capacidad de los libros (decisión 2026-12-26):** cada libro guarda `paginas` (base 400) y `partidas_por_pagina` (base 3); las editan los mismos roles que editan el libro (`SUPERADMIN` a `RECTOR`, en su jurisdicción). Un libro está completo cuando ninguna página tiene lugares vacíos. Se cuenta por página, no por número de partida: el folio «89A» es de la página 89, las anuladas ocupan su lugar y las de más en una página no tapan los huecos de otra. La regla vive en `apps/sacramentos/domain/ocupacion_libro.py`, que también propone otra capacidad según los registros; nunca se aplica sola.
- **Dashboard:** solo el personal que trabaja en una capilla; `SACERDOTE` y `FELIGRES` no tienen dashboard (`/api/sacramentos/estadisticas/` les responde 403) y no se les puede asignar capilla.

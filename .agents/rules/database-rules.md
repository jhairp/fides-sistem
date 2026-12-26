---
name: Database Modeling and Soft Delete Standards
description: Reglas estrictas de base de datos, modelado ORM en Django, convenciones de claves primarias, integridad referencial y tabla oficial de estados para FidesSystem.
trigger: always_on
---

# Reglas de Base de Datos y Modelado (FidesSystem)

Aplica al diseñar, crear o modificar modelos de base de datos (`models.py`) y migraciones en Django. Cubre nombres de tablas, claves primarias, integridad referencial (CASCADE), bajas lógicas y auditoría.

---

## 1. Convenciones de Nomenclatura (`db_table`)

- **Nombres de Clases:** Toda clase de modelo en Django debe terminar con el sufijo `Model` (ej. `CapillaModel`, `PartidaBautismoModel`), a excepción del modelo de usuario `User`.
- **Nombres de Tablas (`db_table`):** Prohibido dejar que Django genere nombres por defecto (`app_modelo`). Siempre se debe definir la clase `Meta` y el atributo `db_table`.
- **Formato Obligatorio:** En español, en minúsculas, en plural y en formato `snake_case`.
  ```python
  class PartidaBautismoModel(models.Model):
      # ...
      class Meta:
          db_table = 'partidas_bautismo'
          verbose_name = 'Partida de Bautismo'
          verbose_name_plural = 'Partidas de Bautismo'
  ```

---

## 2. Claves Primarias Seguras (UUIDs) y Excepciones

- **Regla General:** Todo modelo nuevo de negocio debe usar `UUIDField` como clave primaria para evitar la enumeración maliciosa de identificadores y preparar el sistema para escalabilidad:
  ```python
  import uuid
  from django.db import models

  id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
  ```
- **Excepciones Permanentes Confirmadas:**
  - `User` (`backend/apps/authentication/models.py`): Hereda la clave primaria numérica entera de `AbstractUser` de Django.
  - `RolModel` (`backend/apps/roles/models.py`): Utiliza `AutoField(primary_key=True)`.
  > [!NOTE]
  > Ambos modelos son **excepciones permanentes** con ID numérico. **NO deben migrarse a UUID** sin la aprobación explícita del desarrollador.

---

## 3. Integridad Referencial y Regla de CASCADE

- **Prohibición General:** Está **TERMINANTEMENTE PROHIBIDO** el uso de `on_delete=models.CASCADE` en relaciones de negocio ordinarias.
- **Alternativas Obligatorias:**
  - `models.RESTRICT` o `models.PROTECT`: Para proteger registros padre con dependencias (ej. no borrar un Libro si contiene Partidas).
  - `models.SET_NULL`: (con `null=True, blank=True`) Si el registro dependiente puede conservarse huérfano (ej. si se inactiva el sacerdote celebrante).
- **Única Excepción Técnica Permitida:**
  - Se permite `on_delete=models.CASCADE` **exclusivamente** en el `OneToOneField` que implementa la herencia multi-tabla en el núcleo sacramental de Django:
    ```python
    # Permitido ÚNICAMENTE en la delegación de herencia multi-tabla:
    class PartidaBautismoModel(models.Model):
        partida = models.OneToOneField(PartidaBaseModel, primary_key=True, on_delete=models.CASCADE, related_name='bautismo')
    ```
- **Auditoría Inmutable:** La tabla `auditoria_partidas` jamás debe borrarse en cascada ni perder registros bajo ninguna circunstancia.

---

## 4. Cero Borrado Físico y Tabla Oficial de Estados

Está estrictamente prohibido ejecutar SQL `DELETE` o permitir peticiones HTTP `DELETE` destructivas sobre datos de negocio. En su lugar:
1. El método `destroy()` de los ViewSets debe realizar una **Baja Lógica** modificando el campo de estado correspondiente.
2. Si el modelo no posee campo de estado, `destroy()` debe retornar **HTTP 405 Method Not Allowed**.

### Tabla Oficial de Estados por Modelo:

| Modelo | Campo de Estado | Tipo | Valores Válidos | Género / Forma | Comportamiento en `destroy()` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`ParroquiaModel`** | `estado` | `CharField(20)` | `'ACTIVA'`, `'INACTIVA'` | **Femenino** | Baja lógica: `estado = 'INACTIVA'` |
| **`CapillaModel`** | `estado` | `CharField(20)` | `'ACTIVA'`, `'INACTIVA'` | **Femenino** | Baja lógica: `estado = 'INACTIVA'` |
| **`CapillaFotoModel`** | `estado` | `CharField(20)` | `'ACTIVA'`, `'INACTIVA'` | **Femenino** | Baja lógica: `estado = 'INACTIVA'` (`DELETE /capillas/{id}/fotos/{foto_id}/`; deja de mostrarse) |
| **`LibroSacramentalModel`** | `estado` | `CharField(20)` | `'ABIERTO'`, `'CERRADO'`, `'ARCHIVADO'` | **Masculino** | Archivo: `estado = 'ARCHIVADO'` |
| **`PartidaBaseModel`** | `estado_partida` | `CharField(20)` | `'ACTIVA'`, `'RECTIFICADA'`, `'ANULADA'` | **Femenino** | Anulación: `estado_partida = 'ANULADA'` |
| **`PartidaBautismoModel`** | `partida.estado_partida` | Vía `PartidaBase` | `'ACTIVA'`, `'RECTIFICADA'`, `'ANULADA'` | **Femenino** | Anulación: `partida.estado_partida = 'ANULADA'` |
| **`PartidaMatrimonioModel`** | `partida.estado_partida` | Vía `PartidaBase` | `'ACTIVA'`, `'RECTIFICADA'`, `'ANULADA'` | **Femenino** | Anulación: `partida.estado_partida = 'ANULADA'` |
| **`User`** | `is_active` | `BooleanField` | `True`, `False` | **Booleano** | Baja lógica: `is_active = False` |
| **`PersonaModel`** | `estado` | `CharField(20)` | `'ACTIVO'`, `'INACTIVO'`, `'FALLECIDO'` | **Masculino** | Baja lógica: `estado = 'INACTIVO'` (solo roles de gobierno). En un sacerdote, el estado se cambia en el módulo Sacerdotes y no lo quita de los registros |
| **`SacerdoteParroquiaModel`** | `estado` | `CharField(20)` | `'ACTIVO'`, `'INACTIVO'` | **Masculino** | Baja lógica: `estado = 'INACTIVO'` (deja de ofrecerse; las partidas y eventos lo conservan) |
| **`NotaMarginalModel`** | *(Sin campo)* | - | No aplica | - | Retorna `HTTP 405 Method Not Allowed` |
| **`AuditoriaPartidaModel`** | *(Sin campo)* | - | Registro histórico inmutable | - | Retorna `HTTP 405 Method Not Allowed` |
| **`AuditoriaCambioModel`** | *(Sin campo)* | - | Registro histórico inmutable | - | Solo lectura: sin `DELETE` |
| **`RolModel`** | *(Sin campo)* | - | No aplica | - | Retorna `HTTP 405 Method Not Allowed` |
| **`TipoEventoModel`** | `estado` | `CharField(20)` | `'ACTIVO'`, `'INACTIVO'` | **Masculino** | Baja lógica: `estado = 'INACTIVO'` (deja de ofrecerse; los eventos se conservan) |
| **`TipoEventoCapillaModel`** | `estado` | `CharField(20)` | `'ACTIVO'`, `'INACTIVO'` | **Masculino** | Baja lógica: `estado = 'INACTIVO'` (la capilla deja de ofrecer el tipo) |
| **`HorarioAtencionModel`** | `estado` | `CharField(20)` | `'ACTIVO'`, `'INACTIVO'` | **Masculino** | Baja lógica: `estado = 'INACTIVO'` |
| **`HorarioMisaModel`** | `estado` | `CharField(20)` | `'ACTIVO'`, `'INACTIVO'` | **Masculino** | Baja lógica: `estado = 'INACTIVO'` |
| **`BloqueoCalendarioModel`** | `estado` | `CharField(20)` | `'ACTIVO'`, `'ANULADO'` | **Masculino** | Anulación: `estado = 'ANULADO'` |
| **`ReservaEventoModel`** | `estado` | `CharField(20)` | `'SOLICITADA'`, `'PAGO_PARCIAL'`, `'PAGADA'`, `'CANCELADA'` | **Femenino** | Cancelación: `estado = 'CANCELADA'` (solo sin pagos válidos; el estado se deriva de los pagos) |
| **`IntercambioEventoModel`** | `estado` | `CharField(20)` | `'PENDIENTE'`, `'ACEPTADO'`, `'RECHAZADO'`, `'RETIRADO'` | **Masculino** | Sin `DELETE` (HTTP 405): se retira (`POST /intercambios/{id}/retirar/`) |
| **`EventoVistoModel`** | *(Sin campo)* | - | No aplica | - | Sin `DELETE`: solo registra que el sacerdote vio el aviso del evento |
| **`CuentaContableModel`** | `estado` | `CharField(20)` | `'ACTIVA'`, `'INACTIVA'` | **Femenino** | Baja lógica: `estado = 'INACTIVA'` (plan de cuentas; código único) |
| **`MovimientoContableModel`** | `estado` | `CharField(10)` | `'VALIDO'`, `'ANULADO'` | **Masculino** | Anulación con motivo (`DELETE` con `motivo`); los de origen `RESERVA` se anulan anulando el pago |
| **`CierreMensualModel`** | `estado` | `CharField(10)` | `'CERRADO'`, `'REABIERTO'` | **Masculino** | Sin `DELETE`: reabrir es una acción (`POST /cierres/reabrir/`) |
| **`PagoReservaModel`** | `estado` | `CharField(10)` | `'VALIDO'`, `'ANULADO'` | **Masculino** | Sin `DELETE`: anulación con motivo (`POST /pagos/{id}/anular/`) |

> [!NOTE]
> `PersonaModel.estado` se agregó en la migración `sacramentos.0004_personamodel_estado` (Fase 1.3).
> `TipoEventoModel` (`tipos_evento`) y `TipoEventoCapillaModel` (`tipos_evento_capilla`, único por capilla + tipo, con el precio en Bs) se agregaron en `liturgia.0002`–`0004`; `EventoLiturgicoModel.tipo_evento_capilla` reemplaza al antiguo campo `tipo`.

---

## 5. Clase Base Abstracta (`BaseModel`)

Para evitar duplicación de código en modelos futuros, los nuevos modelos deberán heredar de una clase base común alojada en `backend/apps/common/models.py`:

```python
# backend/apps/common/models.py
import uuid
from django.db import models


class BaseModel(models.Model):
    """
    Clase base abstracta para todos los modelos de negocio nuevos en FidesSystem.
    Inyecta UUID seguro y marcas de tiempo automáticas.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, help_text="Fecha y hora de creación del registro")
    updated_at = models.DateTimeField(auto_now=True, help_text="Fecha y hora de última modificación")

    class Meta:
        abstract = True
```
*(Nota: la clase se denomina `BaseModel` para no generar colisiones de concepto con `AuditoriaPartidaModel`).*

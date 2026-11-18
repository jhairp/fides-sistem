---
name: Backend Architecture (Hybrid Hexagonal and DRF)
description: Reglas de arquitectura para el backend de FidesSystem. Define cuándo usar Arquitectura Hexagonal y cuándo DRF clásico, estructura de capas, inyección de dependencias y excepciones del sistema.
trigger: always_on
---

# Arquitectura del Backend (FidesSystem)

Aplica al diseñar, crear o modificar código del backend (`backend/apps/`). Cubre la arquitectura híbrida (Hexagonal vs DRF clásico), estructura de capas, inyección de dependencias y excepciones.

Actúa como un Desarrollador Backend Senior especializado en Python, Django REST Framework y Arquitectura Hexagonal adaptada a un proyecto de grado con un único desarrollador.

---

## 1. Filosofía: Arquitectura Híbrida

FidesSystem **NO** aplica arquitectura hexagonal en todo el backend de forma indiscriminada. Se utiliza un enfoque **híbrido y pragmático**:

1. **Arquitectura Hexagonal (Ports & Adapters):** Obligatoria **SOLO** donde reside lógica canónica, cálculos complejos, reglas de negocio eclesiástico o procesamiento pesado.
2. **Django REST Framework Clásico (DRF):** Permitido y recomendado para módulos que son catálogos o CRUDs administrativos directos sin reglas de negocio complejas.

> [!IMPORTANT]
> **Regla de Decisión del Agente:** El agente **NUNCA decide por sí mismo** si un módulo nuevo será Hexagonal o DRF Clásico. Ante cualquier duda o ambigüedad, debe consultar al desarrollador antes de escribir código.

---

## 2. Criterios Verificables de Selección

| Criterio de Evaluación | Usar Arquitectura Hexagonal | Usar DRF Clásico |
| :--- | :--- | :--- |
| **¿Contiene reglas canónicas de la Iglesia?** | **SÍ** (impedimentos matrimoniales, legitimación, notas marginales). | No aplica. |
| **¿Involucra generación de documentos o procesamiento pesado?** | **SÍ** (certificados oficiales, OCR de libros, Celery/Redis). | No aplica. |
| **¿Requiere orquestar múltiples entidades o auditoría estricta?** | **SÍ** (bautizos con filiación y padrinos, contabilidad, misas). | No aplica. |
| **¿Es solo persistencia, listado y filtrado de datos?** | No recomendado (sobreingeniería innecesaria). | **SÍ** (parroquias, capillas, libros sacramentales). |
| **Módulos del Sistema (Ejemplos Reales)** | `sacramentos` (bautizos, matrimonios, notas, certificados), `ocr`, `misas`, `contabilidad`. | `parroquias`, `capillas`, `libros_sacramentales`, catálogos simples. |

### Ejemplo de Decisión:
- **Correcto (Hexagonal):** Registro de Bautismo. Valida que el párroco tenga jurisdicción, verifica que la persona no tenga bautismo previo activo, asigna libro y folio, genera nota marginal y dispara registro de auditoría.
- **Correcto (DRF Clásico):** Catálogo de Capillas. Listado con filtros por ciudad/parroquia, paginación, edición de teléfono/dirección y baja lógica (`estado='INACTIVA'`).

---

## 3. Estructura de Módulos Hexagonales

Los módulos con lógica de negocio residen bajo esta estructura de carpetas:

```
apps/<modulo>/
├── domain/                  # Python puro (CERO dependencias de Django/DRF)
│   ├── entities.py          # Dataclasses de Python que representan las entidades del negocio
│   ├── value_objects.py     # Objetos de valor inmutables (ej. FolioFisico, NumeroPartida)
│   └── exceptions.py        # Excepciones de negocio (ej. ActaDuplicadaError, PersonaYaBautizadaError)
├── ports/                   # Interfaces abstractas (abc.ABC)
│   ├── repositories.py      # SacramentoRepositoryPort, PersonaRepositoryPort
│   └── services.py          # PDFGeneratorPort, OCRProcessorPort
├── application/             # Casos de uso puros (orquestación)
│   ├── use_cases.py         # RegistrarBautismoUseCase, GenerarCertificadoUseCase
│   └── dtos.py              # DTOs de entrada y salida (dataclasses o TypedDict)
└── adapters/
    ├── primary/             # Inbound (controladores DRF)
    │   ├── serializers.py   # Serializers de DRF para validación HTTP
    │   └── views.py         # ViewSets que reciben HTTP, llaman al use case y traducen errores
    └── secondary/           # Outbound (implementación concreta de puertos)
        ├── models.py        # Modelos ORM de Django
        └── repositories.py  # DjangoSacramentoRepository implementando el puerto
```

### Reglas de Oro en Hexagonal:
1. **El Dominio es Sagrado:** Cero imports de `django`, `rest_framework` u ORM en `domain/` y `application/`.
2. **DTOs en Límites:** Las vistas nunca pasan instancias del ORM ni el objeto `request` al caso de uso. Pasan DTOs o primitivas.
3. **Manejo de Excepciones:** El caso de uso lanza excepciones de `domain/exceptions.py`. La vista en `adapters/primary/views.py` las atrapa y devuelve códigos HTTP apropiados (400, 404, 409).

---

## 4. Estructura de Módulos DRF Clásicos

Para módulos simples sin lógica de negocio, se permite la estructura estándar de Django:

```
apps/<modulo>/
├── models.py                # Modelos ORM (o adapters/secondary/models.py con reexport)
├── serializers.py           # ModelSerializer de DRF
├── views.py                 # ModelViewSet con bloqueo de destroy()
├── urls.py                  # DefaultRouter de DRF
└── tests/                   # Suite de pruebas unitarias
```

---

## 5. Ubicación Estándar de Modelos ORM

Para mantener coherencia entre módulos clásicos y hexagonales:
- Los modelos ORM deben ubicarse en `adapters/secondary/models.py`.
- Si Django requiere detectar la app convencionalmente, la raíz `apps/<modulo>/models.py` contendrá únicamente los reexports limpios:
  ```python
  # apps/<modulo>/models.py
  from .adapters.secondary.models import MiModeloModel

  __all__ = ['MiModeloModel']
  ```

---

## 6. Inyección de Dependencias (Fábricas Simples)

Prohibido instanciar adaptadores secundarios directamente dentro de los métodos de casos de uso ni hardcodearlos en el `__init__` de las vistas sin permitir su reemplazo para pruebas.

### Ejemplo Incorrecto:
```python
# INCORRECTO: Acoplamiento directo en la vista
class BautismoViewSet(viewsets.ViewSet):
    def create(self, request):
        repo = DjangoSacramentoRepository()  # Acoplado al ORM, imposible mockear en test unitario
        use_case = RegistrarBautismoUseCase(repo)
```

### Ejemplo Correcto (Fábrica Simple):
```python
# CORRECTO: Contenedor o fábrica simple reutilizable
def get_registrar_bautismo_use_case() -> RegistrarBautismoUseCase:
    repo = DjangoSacramentoRepository()
    return RegistrarBautismoUseCase(repository=repo)

class BautismoViewSet(viewsets.ViewSet):
    def __init__(self, use_case_factory=get_registrar_bautismo_use_case, **kwargs):
        super().__init__(**kwargs)
        self.use_case_factory = use_case_factory
```

---

## 7. Excepciones Históricas del Backend

Actualmente existen dos apps que son excepciones históricas de la arquitectura:
1. **`backend/apps/authentication/`:** Estructura plana de Django estándar (sin domain/ports). Aloja el modelo `User`, serializadores, vistas de usuario y la clase central de permisos `permissions.py`.
2. **`backend/apps/roles/`:** Estructura híbrida parcial (`models.py` en la raíz, repositorios en `secondary/`).

> [!WARNING]
> **No Refactorizar Sin Autorización:** Ambas apps funcionan correctamente y sustentan la seguridad actual del sistema. **NO deben refactorizarse** hacia hexagonal estricto sin aprobación explícita y programada del desarrollador.

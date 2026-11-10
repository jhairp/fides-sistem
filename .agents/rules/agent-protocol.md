---
name: Agent Operating Protocol
description: Protocolo de trabajo obligatorio para Antigravity y agentes de IA en FidesSystem. Lectura previa de reglas, orden de capas, verificación y reporte.
trigger: always_on
---

# Protocolo Operativo del Agente (FidesSystem)

Aplica a Antigravity y a cualquier agente de IA que opere en el repositorio FidesSystem. Define el protocolo obligatorio de trabajo antes, durante y después de modificar código o documentación.

---

## 1. Antes de Escribir Código: Preparación

1. **Lectura de Reglas Pertinentes:**
   Antes de tocar cualquier archivo, el agente debe leer las reglas relevantes en `.agents/rules/` correspondientes a la tarea (arquitectura, base de datos, frontend, permisos o seguridad).
2. **Cero Invención de Dependencias:**
   - **PROHIBIDO** agregar paquetes a `backend/requirements.txt` o `frontend/package.json` sin consultar y recibir aprobación del desarrollador.
   - Usar estrictamente las herramientas ya instaladas en el sistema (Django, DRF, SimpleJWT, Tailwind, Lucide, Framer Motion).
3. **Consulta ante Acciones Destructivas o Ambiguas:**
   Si la tarea implica borrar archivos, modificar esquemas de base de datos existentes, ejecutar migraciones irreversibles o si los requisitos son ambiguos, el agente **debe detenerse y pedir confirmación**.

---

## 2. Durante el Desarrollo: Orden Estricto de Capas

Al implementar una nueva funcionalidad, el agente debe construir de adentro hacia afuera, respetando este orden de capas:

```
1. DOMINIO      -> Entidades puras y reglas canónicas (domain/)
2. PUERTOS      -> Interfaces abstractas (ports/)
3. CASOS DE USO -> Orquestación de negocio (application/)
4. ADAPTADORES  -> Repositorios ORM y Modelos (adapters/secondary/)
5. VISTAS / UI  -> Controladores DRF (adapters/primary/) y componentes React (features/)
```
*(Para módulos CRUD directos autorizados, el orden es: Modelo ORM -> Serializer -> ViewSet -> Feature React).*

---

## 3. Al Finalizar: Protocolo de Verificación Obligatorio

El agente no puede dar por terminada una tarea sin ejecutar y verificar:

1. **Chequeo de Integridad Django:**
   ```bash
   python backend/manage.py check
   ```
   Debe arrojar `System check identified no issues (0 silenced)`.
2. **Suite de Pruebas Automatizadas:**
   Ejecutar las pruebas unitarias del módulo afectado. Todas deben pasar exitosamente.
3. **Revisión de Git:**
   Verificar con `git status` que no hayan quedado archivos temporales o basura generados durante la sesión.

---

## 4. Estilo de Cierre y Reporte

Al responder al desarrollador tras completar una tarea, el agente debe estructurar su entrega indicando:
- **Qué se hizo:** Lista concisa de archivos tocados y cambios realizados.
- **Reglas aplicadas:** Enumeración explícita de las reglas de `.agents/rules/` que gobernaron la implementación.
- **Comandos de verificación:** Comandos ejecutados y sus resultados exactos.
- **Decisiones o pasos pendientes:** Advertencias claras de qué requiere la intervención del desarrollador.

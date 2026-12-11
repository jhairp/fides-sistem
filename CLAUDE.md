# FidesSystem

Sistema de gestión parroquial (proyecto de grado, un solo desarrollador) que se usará en una parroquia real con datos personales de feligreses.

- **Frontend:** React + TypeScript + Vite en `frontend/` (Clean Feature Architecture, no hexagonal).
- **Backend:** Django + DRF + PostgreSQL con JWT en `backend/` (arquitectura híbrida: hexagonal donde hay lógica de negocio, DRF clásico en CRUD simples).
- **Contexto:** parroquia sede Santísima Trinidad; los libros históricos pertenecen al Santuario Jesús del Gran Poder (capilla, no sede).
- **Fuentes de verdad:** `.agents/rules/*.md`, `.agents/skills/*/SKILL.md` y `docs/auditoria/` (INFORME.md, TABLA_HALLAZGOS.md, CAMBIOS_REGLAS.md). Si una regla contradice el código, no decidir: reportar y preguntar.
- **Prohibido** abrir, leer o imprimir `backend/legacy_exports/` y archivos `*.mdb`.

## Comandos de verificación

Desde la raíz del repositorio (Windows, entorno virtual en `venv/`):

```powershell
venv\Scripts\python.exe backend\manage.py check
```

```powershell
cd backend; ..\venv\Scripts\python.exe manage.py test apps.<app>
```

```powershell
cd frontend; npm run build
```

```powershell
cd frontend; npm run lint
```

Las pruebas usan solo la base temporal de tests; nunca la base de desarrollo.

## Skills

El original está en `.agents/skills/`; `.claude/skills/` es una copia para que Claude Code las descubra. Tras editar el original, sincronizar desde la raíz:

```powershell
Copy-Item -Recurse -Force .agents\skills\* .claude\skills\
```

## Reglas (se cargan siempre)

@.agents/rules/agent-protocol.md
@.agents/rules/git-workflow.md
@.agents/rules/backend-architecture.md
@.agents/rules/database-rules.md
@.agents/rules/api-and-testing.md
@.agents/rules/role-permissions.md
@.agents/rules/security-and-data.md
@.agents/rules/legacy-data.md
@.agents/rules/frontend-architecture.md
@.agents/rules/ui-components.md

---
name: Git Workflow and Branching Strategy
description: Flujo de trabajo Git simplificado para un solo desarrollador en FidesSystem. Estrategia de ramas, commits atómicos, mensajes claros y protección del historial.
trigger: always_on
---

# Flujo de Trabajo en Git (FidesSystem)

Aplica a todas las operaciones con Git en el repositorio FidesSystem. Cubre estrategia de ramas, mensajes de commit, prohibiciones de reescritura de historial y flujo de trabajo para un solo desarrollador.

---

## 1. Principio: Simplicidad y Cero Riesgo

El proyecto cuenta con un único desarrollador con nivel básico de Git. El flujo de trabajo debe ser **directo, seguro y libre de operaciones complejas** que pongan en riesgo el historial o confundan el árbol de ramas.

---

## 2. Estrategia de Ramas

1. **La rama `main` es intocable directamente:**
   - **PROHIBIDO** commitear o trabajar directamente sobre `main`.
2. **Una rama por tarea o hallazgo:**
   - Cada corrección o nueva funcionalidad debe crearse en una rama dedicada partiendo de `develop` o la rama base indicada por el desarrollador.
   - **Nomenclatura Estandarizada:**
     - Corrección de errores/seguridad: `fix/<identificador>` (ej. `fix/etapa1-seguridad`, `fix/login`)
     - Nuevas funcionalidades: `feat/<nombre>` (ej. `feat/misas`, `feat/contabilidad`)
     - Pruebas o refactor: `test/<modulo>`, `refactor/<modulo>`
3. **Cero Merge a `main` sin Aprobación:**
   - El agente nunca ejecuta `git merge` hacia `main` ni `git push` sin la instrucción explícita del desarrollador.

---

## 3. Commits Atómicos y Claros

- **Un commit por cambio lógico:** No acumular cambios no relacionados en un solo commit gigantesco.
- **Formato Conventional Commits:**
  ```
  <tipo>(<alcance>): <descripción concisa y en imperativo>
  ```
  **Ejemplos Reales:**
  - `fix(SEC-02): validar rol del solicitante al crear usuarios y restringir UserViewSet`
  - `fix(SEC-05): bloquear borrado fisico con 405 y convertir a baja logica donde existe estado`
  - `feat(sacramentos): agregar soporte para notas marginales de matrimonio`
  - `test(SEC-06/07): aislar pruebas del archivo .env local`

---

## 4. Prohibiciones Estrictas de Integridad de Historial

Para evitar la pérdida accidental de código o divergencias irrecuperables en el repositorio local y remoto:

- **PROHIBIDO `git push --force` o `git push -f`:** Jamás forzar el envío sobre ninguna rama.
- **PROHIBIDO reescribir historial compartido:** No usar `git rebase -i`, `git reset --hard` sobre commits compartidos, `git filter-repo` o `BFG` sin que el desarrollador lo haya solicitado y coordinado.
- **Mantener cambios limpios:** Verificar el estado del árbol con `git status` antes y después de cada commit para no dejar archivos residuales sin rastrear.

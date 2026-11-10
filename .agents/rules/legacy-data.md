---
name: Legacy Data Migration and Historical Records
description: Normas obligatorias para el manejo de datos eclesiásticos legados, restricciones del script de migración Access y asignación de capilla territorial.
trigger: always_on
---

# Gestión de Datos Históricos y Migración Access (FidesSystem)

Aplica a cualquier tarea que interactúe con el script de migración, la base de datos Access histórica o exportaciones legadas. Cubre pre-requisitos de migración, asignación de capilla y problemas conocidos.

---

## 1. Restricción Operativa Absoluta

Está **TERMINANTEMENTE PROHIBIDO** ejecutar el script de migración:
```bash
python backend/scripts/migrate_access_to_fides.py
```
sin cumplir previamente con los siguientes tres requisitos indispensables:

1. **Autorización Explícita:** El desarrollador debe solicitar y confirmar expresamente la ejecución del script.
2. **Respaldo Completo de PostgreSQL:** Debe realizarse y verificarse un dump completo de la base de datos PostgreSQL (`pg_dump` o snapshot) antes de iniciar cualquier proceso de carga.
3. **Parametrización de Capilla Destino:** El script debe estar configurado para asignar los registros a la capilla correspondiente (**Santuario Jesús del Gran Poder**), nunca de forma arbitraria o forzada a la sede principal.

---

## 2. Contexto Territorial de los Datos Históricos

- **Origen de los Datos:** Los más de 22,800 registros sacramentales históricos del archivo Access pertenecen al **Santuario Jesús del Gran Poder**.
- **Sede Parroquial:** La sede principal del sistema administrativo actual es la **Parroquia Santísima Trinidad**.
- **Asignación Obligatoria:** Durante la migración, los libros y actas importados deben vincularse a la instancia de `CapillaModel` correspondiente al Santuario Jesús del Gran Poder para preservar la veracidad jurídica y canónica de las partidas.

---

## 3. Defectos Técnicos Conocidos del Script (`migrate_access_to_fides.py`)

Cualquier trabajo futuro sobre este script debe considerar y corregir los siguientes problemas ya identificados en la auditoría técnica (`DAT-06`):

1. **Pérdida del Apellido Materno:**
   - La función actual `split_person_name` asigna el último token del nombre como apellido paterno y deja el apellido materno en `None`.
   - *Impacto:* En nombres hispanos tradicionales ("JUAN CARLOS MAMANI QUISPE"), el sistema pierde sistemáticamente el apellido materno.
   - *Corrección Requerida:* Implementar una heurística adecuada de separación de nombres bolivianos que soporte preposiciones ("DE", "DEL", "DE LA") y preserve ambos apellidos.
2. **Asignación Forzada a una Única Capilla:**
   - El script hardcodea o fuerza todos los registros históricos a una sola capilla preseleccionada.
   - *Corrección Requerida:* Parametrizar la capilla por argumento de línea de comandos o mapearla dinámicamente según la serie histórica del libro sacramental.

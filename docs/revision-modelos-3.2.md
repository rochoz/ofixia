# Revisión guiada del modelo — Tarea 3.2

- **Tarea:** 3.2 Revisión guiada del modelo (Roadmap MVP v3.0, etapa 3).
- **Responsable de esta revisión:** Ezequiel Prestes (entregable de las seis entidades en esta ronda, acordado para el contraste completo).
- **Acompañante:** Santiago Gimenez (infraestructura y migraciones).
- **Fecha de ejecución:** sábado 13/12/2026.
- **Dependencias:** 2.6 (modelos SQLAlchemy) y 2.9 (issues); ambas integradas en `main`.
- **Entregable:** contrastar entidades con SRS §2.2 y el modelo existente; registrar diferencias por entidad.

## 1. Fuentes consultadas

1. **SRS** `SRS_Grupo1_Ofixia (1).pdf`: §2.1 (roles), §2.2 (entidades principales y relaciones) y §4 (RF-02, RF-04, RF-05, RF-06, RF-09). El texto de §2.2 se extrajo y contrastó directamente del PDF.
2. **`AGENTS.md`**: jerarquía documental, reglas de modelo y permisos.
3. **Guía `docs/tasks/etapa-2/2.6-modelos-sqlalchemy.md`**: matriz de mapping y clasificación de decisiones (CONFIRMADA POR SRS / decisión de diseño / decisión técnica aprobada).
4. **`docs/contratos-modulos.md`** y **`docs/tasks/etapa-2/der-conceptual-ofixia-notas.md`**: relaciones acordadas y ambigüedades pendientes.
5. **Estado real del repositorio**: `app/models/` (seis clases), `app/models/__init__.py`, `alembic/versions/20261212_01_initial_schema_and_seed.py` y `Base.metadata`.

## 2. Método

Por cada entidad: atributos listados en SRS §2.2 → columna/atributo implementado en el modelo → presencia en la migración inicial. Cada restricción se clasifica según la guía 2.6. La revisión **no amplía requisitos ni modifica el modelo**; toda diferencia se registra para escalación.

## 3. Contraste por entidad

### 3.1 Usuario

| Atributo SRS §2.2 | Modelo (`app/models/usuario.py`) | Migración | Estado |
|---|---|---|---|
| `email` (único) | `email` String NOT NULL UNIQUE | `UniqueConstraint("email")` | Coincide |
| `password_hash` | `password_hash` String NOT NULL | `nullable=False` | Coincide |
| `rol` | `rol` String NOT NULL | `nullable=False` | Coincide |
| `activo` | `activo` Boolean NOT NULL | `nullable=False` | Coincide |

Relaciones: SRS indica PerfilProfesional (1:1) y Solicitud (1:N como cliente). El modelo declara `perfil_profesional` (`uselist=False`, opcional) y `solicitudes`; la FK obligatoria y única vive en PerfilProfesional, respetando la participación 0..1 del lado Usuario acordada en `contratos-modulos.md`.

**Sin diferencias con el SRS.**

### 3.2 PerfilProfesional

| Atributo SRS §2.2 | Modelo (`app/models/perfil_profesional.py`) | Migración | Estado |
|---|---|---|---|
| `nombre` | `nombre` String NOT NULL | `nullable=False` | Coincide |
| `presentacion` | nullable | `nullable=True` | Coincide |
| `localidad` | nullable | `nullable=True` | Coincide |
| `telefono` | nullable | `nullable=True` | Coincide |

Relaciones: Usuario (1:1) → `usuario_id` FK NOT NULL UNIQUE a `usuarios.id_usuario`; Servicio (1:N) → relación `servicios` recíproca con `back_populates`. FK única y obligatoria = estructura DER/acordada; sin participación mínima impuesta desde el modelo.

**Sin diferencias con el SRS.**

### 3.3 Categoria

| Atributo SRS §2.2 | Modelo (`app/models/categoria.py`) | Migración | Estado |
|---|---|---|---|
| `nombre` (único) | `nombre` String NOT NULL UNIQUE | `UniqueConstraint("nombre")` | Coincide |
| `activa` | `activa` Boolean NOT NULL | `nullable=False` | Coincide |

Relación: Servicio (1:N) → relación `servicios` recíproca. RF-02 (administrador crea/edita/desactiva categorías) no exige restricciones adicionales a nivel de modelo.

**Sin diferencias con el SRS.**

### 3.4 Servicio

| Atributo SRS §2.2 | Modelo (`app/models/servicio.py`) | Migración | Estado |
|---|---|---|---|
| `titulo` | NOT NULL | `nullable=False` | Coincide |
| `descripcion` | NOT NULL | `nullable=False` | Coincide |
| `condiciones` | nullable | `nullable=True` | Coincide |
| `activo` | NOT NULL | `nullable=False` | Coincide |

Relaciones: PerfilProfesional (N:1) → `perfil_id` FK NOT NULL a `perfiles_profesionales.id_perfil`; Categoria (N:1) → `categoria_id` FK NOT NULL a `categorias.id_categoria`; Solicitud (1:N) → relación `solicitudes` recíproca. RF-04 exige que cada servicio esté en una categoría: lo cubre `categoria_id NOT NULL`. RF-06 (presupuesto sobre servicio activo) es regla de negocio de la capa de servicios/routers, no una restricción de modelo; no se agregó CHECK ni default por iniciativa propia.

**Sin diferencias con el SRS.**

### 3.5 Solicitud

| Atributo SRS §2.2 | Modelo (`app/models/solicitud.py`) | Migración | Estado |
|---|---|---|---|
| `cliente_id` | FK NOT NULL a `usuarios.id_usuario` | FK + `nullable=False` | Coincide |
| `servicio_id` | FK NOT NULL a `servicios.id_servicio` | FK + `nullable=False` | Coincide |
| `mensaje` | NOT NULL | `nullable=False` | Coincide |
| `monto_presupuesto` | nullable (RF-06/RF-07) | `Numeric(12, 2)` nullable | Coincide |
| `fecha_reunion` | nullable (RF-07) | `DateTime(timezone=True)` nullable | Coincide |
| `estado` (`pendiente`, `presupuestada`, `aceptada`, `rechazada`, `finalizada`) | String NOT NULL, sin CHECK | `nullable=False`, sin CHECK | Valores coinciden; ver observación O-2 |

Relaciones: Usuario (N:1) → `cliente`; Servicio (N:1) → `servicio`; Valoracion (1:0..1) → relación `valoracion` (`uselist=False`) más UNIQUE en `valoraciones.solicitud_id`.

**Sin diferencias con el SRS.**

### 3.6 Valoracion

| Atributo SRS §2.2 | Modelo (`app/models/valoracion.py`) | Migración | Estado |
|---|---|---|---|
| `puntaje` (1 a 5) | Integer NOT NULL + CHECK 1..5 (`ck_valoraciones_puntaje_rango`) | `CheckConstraint("puntaje >= 1 AND puntaje <= 5")` | Coincide |
| `comentario` | nullable | `nullable=True` | Coincide |
| `fecha` | NOT NULL | `DateTime(timezone=True)` NOT NULL | Coincide |

Relación: Solicitud → `solicitud_id` FK NOT NULL UNIQUE (máximo una valoración por solicitud, coherente con RF-09 y con la cardinalidad 1:0..1). RF-09 (valorar una sola vez una solicitud propia finalizada) se complementa en la capa de negocio/autorización; a nivel de modelo la unicidad por solicitud está declarada.

**Sin diferencias con el SRS.**

## 4. Relaciones globales (SRS §2.2)

| Relación SRS | Implementación | Estado |
|---|---|---|
| PerfilProfesional 1 — muchos Servicio | FK `servicios.perfil_id` + `relationship` recíproco | Coincide |
| Muchos a muchos clientes ↔ Servicios vía Solicitud | `solicitudes.cliente_id` y `solicitudes.servicio_id` | Coincide |
| Categoria 1 — muchos Servicio | FK `servicios.categoria_id` + `relationship` recíproco | Coincide |
| Usuario 1 — 0..1 PerfilProfesional | FK única/obligatoria desde Perfil; lado Usuario opcional | Coincide |
| Solicitud 1 — 0..1 Valoracion | FK única `valoraciones.solicitud_id` + `uselist=False` | Coincide |

No se detectaron entidades, atributos, claves ni relaciones faltantes ni sobrantes frente a SRS §2.2. Las seis clases heredan de la única `Base` de `app.db.base` y se registran en `app/models/__init__.py`.

## 5. Diferencias registradas

**Ninguna diferencia que exija un cambio de modelo o de migración.** El modelo y la migración `20261212_01` coinciden con SRS §2.2 en las seis entidades, y las restricciones declaradas en `Base.metadata` coinciden con las creadas por la migración (verificado en ejecución, sección 7).

## 6. Observaciones (no son diferencias con el SRS)

| # | Observación | Clasificación | Acción propuesta |
|---|---|---|---|
| O-1 | `app/models/usuario.py:28` tiene el comentario `# These attributes remain nullable until their requiredness is agreed.`, pero las cuatro columnas están declaradas NOT NULL: comentario desactualizado respecto del código. | Documentación interna incorrecta (archivo de Constanza). | Proponer el ajuste del comentario en PR y avisar a Constanza/Santiago; **no se edita sin coordinar**. |
| O-2 | `Solicitud.estado` no tiene CHECK con los cinco valores del SRS. | Decisión documentada en la guía 2.6 («No se define default ni constraint adicional para estado»), aprobada como `String` sin ENUM por infraestructura. | Sin acción; la validación de valores corresponde a la lógica de transiciones (tarea 3.9). |
| O-3 | El SRS §2.2 es textualmente ambiguo: la fila de Valoracion indica `Solicitud (1:1)` y la fila de Solicitud indica `Valoracion (1:0..1)`. | Ambigüedad de la fuente; el modelo implementa 1:0..1, coherente con `AGENTS.md` y el DER. | Registrar y, si el equipo lo considera, consultar al docente; no modificar el modelo. |
| O-4 | No existen longitudes de `String` ni defaults en el modelo. | Decisión pendiente documentada en 2.6 (no inferirlos). | Sin acción en esta tarea. |

## 7. Verificaciones ejecutadas (resultados reales)

Ejecutadas el 13/12/2026 en la rama `feature/model-review-3.2-3.3` desde el directorio del proyecto:

| Comando | Resultado |
|---|---|
| `git fetch origin` + rama nueva desde `origin/main` (`22636b8`) | OK; árbol de trabajo limpio antes de empezar. |
| `.venv\Scripts\pip.exe install -r requirements.txt` | OK (el venv no tenía `email-validator`, requisito de `requirements.txt`, y la colección de tests fallaba). |
| `.venv\Scripts\pytest.exe -q` (baseline, antes de cambios) | **53 passed**, 1 warning en 0.33s. |
| `.venv\Scripts\ruff.exe check .` | **All checks passed!** |
| `.venv\Scripts\ruff.exe format --check .` | Falla en 7 archivos **preexistentes** (`app/db/session.py`, `app/schemas/auth.py`, `tests/test_auth_schemas.py`, `tests/test_fixtures_ejemplo.py` y otros); no modificados en esta tarea. |
| Script de introspección de `Base.metadata` (imports de `app.models`) | Seis tablas registradas con las columnas, FK, UNIQUE y el CHECK `ck_valoraciones_puntaje_rango` listados en las secciones 3.1–3.6, consistentes con la migración. |

La verificación de que esas restricciones existen **en PostgreSQL** corresponde a la tarea 3.3 (pruebas de integridad) y queda registrada allí.

## 8. Preguntas de cierre

- **¿Qué parte del SRS justifica cada restricción?** `email` único (§2.2 Usuario), `nombre` único (§2.2 Categoria), `puntaje` 1–5 (§2.2 y RF-09), unicidad de valoración por solicitud (§2.2 cardinalidad 1:0..1 y RF-09), FKs y nulabilidad de identificadores/relaciones (§2.2 relaciones + decisiones de mapping 2.6). Las nulabilidades, tipos (`Numeric(12,2)`, `DateTime(timezone=True)`, `Boolean NOT NULL`) y la ausencia de CHECK en `estado` son decisiones técnicas documentadas en 2.6, no requisitos textuales del SRS.
- **¿Quedó alguna dependencia o decisión sin resolver?** Sí, heredadas de 2.6 y sin impacto en esta revisión: longitudes de `String` y defaults (O-4), confirmación de Michel sobre `Usuario.id`/`rol`/`activo` para autenticación, y la ambigüedad O-3. Ninguna bloquea las tareas 3.3 ni 3.4.

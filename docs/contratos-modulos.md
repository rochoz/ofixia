# Contratos entre módulos

Acuerdos conocidos de Roadmap v3.0 (secciones 2.5 y 7), SRS y `AGENTS.md`. No crea rutas, firmas ni reglas. Lo no acordado figura como pendiente.

## Estado real y estructura
El repositorio contiene `app/main.py`, `app/core/`, `app/db/` y paquetes `app/models/`, `app/schemas/`, `app/routers/`; los últimos son actualmente esqueleto. `app/services/` y pruebas por módulo están previstas, no existen aún. Respetar la estructura y no duplicar responsabilidades.

| Módulo | Responsabilidad y límites | Acuerdo de coordinación |
|---|---|---|
| `app/main.py` | Inicializar FastAPI e incluir routers. | Santiago mantiene esqueleto; cada autor incorpora solo su router mediante PR actualizado con `main`. |
| `app/models/` | Entidades y relaciones SQLAlchemy. | Santiago implementa, dueños revisan; cambio tras congelamiento se avisa y coordina con migración. |
| `app/schemas/` | Validar entrada y serializar salida con Pydantic; sin lógica de negocio ni hashes expuestos. | Un archivo por módulo; schemas compartidos solo los cambia su dueño vía PR. |
| `app/routers/` | HTTP, dependencias y errores; un archivo por módulo. | Dueño del módulo; no editar router ajeno sin avisar. Definir método/ruta/rol/entrada/salida/errores/propiedad con contrato. |
| `app/services/` | Lógica de negocio; función central de transiciones de Solicitud. | La validación de estado va separada de autorización y propiedad. Carpeta prevista, aún no presente. |
| `app/core/` | Configuración, seguridad y dependencias transversales. | Michel es dueño de seguridad; firmas `get_current_user` y `require_role` estables según Roadmap. |
| `app/db/`, `alembic/` | Base, sesiones y migraciones. | Santiago coordina. Una persona genera migraciones sobre `main`; revisar heads; no editar migración compartida. |
| `tests/` | Pruebas de módulo e integración. | Santiago coordina `tests/conftest.py` y fixtures compartidos; avisar antes de cambios. |

## Modelo y relaciones
El SRS define Usuario, PerfilProfesional, Categoria, Servicio, Solicitud y Valoracion. El Roadmap resume: Usuario–PerfilProfesional 1:1; PerfilProfesional–Servicio 1:N; Categoria–Servicio 1:N; Usuario cliente–Solicitud 1:N; Servicio–Solicitud 1:N; Solicitud–Valoracion 1:0..1. Confirmar atributos, claves y restricciones en sección 2.2 del SRS y modelo aprobado. No añadir campos o reglas por inferencia.

## Dependencias entre módulos
`main` agrega routers; routers usan schemas, modelos, servicios y dependencias. Schemas no importan routers; modelos no dependen de HTTP; servicios no definen endpoints. **Pendiente de confirmación:** patrón de acceso a sesión/repositorios desde servicios, nombres/prefijos de routers, firmas de servicios, respuestas y errores no fijados en contrato. Respetar lo que ya exista; no crear abstracciones nuevas sin acuerdo.

## Colaboración y cambios compartidos
Antes de tocar un archivo compartido, revisar `main` y avisar al dueño. Modelos congelados desde el 10/12 según Roadmap: cambio posterior requiere coordinación y migración. No paralelizar revisiones Alembic incompatibles. Cambios de schemas/seguridad compartidos se solicitan al dueño por PR. En conflicto de contrato, pausar integración y escalar; SRS prevalece.

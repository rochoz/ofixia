# Contratos entre módulos

Acuerdos conocidos según Roadmap MVP v3.0, SRS, `AGENTS.md` y las guías de tareas corregidas. Este documento registra coordinación entre módulos; no crea rutas, firmas, atributos ni reglas. Lo que aún no fue acordado se marca como **PENDIENTE DE DEFINICIÓN**.

## Estado real y estructura

El repositorio contiene `app/main.py`, `app/core/`, `app/db/` y los paquetes `app/models/`, `app/schemas/`, `app/routers/` y `app/services/`. Respetar la estructura real y no duplicar responsabilidades.

## Responsables y coordinación

| Módulo o ámbito | Responsable funcional | Coordinación y límites |
|---|---|---|
| Categoría y Servicio | Ezequiel | Responsable de sus módulos funcionales; las interfaces compartidas siguen sujetas a los acuerdos del equipo. |
| Usuario y PerfilProfesional | Constanza | Responsable de sus módulos funcionales; las interfaces compartidas siguen sujetas a los acuerdos del equipo. |
| Solicitud y Valoración | Magali | Responsable de sus módulos funcionales; las interfaces compartidas siguen sujetas a los acuerdos del equipo. |
| Autenticación, seguridad y autorización | Michel | Responsable del contrato y del módulo de seguridad. |
| Integración, infraestructura y coordinación transversal | Santiago Gimenez | Coordina integración y cambios compartidos, incluida la incorporación de routers en `app/main.py`. |

La responsabilidad funcional identifica quién desarrolla el módulo. La coordinación transversal de Santiago no reasigna esa responsabilidad.

| Componente | Responsabilidad y límites | Acuerdo de coordinación |
|---|---|---|
| `app/main.py` | Inicializa FastAPI e incorpora routers. | Cada responsable desarrolla y entrega su router en el archivo correspondiente. Santiago coordina la integración y la incorporación de routers en `app/main.py`. Los integrantes no deben modificar unilateralmente ese archivo. Todo cambio necesario se comunica y coordina antes de implementarlo. La integración sigue el procedimiento de ramas y PR definido para el repositorio. |
| `app/models/` | Representa entidades y relaciones SQLAlchemy persistentes. | Santiago coordina infraestructura y migraciones; los responsables funcionales revisan los cambios de sus entidades. Cambios posteriores al congelamiento se avisan y coordinan con la migración. |
| `app/schemas/` | Valida datos de entrada y salida con Pydantic; no contiene lógica de negocio ni expone hashes. | Convenciones de nombres, schemas compartidos y contratos aún no aprobados: **PENDIENTE DE DEFINICIÓN**. Los cambios compartidos se coordinan con el responsable correspondiente. |
| `app/routers/` | Gestiona HTTP, dependencias y respuestas; no concentra reglas de negocio. | Cada responsable desarrolla y entrega el router de su módulo; no editar routers ajenos sin coordinación. Método, ruta, rol, entrada, salida, errores y validación de propiedad se acuerdan antes de fijar cada contrato. |
| `app/services/` (estructura prevista) | Concentra operaciones y reglas de negocio; no define endpoints ni depende de routers. | La validación de transiciones de Solicitud se centraliza en lógica de negocio. Firmas de servicios y patrón de acceso a sesiones/repositorios: **PENDIENTE DE DEFINICIÓN**. |
| `app/core/` | Configuración, seguridad y dependencias transversales. | Michel coordina autenticación y seguridad. El contrato de seguridad de detalle es `docs/contratos-seguridad.md`; las firmas/ubicaciones solo se consideran acordadas cuando estén confirmadas allí o en el contrato del responsable. |
| `app/db/`, `alembic/` | Base de datos, sesiones y migraciones. | Santiago coordina. Una persona genera migraciones sobre la rama integrada; revisar heads y no editar una migración compartida sin coordinación. |
| `tests/` | Pruebas de módulo e integración. | Santiago coordina `tests/conftest.py` y fixtures compartidos; avisar antes de cambios. |

## Contrato implementado: servicios (RF-04, tareas 3.10 y 4.4)

Este contrato cubre la publicación, edición y desactivación de servicios.
La parte 1 (tarea 3.10) define publicación y edición de servicios propios;
la parte 2 (tarea 4.4) define la desactivación.

### `POST /servicios`

- Requiere autenticación y rol `profesional`.
- Acepta `titulo`, `descripcion`, `condiciones` y `categoria_id`.
- `titulo` y `descripcion` no pueden estar vacíos; `condiciones` puede ser
  `null`, pero no una cadena vacía o solo espacios.
- El propietario se obtiene del usuario autenticado y su perfil profesional;
  `perfil_id` no se acepta en el body. El servicio se crea activo y `activo`
  tampoco se acepta en el body.
- La categoría debe existir y estar activa. La categoría inexistente responde
  `404`; una categoría inactiva responde `409`.
- Responde `201` con la representación pública del servicio.

### `PATCH /servicios/{id}`

- Requiere autenticación y rol `profesional`.
- Solo acepta `titulo`, `descripcion`, `condiciones` y `categoria_id`; rechaza
  campos extra, incluido `activo` o `perfil_id`. El body no puede ser vacío.
- Los campos omitidos conservan su valor. `condiciones` enviado como `null`
  limpia la columna; un string no vacío lo actualiza; una cadena vacía o solo
  espacios responde `422`. Los restantes campos mantienen sus validaciones.
- El propietario se determina desde el usuario autenticado y la relación
  servicio → perfil profesional → usuario; no se toma de identificadores del
  body.
- Un servicio inexistente o ajeno responde exactamente con el mismo `404` y
  detalle (`Servicio no encontrado`), ocultando la existencia del recurso ajeno.
- Si se modifica `categoria_id`, la nueva categoría debe existir y estar
  activa (`404` si no existe, `409` si está inactiva). Si la categoría original
  se desactiva después, se pueden editar otros campos sin cambiarla.
- Responde `200` con la representación pública del servicio.

### `PATCH /servicios/{id}/desactivar`

- Requiere autenticación y rol `profesional` o `administrador`; cualquier
  otro rol responde `403`.
- No recibe body.
- Un `profesional` solo puede desactivar servicios de su propio perfil. Un
  `administrador` puede desactivar cualquier servicio. La propiedad se
  determina desde el usuario autenticado y la relación servicio → perfil
  profesional → usuario; no se toma de identificadores del body.
- Un servicio inexistente o (para un profesional) ajeno responde `404` con
  el mismo detalle (`Servicio no encontrado`), ocultando la existencia del
  recurso ajeno.
- Marca `activo = false`; no elimina la fila. Desactivar un servicio ya
  inactivo es idempotente y responde `200`.
- Responde `200` con la representación pública del servicio.

Los errores de autenticación y autorización son `401` y `403`,
respectivamente; los errores de validación del body son `422`.

## Contrato implementado: búsqueda de servicios (RF-05, tarea 4.9)

### `GET /servicios`

- Requiere autenticación; está disponible para cualquier rol autenticado
  (`cliente`, `profesional` o `administrador`).
- Acepta los siguientes parámetros de consulta, ambos opcionales:
  - `categoria_id`: entero mayor que cero. Filtra por coincidencia exacta con
    la categoría del servicio.
  - `localidad`: texto no vacío. Se recortan los espacios extremos y se compara
    sin distinguir mayúsculas/minúsculas con la localidad del perfil
    profesional.
- Si se envían ambos filtros, deben cumplirse simultáneamente (AND). Un perfil
  sin localidad no coincide cuando se aplica el filtro `localidad`.
- Devuelve únicamente servicios con `activo = true`. No aplica un filtro
  adicional por actividad de la categoría.
- Una categoría inexistente usada como filtro no produce `404`: si no hay
  coincidencias, la búsqueda responde `200` con una lista vacía.
- Responde `200` con una lista de la representación pública
  `ServicioResponse` (`id`, `categoria_id`, `titulo`, `descripcion`,
  `condiciones` y `activo`).
- Los resultados se ordenan por `id` ascendente. El endpoint no define
  parámetros de paginación y devuelve la lista completa que coincide.
- Responde `401` si falta la autenticación y `422` si `categoria_id` no es un
  entero positivo, o si `localidad` está vacía o contiene solo espacios.

## Contrato implementado: consulta de valoraciones (RF-05, tarea 4.6)

### `GET /perfiles/{perfil_id}/valoraciones`

- Requiere autenticación; está disponible para cualquier rol autenticado
  (`cliente`, `profesional` o `administrador`).
- No acepta body ni parámetros de consulta: solo el `perfil_id` de la ruta,
  que debe ser un entero. Un valor no numérico responde `422` con el formato
  estándar de FastAPI.
- Devuelve las valoraciones de las solicitudes de los servicios del perfil
  profesional pedido, ordenadas por `id` de valoración ascendente.
- Responde `200` con una lista de `ValoracionConsultaResponse`
  (`puntaje`, `comentario` y `fecha`), los tres campos fijados por el
  Roadmap §6.3. No expone `id` de valoración ni `solicitud_id`.
- Un perfil existente sin valoraciones responde `200` con una lista vacía.
- Un `perfil_id` inexistente (incluido un entero menor o igual que cero)
  responde `404` con detalle `Perfil no encontrado`.
- Responde `401` si falta la autenticación.
- La operación es de solo consulta: no exige propiedad sobre el perfil,
  porque RF-05 habilita a cualquier usuario autenticado a ver las
  valoraciones de un profesional.

El router conserva la interfaz HTTP y delega la consulta a
`app/services/valoraciones.py`.

Pendiente conocido: ningún endpoint publica todavía el `perfil_id` de un
profesional ajeno (no existe `GET /perfiles/{id}` ni ese campo en
`ServicioResponse`), por lo que el cliente no puede descubrir ese
identificador. Resolverlo afecta contratos de otros módulos y queda fuera de
esta tarea.
## Contrato implementado: edición de perfil profesional (RF-03, tarea 4.5)

La creación de perfiles (`POST /perfiles`, tarea 3.12) ya existe. Este
contrato cubre la edición del perfil propio.

### `PATCH /perfiles/{perfil_id}`

- Requiere autenticación y rol `profesional`.
- Acepta `nombre`, `presentacion`, `localidad` y `telefono`; todos opcionales
  y con `extra="forbid"`. Rechaza campos extra, incluido `usuario_id`, `id`,
  `rol` o `activo`: la edición no puede modificar identidad, pertenencia ni
  estado de cuenta.
- El body debe incluir al menos un campo; un body vacío responde `422`.
- `nombre` presente no puede ser `null` ni una cadena vacía o solo espacios
  (`422`); se recorta en los extremos. `presentacion`, `localidad` y
  `telefono` admiten `null` (limpian la columna) pero no cadenas vacías o
  solo espacios (`422`).
- Los campos omitidos conservan su valor.
- La propiedad se determina desde el usuario autenticado: `perfil_id` se
  valida contra `usuario_id` del perfil. Un perfil inexistente o ajeno
  responde exactamente con el mismo `404` y detalle (`Perfil no encontrado`),
  ocultando la existencia del recurso ajeno.
- Responde `200` con la representación pública `PerfilProfesionalResponse`
  (`id`, `nombre`, `presentacion`, `localidad` y `telefono`).

Los errores de autenticación y autorización son `401` y `403`,
respectivamente; los errores de validación del body son `422`.

## Modelo y relaciones

El SRS define Usuario, PerfilProfesional, Categoria, Servicio, Solicitud y Valoracion. Las relaciones acordadas son:

- Usuario: puede tener cero o un PerfilProfesional.
- PerfilProfesional: pertenece obligatoriamente a un único Usuario.
- Cardinalidad: **Usuario 1 — 0..1 PerfilProfesional**. Debe implementarse respetando la FK obligatoria y única en PerfilProfesional, de acuerdo con el modelo aprobado.
- PerfilProfesional–Servicio: 1:N.
- Categoria–Servicio: 1:N.
- Usuario cliente–Solicitud: 1:N.
- Servicio–Solicitud: 1:N.
- Solicitud–Valoracion: 1:0..1.

No modificar otros aspectos del modelo ni inferir atributos, claves o restricciones adicionales. Confirmar los atributos, claves y restricciones contra la sección 2.2 del SRS y el modelo aprobado.

## Dependencias entre módulos

- `app/main.py` inicializa FastAPI e incorpora routers.
- Los routers gestionan HTTP, dependencias y respuestas; no deben concentrar reglas de negocio.
- Los schemas validan datos de entrada y salida; no contienen lógica de negocio ni dependen de routers.
- Los modelos representan entidades y relaciones persistentes; no dependen de HTTP.
- Los servicios concentran operaciones y reglas de negocio; no definen endpoints ni dependen de routers.
- Un módulo no debe importar directamente el router de otro módulo. Evitar dependencias circulares.
- `app/services/` contiene operaciones y reglas de negocio de los módulos implementados.

Para los módulos aún no implementados continúan **PENDIENTES DE DEFINICIÓN** los
prefijos y nombres de rutas, métodos HTTP, firmas de servicios, schemas y
convenciones de nombres aún no aprobados, formatos de errores y respuestas no
acordados, y el patrón de acceso a sesiones o repositorios desde servicios. La
excepción confirmada para RF-06 se documenta a continuación. Respetar la
estructura real; no crear repositorios, abstracciones ni patrones
arquitectónicos nuevos.

### Contrato confirmado: RF-06

La decisión de adoptar `POST /solicitudes` es una definición técnica aprobada para completar el contrato pendiente de RF-06. No constituye una especificación adicional del SRS ni del Roadmap.

| Elemento | Contrato |
|---|---|
| Método y ruta | `POST /solicitudes` |
| Operación | Crear una solicitud de presupuesto |
| Autenticación y rol | Usuario autenticado mediante el mecanismo existente; rol `cliente` |
| Entrada | `SolicitudCreate`: `servicio_id` y `mensaje` |
| Campos no aceptados | `cliente_id`, `estado` y cualquier campo adicional |
| Identidad del cliente | Se obtiene del usuario autenticado; no se acepta desde el body |
| Condición del servicio | Debe existir y estar activo |
| Estado inicial | `pendiente`, fijado por el servidor |
| Éxito | `201 Created`, respuesta `SolicitudResponse` |
| Errores | `401` autenticación ausente o inválida; `403` rol incorrecto; `404` servicio inexistente o inactivo; `422` payload inválido o campos adicionales |

El router conserva la interfaz HTTP y delega la creación, validación del servicio y transacción a `app/services/solicitudes.py`.

### Contrato implementado: RF-07

| Elemento | Contrato |
|---|---|
| Método y ruta | `PATCH /solicitudes/{solicitud_id}/presupuesto` |
| Operación | Responder una solicitud pendiente con monto y fecha de reunión opcional |
| Autenticación y rol | Usuario autenticado mediante el mecanismo existente; rol `profesional` |
| Entrada | `SolicitudPresupuesto`: `monto_presupuesto` (obligatorio) y `fecha_reunion` (opcional, nullable) |
| Validaciones | `monto_presupuesto` > 0, `Decimal(12,2)` (máximo 12 dígitos totales y 2 decimales); `extra="forbid"`; `fecha_reunion` acepta datetime válido, se omite o se envía `null` (se persiste `null`) |
| Identidad del profesional | Se obtiene del usuario autenticado; no se acepta desde el body |
| Propiedad | La solicitud debe pertenecer a un servicio cuyo perfil sea del usuario autenticado (`solicitud.servicio.perfil.usuario_id == current_user.id`) |
| Ocultamiento | Solicitud inexistente o ajena responde `404` con el mismo detalle (`Solicitud no encontrada`) |
| Precondición / transición | Estado actual `pendiente`; transición válida `pendiente -> presupuestada` mediante `validar_transicion()` (`app/services/transiciones.py`) |
| Efectos | Persiste `monto_presupuesto`, persiste `fecha_reunion` (o `null`), cambia estado a `presupuestada`, devuelve `SolicitudResponse` |
| Éxito | `200 OK`, respuesta `SolicitudResponse` |
| Errores | `401` no autenticado/inactivo; `403` rol incorrecto; `404` solicitud inexistente o ajena; `409` estado incompatible/transición inválida; `422` payload inválido |

El router conserva la interfaz HTTP y delega la validación de propiedad, transición y transacción a `app/services/solicitudes.py`.

### Contrato implementado: RF-08

| Elemento | Contrato |
|---|---|
| Metodos y rutas | `PATCH /solicitudes/{solicitud_id}/aceptar`, `PATCH /solicitudes/{solicitud_id}/rechazar`, `PATCH /solicitudes/{solicitud_id}/finalizar` |
| Operacion | Cambiar estado de una solicitud segun la transicion permitida (sin body) |
| Autenticacion y rol | Usuario autenticado; `cliente` para aceptar/rechazar; `profesional` para finalizar |
| Entrada | Sin body. El nuevo estado lo fija el servidor segun la ruta. |
| Propiedad | Aceptar/rechazar: solo cliente dueno (`solicitud.cliente_id == current_user.id`). Finalizar: solo profesional dueno del servicio (`solicitud.servicio.perfil.usuario_id == current_user.id`). |
| Ocultamiento | Solicitud inexistente o ajena responde `404` con el mismo detalle (`Solicitud no encontrada`) |
| Precondicion / transicion | Aceptar/rechazar: `presupuestada -> aceptada` / `presupuestada -> rechazada`. Finalizar: `aceptada -> finalizada`. Validado con `validar_transicion()` antes de mutar. |
| Efectos | Actualiza `estado` y persiste; devuelve `SolicitudResponse` con estado resultante |
| Exito | `200 OK`, respuesta `SolicitudResponse` |
| Errores | `401` no autenticado/inactivo; `403` rol incorrecto; `404` solicitud inexistente o ajena; `409` estado incompatible/transicion invalida |

El router conserva la interfaz HTTP y delega autorizacion por propiedad, validacion de transicion y transaccion a `app/services/solicitudes.py`. Las transiciones usan bloqueo de fila (`SELECT ... FOR UPDATE`) para reducir carreras concurrentes.


## Autenticación, autorización y propiedad

La autenticación identifica al usuario. La autorización por rol determina qué operaciones puede realizar. La autorización por propiedad determina si puede operar sobre un recurso concreto. El rol por sí solo no concede acceso a recursos ajenos.

Según el SRS y el detalle de `docs/contratos-seguridad.md`:

- Solo el profesional propietario del servicio puede responder una solicitud relacionada con ese servicio.
- Solo el cliente que creó la solicitud puede aceptar o rechazar el presupuesto.
- Solo el profesional correspondiente al servicio puede finalizar una solicitud aceptada.
- Solo el cliente creador puede valorar una solicitud propia finalizada, y puede hacerlo una única vez.

La capa y el mecanismo concreto para validar la propiedad se acuerdan para cada operación; mientras no estén definidos, quedan **PENDIENTES DE DEFINICIÓN**. No confiar en identificadores enviados por el cliente sin comprobar pertenencia. Este documento remite a `docs/contratos-seguridad.md` para el detalle de autenticación, roles y permisos, sin duplicar su especificación.

## Colaboración y cambios compartidos

Antes de tocar un archivo compartido, revisar el estado de la rama principal y coordinar con su responsable. Los modelos están congelados desde el 10/12 según el Roadmap; cualquier cambio posterior requiere coordinación y migración. No paralelizar revisiones Alembic incompatibles. Los cambios compartidos de schemas y seguridad se coordinan con sus responsables. Los routers se integran mediante las ramas y PR definidos para el repositorio; Santiago coordina su incorporación en `app/main.py`. Ante un conflicto de contrato, pausar la integración y escalar; el SRS prevalece.

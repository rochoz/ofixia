# Ofixia — API REST de marketplace de servicios profesionales

API REST que conecta clientes con profesionales independientes de Misiones, Argentina. Permite publicar y buscar servicios, solicitar presupuestos, gestionar solicitudes y valorar trabajos finalizados.

## Tecnologías

Python 3.12, FastAPI, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic Settings, bcrypt, JWT (PyJWT), slowapi, Docker Compose, Ruff y Pytest.

## Estructura

- `app/core`: configuración, seguridad, autorización y límites de solicitudes.
- `app/db`: base declarativa, motor y sesiones SQLAlchemy.
- `app/models`: modelos ORM de las seis entidades.
- `app/schemas`: validación y serialización con Pydantic.
- `app/routers`: rutas HTTP.
- `app/services`: operaciones y reglas de negocio.
- `alembic`: configuración y entorno de migraciones.
- `docs`: contratos, matriz de permisos y guías de tareas.
- `tests`: pruebas automatizadas y [guía de testing](tests/README.md).

## Requisitos

Para ejecutar con contenedores: Docker con Docker Compose. Para ejecutar herramientas localmente: Python 3.12.

## Configuración y ejecución

Paso previo obligatorio: copiar `.env.example` a `.env`, reemplazar `SECRET_KEY` por un valor aleatorio y secreto, y configurar `ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH`. No guardar `.env` en Git.

```bash
cp .env.example .env
```

En PowerShell:

```powershell
Copy-Item .env.example .env
```

Para el arranque con Compose, configurar `SECRET_KEY` (al menos 32 caracteres), `ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH`. Compose construye `DATABASE_URL` para la API y la migración a partir de las variables PostgreSQL.

`ADMIN_PASSWORD_HASH` debe contener un hash bcrypt, nunca la contraseña en texto plano. Este procedimiento requiere Python local y el paquete `bcrypt`. Elegí una contraseña de hasta 72 bytes UTF-8 para que bcrypt pueda procesarla y el login la acepte. Para generar el hash, ejecutar:

```bash
python -m pip install bcrypt
python -c "import bcrypt, getpass; print(bcrypt.hashpw(getpass.getpass('Contraseña del administrador: ').encode(), bcrypt.gensalt()).decode())"
```

El primer comando instala `bcrypt` solo en el entorno Python desde el que se genera el hash. El segundo solicita la contraseña sin mostrarla y devuelve el hash. Copiar ese resultado en `ADMIN_PASSWORD_HASH` dentro de `.env`, entre comillas simples para que Compose preserve los signos `$`, por ejemplo `ADMIN_PASSWORD_HASH='$2b$...'`. El valor del ejemplo es solo una forma de escritura; debe reemplazarse por el hash generado localmente. No guardar ni compartir la contraseña usada.

Para esta configuración de desarrollo, `POSTGRES_USER` y `POSTGRES_PASSWORD` deben usar solo caracteres seguros para URL: letras, números, guion (`-`) y guion bajo (`_`).

### Variables de entorno

| Variable | Uso |
| --- | --- |
| `DATABASE_URL` | Conexión desde el host para la API y Alembic. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Inicialización de `db` y construcción de la URL en Compose. |
| `SECRET_KEY`, `ALGORITHM` | Firma JWT. El algoritmo admitido es `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Duración del token, 60 minutos por defecto. |
| `RATE_LIMIT_LOGIN`, `RATE_LIMIT_REGISTRO` | Límites por IP y proceso. Valores predeterminados `5/minute` y `3/hour`. |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD_HASH` | Datos del administrador para la migración inicial. |
| `TEST_DATABASE_URL` | Conexión aislada para Pytest y Alembic en modo testing. |
| `TEST_POSTGRES_DB`, `TEST_POSTGRES_USER`, `TEST_POSTGRES_PASSWORD` | Inicialización de PostgreSQL de testing. |
| `OFIXIA_MIGRATION_TARGET` | Destino de Alembic, `development` por defecto o `testing`. |

En el Compose actual, `api` recibe explícitamente `DATABASE_URL`, `SECRET_KEY` y `ALGORITHM`. Los valores de `.env` para duración y límites no se pasan a `api`; allí se usan los valores predeterminados de Settings. Para personalizarlos con Compose, configurar esas variables en el entorno del contenedor mediante una configuración local coordinada. En ejecución desde el host, Settings lee el entorno y `.env`.

### Conexión a la base de datos según el contexto

- **API con Docker Compose:** `docker-compose.yml` construye `DATABASE_URL` para el servicio `api` usando `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`, con hostname `db` (red interna de Compose). Esta definición tiene precedencia sobre el valor de `.env` dentro del contenedor.
- **Alembic desde el host (Windows/Linux/macOS):** Alembic usa el `DATABASE_URL` definido en `.env`, con hostname `localhost` y el puerto `5432` publicado por el servicio `db`.

Si se modifican las credenciales de PostgreSQL, deben coincidir en `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` y en el `DATABASE_URL` de `.env`; de lo contrario, Alembic no podrá conectarse desde el host.

Modificar `POSTGRES_USER`, `POSTGRES_PASSWORD` o `POSTGRES_DB` en `.env` no reconfigura automáticamente una base de datos que ya fue inicializada en el volumen `postgres_data`; PostgreSQL aplica esos valores solo en la inicialización del volumen. Para aplicar credenciales nuevas sobre una base ya inicializada, hay que actualizar la base existente o reinicializar el volumen (ver “Comprobar la persistencia” / “Detener los servicios”).

### Levantar los servicios

Compose inicia PostgreSQL, espera a que el healthcheck indique que está saludable, ejecuta el servicio de una sola ejecución `migrate` con `alembic upgrade head` y solo entonces inicia la API. Si la migración falla, la API no inicia.

```bash
docker compose up -d --build
```

La API queda disponible en `http://localhost:8000`; la documentación interactiva está en `http://localhost:8000/docs` y el control básico de salud en `/health`. El contenedor `migrate` queda finalizado con código 0 cuando Alembic termina correctamente.

Para probar el arranque desde una base vacía, usar un proyecto Compose exclusivo de pruebas, con un volumen nuevo. Los puertos 5432 y 8000 deben estar libres. Un nombre distinto separa los volúmenes, pero los puertos publicados siguen siendo los mismos.

```bash
docker compose -p ofixia-empty-test up -d --build
docker compose -p ofixia-empty-test ps -a
docker compose -p ofixia-empty-test logs migrate
curl http://localhost:8000/health
```

Dejá levantado el proyecto aislado si vas a comprobar la persistencia. Al terminar, cerralo con `docker compose -p ofixia-empty-test down`, que conserva el volumen. Si los puertos están ocupados, liberarlos antes del arranque.

## Verificación de la infraestructura

La verificación se realiza por separado: Compose, PostgreSQL y FastAPI. Un contenedor iniciado no prueba por sí solo que PostgreSQL acepte conexiones, y `/health` no prueba la conexión de la API con la base.

Antes de verificar, completar la configuración de `.env` y levantar los servicios como se indica en [Configuración y ejecución](#configuración-y-ejecución).

### 1. Confirmar el estado de los servicios

```bash
docker compose ps
docker compose logs --tail=50 db
docker compose logs --tail=50 api
```

`docker compose ps -a` debe mostrar `db` como `healthy`, `migrate` finalizado con código 0 y `api` en ejecución. Para investigar una migración fallida, consultar `docker compose logs migrate`.

### 2. Verificar PostgreSQL

Ejecutar `pg_isready` dentro del contenedor de PostgreSQL:

```bash
docker compose exec db pg_isready -U app -d app
```

La salida esperada termina en `accepting connections`. Si se cambiaron `POSTGRES_USER` o `POSTGRES_DB` en `.env`, usar esos valores. Esta comprobación es independiente de la respuesta HTTP de la API.

### 3. Verificar FastAPI

```bash
curl http://localhost:8000/health
```

En PowerShell:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

La respuesta esperada es `{"status":"ok"}`. La documentación interactiva está en `http://localhost:8000/docs`.

`/health` solo comprueba que FastAPI responde. No comprueba que PostgreSQL esté disponible ni que la aplicación pueda conectarse a la base.

### 4. Comprobar la configuración de conexión

Dentro del contenedor de la API, la conexión debe resolver al hostname del servicio `db` (no a `localhost`). Para comprobarlo sin exponer credenciales:

```bash
docker compose exec api python -c "from sqlalchemy.engine import make_url; from app.core.config import settings; print(make_url(settings.database_url).host)"
```

La salida esperada es `db`.

Esta comprobación confirma la configuración efectiva de la API en Docker Compose. No confirma la conexión real a PostgreSQL ni reemplaza la verificación de Alembic desde el host, que usa el `DATABASE_URL` de `.env` con hostname `localhost`.

### 5. Comprobar la persistencia

Usá exclusivamente el proyecto aislado `ofixia-empty-test` levantado para esta prueba. El siguiente bloque de Bash crea una tabla de nombre único, reinicia su base y comprueba que la tabla persiste. Solo intenta eliminarla si la creación tuvo éxito. Reemplazá `app` por los valores de `POSTGRES_USER` y `POSTGRES_DB` si los personalizaste.

```bash
(
  set -eu
  tabla="_persistencia_check_$(date +%s)_$RANDOM"
  creada=false
  printf 'Tabla de prueba: %s\n' "$tabla"
  ejecutar_sql() {
    docker compose -p ofixia-empty-test exec -T db psql -v ON_ERROR_STOP=1 -U app -d app "$@"
  }
  limpiar() {
    if [ "$creada" = true ]; then
      ejecutar_sql -c "DROP TABLE public.$tabla"
    fi
  }
  trap limpiar EXIT
  ejecutar_sql -c "CREATE TABLE public.$tabla (id integer)"
  creada=true
  docker compose -p ofixia-empty-test stop db
  docker compose -p ofixia-empty-test start db
  lista=false
  for intento in {1..60}; do
    if docker compose -p ofixia-empty-test exec -T db pg_isready -U app -d app; then
      lista=true
      break
    fi
    sleep 2
  done
  [ "$lista" = true ]
  resultado=$(ejecutar_sql -tAc "SELECT to_regclass('public.$tabla') IS NOT NULL")
  [ "$resultado" = t ]
  echo "Persistencia verificada"
)
```

Si la limpieza falla, revisá el nombre de tabla informado al inicio y el estado del proyecto antes de intervenir. Cerrá el proyecto con `docker compose -p ofixia-empty-test down`. El cierre conserva el volumen.

### 6. Detener los servicios

```bash
docker compose down
```

`docker compose down -v` elimina también el volumen `postgres_data` y destruye los datos persistidos. Debe usarse solo cuando se quiera reinicializar la base de datos y se haya confirmado que no se necesita conservar su contenido.

## Uso de la API

La documentación interactiva está en [http://localhost:8000/docs](http://localhost:8000/docs). Las rutas protegidas requieren `Authorization: Bearer <token>`.

Los ejemplos usan Bash, `curl` y Python local para leer JSON. Ejecutalos en la misma sesión y detenete si una petición falla. Los datos de respuesta mostrados son ilustrativos. Los identificadores se obtienen de las respuestas de creación.

### Autenticación

| Método y ruta | Acceso | Entrada y resultado |
| --- | --- | --- |
| `GET /health` | Público | 200 con `{"status":"ok"}`. |
| `POST /registro` | Público | `email`, `password`, `rol` (`cliente` o `profesional`). 201 con datos públicos del usuario. |
| `POST /login` | Público | `email`, `password`. 200 con `access_token` y `token_type`. |

El registro exige al menos 8 caracteres y un máximo de 72 bytes UTF-8. Login admite una contraseña no vacía de hasta 72 bytes. El JWT dura 60 minutos por defecto. La duración se configura con `ACCESS_TOKEN_EXPIRE_MINUTES` en el entorno de la API. Con el Compose actual se usa el valor predeterminado.

Registrá un cliente y un profesional. Usá correos propios de prueba y contraseñas locales que cumplan los límites indicados. Los valores siguientes son ejemplos descartables.

```bash
curl -fsS -X POST http://localhost:8000/registro \
  -H "Content-Type: application/json" \
  -d '{"email":"ana@example.com","password":"ejemplo-local-123","rol":"cliente"}'
curl -fsS -X POST http://localhost:8000/registro \
  -H "Content-Type: application/json" \
  -d '{"email":"luis@example.com","password":"ejemplo-local-456","rol":"profesional"}'
```

Para el administrador, usá el correo de `ADMIN_EMAIL` y la contraseña con la que generaste el hash inicial. El login devuelve un objeto con esta forma.

```json
{"access_token":"eyJ...","token_type":"bearer"}
```

Estas funciones leen el campo JSON y solicitan la contraseña sin mostrarla. En cada login, ingresá la contraseña de la cuenta correspondiente. El token queda en la variable indicada.

```bash
json_campo() {
  python -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"
}
iniciar_sesion() (
  set -o pipefail
  local correo="$1" clave
  read -r -s -p "Contraseña de $correo: " clave
  echo >&2
  printf '%s' "$clave" |
    python -c 'import json,sys; print(json.dumps({"email":sys.argv[1],"password":sys.stdin.read()}))' "$correo" |
    curl -fsS -X POST http://localhost:8000/login \
      -H "Content-Type: application/json" --data-binary @- |
    json_campo access_token
)

read -r -p "Email del administrador: " EMAIL_ADMIN
read -r -p "Email del profesional registrado: " EMAIL_PROFESIONAL
read -r -p "Email del cliente registrado: " EMAIL_CLIENTE
ADMIN_TOKEN=$(iniciar_sesion "$EMAIL_ADMIN")
PROFESIONAL_TOKEN=$(iniciar_sesion "$EMAIL_PROFESIONAL")
CLIENTE_TOKEN=$(iniciar_sesion "$EMAIL_CLIENTE")
```

Los límites de `/login` y `/registro` son configurables mediante `RATE_LIMIT_LOGIN` y `RATE_LIMIT_REGISTRO` en el entorno de la API. Al excederlos se responde 429.

### Categorías

| Método y ruta | Acceso | Entrada y resultado |
| --- | --- | --- |
| `GET /categorias` | Autenticado | 200 con categorías activas e inactivas. |
| `POST /categorias` | Administrador | `nombre`. 201 con la categoría activa. |
| `PATCH /categorias/{id}` | Administrador | `nombre` y/o `activa: false`. 200 con la categoría actualizada. |

Creá una categoría con un nombre disponible. `CATEGORIA_ID` se obtiene del campo `id` de la respuesta.

```bash
curl -fsS http://localhost:8000/categorias -H "Authorization: Bearer $CLIENTE_TOKEN"
CATEGORIA_JSON=$(curl -fsS -X POST http://localhost:8000/categorias \
  -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" \
  -d '{"nombre":"Jardinería"}')
CATEGORIA_ID=$(printf '%s' "$CATEGORIA_JSON" | json_campo id)
```

### Perfiles profesionales

| Método y ruta | Acceso | Entrada y resultado |
| --- | --- | --- |
| `POST /perfiles` | Profesional | `nombre` y los campos opcionales `presentacion`, `localidad`, `telefono`. 201 con el perfil propio. |
| `PATCH /perfiles/{perfil_id}` | Profesional dueño | Uno o más de `nombre`, `presentacion`, `localidad`, `telefono`. 200 con el perfil actualizado. |
| `GET /perfiles/{perfil_id}/valoraciones` | Autenticado | Sin cuerpo. 200 con la lista de valoraciones del perfil (`puntaje`, `comentario`, `fecha`). |

El perfil se vincula al usuario autenticado. Si ya existe, la creación responde 409. Se requiere un perfil para publicar servicios. Su ID se devuelve en `id` y la API resuelve la propiedad a partir del token.

`PATCH /perfiles/{perfil_id}` permite editar solo el perfil propio. Admite edición parcial: los campos omitidos conservan su valor y los campos anulables (`presentacion`, `localidad`, `telefono`) pueden limpiarse enviando `null` explícito. `nombre` se recorta en los extremos y no puede quedar vacío. Si el perfil no existe o pertenece a otro profesional, responde 404 con `Perfil no encontrado`; los datos inválidos responden 422.

```bash
PERFIL_JSON=$(curl -fsS -X POST http://localhost:8000/perfiles \
  -H "Authorization: Bearer $PROFESIONAL_TOKEN" -H "Content-Type: application/json" \
  -d '{"nombre":"Profesional de prueba","localidad":"Posadas"}')
PERFIL_ID=$(printf '%s' "$PERFIL_JSON" | json_campo id)
curl -fsS -X PATCH "http://localhost:8000/perfiles/$PERFIL_ID" \
  -H "Authorization: Bearer $PROFESIONAL_TOKEN" -H "Content-Type: application/json" \
  -d '{"nombre":"Profesional de prueba","presentacion":"Instalaciones domiciliarias","telefono":null}'
```

La consulta de valoraciones requiere autenticación y está disponible para cualquier rol autenticado. Devuelve solo `puntaje`, `comentario` y `fecha`. Si el perfil no existe responde 404 con `Perfil no encontrado`; si el perfil existe pero no tiene valoraciones, responde 200 con una lista vacía.

```bash
curl -fsS "http://localhost:8000/perfiles/$PERFIL_ID/valoraciones" \
  -H "Authorization: Bearer $CLIENTE_TOKEN"
```

### Servicios y búsqueda

| Método y ruta | Acceso | Entrada y resultado |
| --- | --- | --- |
| `GET /servicios` | Autenticado | Filtros opcionales `categoria_id` positivo y `localidad` no vacía. 200 con servicios activos coincidentes. |
| `POST /servicios` | Profesional | `titulo`, `descripcion`, `categoria_id` y `condiciones` opcional. 201 con el servicio propio. |
| `PATCH /servicios/{id}` | Profesional dueño | Uno o más de los campos de creación. 200 con el servicio actualizado. `condiciones: null` limpia ese campo. |
| `PATCH /servicios/{id}/desactivar` | Profesional dueño o administrador | Sin cuerpo. 200 con el servicio inactivo. Repetir la operación es válido. |

La búsqueda combina los filtros enviados y compara la localidad sin distinguir mayúsculas. Sin coincidencias devuelve una lista vacía. Publicar requiere una categoría existente y activa. El campo `id` de la respuesta de creación identifica el servicio para los pasos siguientes.

```bash
SERVICIO_JSON=$(curl -fsS -X POST http://localhost:8000/servicios \
  -H "Authorization: Bearer $PROFESIONAL_TOKEN" -H "Content-Type: application/json" \
  -d "{\"titulo\":\"Instalación eléctrica\",\"descripcion\":\"Revisión de instalaciones\",\"categoria_id\":$CATEGORIA_ID}")
SERVICIO_ID=$(printf '%s' "$SERVICIO_JSON" | json_campo id)
curl -fsS -G http://localhost:8000/servicios \
  -H "Authorization: Bearer $CLIENTE_TOKEN" \
  --data-urlencode "categoria_id=$CATEGORIA_ID" --data-urlencode "localidad=Posadas"
curl -fsS -X PATCH "http://localhost:8000/servicios/$SERVICIO_ID" \
  -H "Authorization: Bearer $PROFESIONAL_TOKEN" -H "Content-Type: application/json" \
  -d '{"condiciones":"Garantía de 30 días"}'
```

Respuesta de creación del servicio, 201.

```json
{"id":17,"categoria_id":5,"titulo":"Instalación eléctrica","descripcion":"Revisión de instalaciones","condiciones":null,"activo":true}
```

### Solicitudes y presupuestos

| Método y ruta | Acceso | Entrada y resultado |
| --- | --- | --- |
| `POST /solicitudes` | Cliente | `servicio_id`, `mensaje`. 201 con estado `pendiente`. |
| `GET /solicitudes` | Cliente o profesional | 200 con solicitudes propias o recibidas según el rol. |
| `GET /solicitudes/{id}` | Cliente o profesional dueño | 200 con la solicitud propia. |
| `PATCH /solicitudes/{id}/presupuesto` | Profesional dueño del servicio | `monto_presupuesto` positivo, hasta 12 dígitos y 2 decimales, y `fecha_reunion` opcional. 200 con estado `presupuestada`. |
| `PATCH /solicitudes/{id}/aceptar` | Cliente dueño | Sin cuerpo. 200 con estado `aceptada`. |
| `PATCH /solicitudes/{id}/rechazar` | Cliente dueño | Sin cuerpo. 200 con estado `rechazada`. |
| `PATCH /solicitudes/{id}/finalizar` | Profesional dueño del servicio | Sin cuerpo. 200 con estado `finalizada`. |

El cliente se obtiene del token. Solo se puede solicitar presupuesto sobre un servicio activo. El profesional presupuesta una solicitud pendiente, el cliente acepta o rechaza una presupuestada y el profesional finaliza una aceptada. Las solicitudes rechazadas y finalizadas son terminales.

```bash
SOLICITUD_JSON=$(curl -fsS -X POST http://localhost:8000/solicitudes \
  -H "Authorization: Bearer $CLIENTE_TOKEN" -H "Content-Type: application/json" \
  -d "{\"servicio_id\":$SERVICIO_ID,\"mensaje\":\"Necesito un presupuesto\"}")
SOLICITUD_ID=$(printf '%s' "$SOLICITUD_JSON" | json_campo id)
curl -fsS -X PATCH "http://localhost:8000/solicitudes/$SOLICITUD_ID/presupuesto" \
  -H "Authorization: Bearer $PROFESIONAL_TOKEN" -H "Content-Type: application/json" \
  -d '{"monto_presupuesto":"15000.00"}'
```

Respuesta de creación de la solicitud, 201.

```json
{"id":23,"cliente_id":8,"servicio_id":17,"mensaje":"Necesito un presupuesto","monto_presupuesto":null,"fecha_reunion":null,"estado":"pendiente"}
```

Respuesta del presupuesto, 200.

```json
{"id":23,"cliente_id":8,"servicio_id":17,"mensaje":"Necesito un presupuesto","monto_presupuesto":"15000.00","fecha_reunion":null,"estado":"presupuestada"}
```

Para aceptar y finalizar el trabajo, reutilizá el ID de la solicitud creada. Rechazar es una alternativa a aceptar.

```bash
curl -fsS -X PATCH "http://localhost:8000/solicitudes/$SOLICITUD_ID/aceptar" \
  -H "Authorization: Bearer $CLIENTE_TOKEN"
curl -fsS -X PATCH "http://localhost:8000/solicitudes/$SOLICITUD_ID/finalizar" \
  -H "Authorization: Bearer $PROFESIONAL_TOKEN"
```

### Valoraciones

| Método y ruta | Acceso | Entrada y resultado |
| --- | --- | --- |
| `POST /solicitudes/{id}/valoracion` | Cliente dueño | `puntaje` entero de 1 a 5 y `comentario` obligatorio. 201 con la valoración. |

Solo se admite una valoración por solicitud propia finalizada.

**Acceso:** la ruta requiere un token válido y el rol `cliente`. Sin token o con un token inválido responde 401; un `profesional` o un `administrador` reciben 403.

**Validación del cuerpo:** FastAPI y Pydantic validan el cuerpo antes de ejecutar el servicio. Un `puntaje` fuera de 1 a 5, que no sea entero (`true`, `"5"`), un `comentario` ausente, vacío o compuesto solo por espacios, o la presencia de campos extra responden 422.

**Validaciones de negocio:** si el cuerpo es válido, el servicio comprueba, en este orden:

| Validación | Si falla |
| --- | --- |
| La solicitud existe y es del cliente autenticado | 404 `"Solicitud no encontrada"` |
| La solicitud está `finalizada` | 409 `"Solo se puede valorar una solicitud finalizada"` |
| La solicitud no fue valorada antes | 409 `"La solicitud ya fue valorada"` |

Como la propiedad se comprueba antes que el estado, una solicitud ajena nunca revela en qué estado está.

```bash
curl -fsS -X POST "http://localhost:8000/solicitudes/$SOLICITUD_ID/valoracion" \
  -H "Authorization: Bearer $CLIENTE_TOKEN" -H "Content-Type: application/json" \
  -d '{"puntaje":5,"comentario":"Buen trabajo"}'
```

Respuesta de valoración, 201. La fecha y los identificadores dependen del registro creado.

```json
{"id":4,"solicitud_id":23,"puntaje":5,"comentario":"Buen trabajo","fecha":"2026-12-18T15:00:00Z"}
```

### Usuarios

| Método y ruta | Acceso | Entrada y resultado |
| --- | --- | --- |
| `PATCH /usuarios/{usuario_id}/desactivar` | Administrador | Sin cuerpo. 200 con el usuario actualizado (`id`, `email`, `rol`, `activo`). |

La operación marca `activo = false` sin eliminar el registro. Es idempotente: desactivar un usuario ya inactivo responde 200 con el mismo estado. Si el usuario no existe responde 404 con `Usuario no encontrado`. Una cuenta desactivada no puede seguir autenticándose: las rutas protegidas rechazan su token con 401 y el login responde 403 con `Usuario inactivo`.

```bash
curl -fsS -X PATCH "http://localhost:8000/usuarios/42/desactivar" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

### Errores habituales

| Código | Situación | Ejemplo de `detail` |
| --- | --- | --- |
| 401 | Token ausente, inválido o vencido, usuario inactivo en una ruta protegida. | `"Token inválido o vencido"` |
| 403 | Rol sin permiso. El login de un usuario inactivo también responde 403. | `"No tenés permisos para esta acción"` |
| 404 | Solicitud inexistente o ajena. Un servicio inactivo al crear una solicitud también responde 404. | `"Solicitud no encontrada"` |
| 409 | Transición inválida, valoración duplicada o categoría inactiva al publicar un servicio. | `"La solicitud ya fue valorada"` |
| 422 | Datos inválidos según el esquema de entrada. | Lista de detalles de FastAPI. |
| 429 | Límite de solicitudes de autenticación excedido. | `"Demasiados intentos. Probá de nuevo más tarde"` |

Los errores de negocio usan un objeto `{"detail":"..."}`. Las credenciales de login inválidas responden 401 con `Credenciales inválidas` y el login de un usuario inactivo responde 403 con `Usuario inactivo`.

Los contratos están en [contratos de módulos](docs/contratos-modulos.md), [contrato de seguridad](docs/contratos-seguridad.md) y [matriz de permisos](docs/matriz-permisos.md).

## Pruebas y estilo

Las pruebas con base de datos requieren PostgreSQL de testing aislada y migrada. La guía de [testing](tests/README.md) detalla el aislamiento y la preparación. Desde la raíz del repositorio, creá y activá un entorno virtual con Python 3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Si `.venv` ya existe, omití su creación. Si la política de PowerShell impide activarlo, usá `.\.venv\Scripts\python.exe` en lugar de `python`, y ejecutá Ruff con `.\.venv\Scripts\python.exe -m ruff`.

En una sesión de pruebas separada, configurá `TEST_DATABASE_URL` según las variables `TEST_POSTGRES_*` de `.env`. Conservá `DATABASE_URL` apuntando a desarrollo para la comprobación de aislamiento.

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://ofixia_test:ofixia_test_password@127.0.0.1:5434/ofixia_test"
docker compose -f docker-compose.test.yml up -d
docker compose -f docker-compose.test.yml ps
```

Cuando `db-test` esté saludable, configurá el administrador de testing. Generá un hash bcrypt exclusivo de pruebas con el procedimiento de configuración inicial. Ingresá el hash cuando se solicite. Las variables de la sesión prevalecen sobre `.env`.

```powershell
$env:ADMIN_EMAIL = "admin.testing@example.com"
$env:ADMIN_PASSWORD_HASH = Read-Host "Hash bcrypt de testing"
$env:OFIXIA_MIGRATION_TARGET = "testing"
python -m alembic upgrade head
Remove-Item Env:OFIXIA_MIGRATION_TARGET
python -m pytest -q
ruff check .
ruff format --check .
```

Pytest no aplica migraciones automáticamente. Para detener la base de testing conservando su volumen, usá `docker compose -f docker-compose.test.yml down`. Cerrá la sesión de pruebas para descartar sus variables administrativas.

## Migraciones

Las migraciones se gestionan con Alembic. Docker Compose las aplica automáticamente antes de iniciar la API mediante el servicio de una sola ejecución `migrate`.

La migración inicial crea el administrador y las categorías Electricidad, Plomería, Carpintería y Pintura. Cambiar las variables de administrador después de aplicarla no modifica la cuenta existente.

La creación de revisiones se coordina con el responsable de migraciones sobre `main` actualizado. Desde el host, con el entorno virtual activo y la conexión configurada, se puede generar una revisión para su inspección:

```bash
python -m alembic revision --autogenerate -m "descripcion"
```

Para ejecutar la migración con la configuración de Compose, usá el servicio `migrate`. Este servicio recibe `ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH` y se conecta a `db`. La API depende de su finalización correcta.

```bash
docker compose run --rm migrate
```

El servicio `api` carece de las variables administrativas de la migración inicial. Desde el host también podés ejecutar `python -m alembic upgrade head` con el entorno virtual activo, `OFIXIA_MIGRATION_TARGET=development`, `DATABASE_URL` apuntando a la base de desarrollo y `SECRET_KEY`, `ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH` configuradas en el entorno o en `.env`. La base debe estar disponible.

Las tablas se gestionan mediante Alembic; la aplicación no crea tablas automáticamente al iniciar.

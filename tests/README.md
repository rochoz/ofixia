# Fixtures e infraestructura de testing

## Base PostgreSQL aislada

La base de pruebas se levanta con `docker-compose.test.yml` en el puerto
`5434`. Usa un proyecto, un volumen y credenciales exclusivas de testing; no
reutiliza la base ni el volumen de desarrollo.

Hay dos grupos de variables y cada uno tiene una responsabilidad distinta:

- `TEST_POSTGRES_DB`, `TEST_POSTGRES_USER` y `TEST_POSTGRES_PASSWORD`: las usa
  `docker-compose.test.yml` para crear el contenedor.
- `TEST_DATABASE_URL`: la usan Alembic en modo testing y Pytest para conectarse.

Ambos grupos deben apuntar a la misma base. No se genera una URL a partir de
las variables individuales ni se sincronizan automáticamente: si cambiás una,
actualizá la otra. Los valores de `.env.example` ya están alineados.

No es necesario modificar `.env` para ejecutar las pruebas: las variables se
pueden definir en la sesión de la terminal. Usar `127.0.0.1` en
`TEST_DATABASE_URL`; el puerto está publicado solo en IPv4 y `localhost` puede
resolver primero a IPv6.

## Dependencias

Desde la raíz del repositorio, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si `.venv` ya existe, no hace falta recrearlo; alcanza con instalar las
dependencias declaradas.

## Preparación de PostgreSQL de testing

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://ofixia_test:ofixia_test_password@127.0.0.1:5434/ofixia_test"

docker compose -f docker-compose.test.yml up -d
docker compose -f docker-compose.test.yml ps
```

Esperá activamente a que el contenedor existente esté saludable y PostgreSQL
acepte conexiones. Este procedimiento no reinicia contenedores ni modifica
volúmenes:

```powershell
$container = "ofixia-test-db-test-1"
$deadline = (Get-Date).AddSeconds(60)
$healthy = $false

do {
    $health = docker inspect --format '{{.State.Health.Status}}' $container 2>$null
    docker exec $container pg_isready -U ofixia_test -d ofixia_test 2>$null
    $ready = $LASTEXITCODE -eq 0
    if ($health -eq "healthy" -and $ready) {
        $healthy = $true
        break
    }
    Start-Sleep -Seconds 2
} while ((Get-Date) -lt $deadline)

if (-not $healthy) {
    throw "PostgreSQL de testing no estuvo disponible dentro de 60 segundos. Estado: $health"
}

Write-Host "PostgreSQL de testing disponible en 127.0.0.1:5434."
```

Si falta `DATABASE_URL` y no puede obtenerse desde el entorno del proceso ni
desde `.env`, Pytest rechaza la ejecución de pruebas con base de datos. Nunca
omite silenciosamente la comparación de aislamiento.

## Aplicación explícita de migraciones

Pytest **no ejecuta Alembic**. La base debe prepararse antes y el fixture
`db_session` falla si no encuentra las tablas o `alembic_version`. Si falta
`TEST_DATABASE_URL`, las pruebas que usan base fallan con un mensaje explícito;
no se omiten con `skip`.

El destino de Alembic se selecciona con `OFIXIA_MIGRATION_TARGET`:

- sin definir o con `development`: usa `DATABASE_URL` (comportamiento normal de
  desarrollo); la presencia de `TEST_DATABASE_URL` no cambia el destino.
- con `testing`: usa exclusivamente `TEST_DATABASE_URL`, falla antes de
  conectarse si no está definida y rechaza una URL que coincida con
  `DATABASE_URL` en host, puerto y nombre de base. No hay fallback silencioso a
  `DATABASE_URL`.

Para preparar la base de pruebas, seleccioná explícitamente el modo testing. No
cambies `DATABASE_URL` a la base de pruebas: se usa como referencia para
verificar el aislamiento.

```powershell
$env:OFIXIA_MIGRATION_TARGET = "testing"
$env:ADMIN_EMAIL = "admin.test@example.com"
$env:ADMIN_PASSWORD_HASH = '$2b$12$a2gE/ZHbLQIBQfPSwaqJ5O0ylMkIMn/6Wn6IaSRvXyWynpmokTA4i'

.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current

Remove-Item Env:OFIXIA_MIGRATION_TARGET
```

`ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH` son valores exclusivos de testing. El
correo debe ser válido para `EmailStr`; no uses dominios reservados como
`.invalid` o `.local`. El hash corresponde a una contraseña de prueba y no debe
reutilizarse fuera de este entorno. Las variables exportadas tienen prioridad
sobre las de `.env`; Alembic carga `.env` para que la migración inicial pueda
leer las variables administrativas.

`alembic current` debe mostrar la revisión aplicada y marcarla como `head`
(actualmente `20261212_01`). No ejecutes `alembic upgrade head` sin
`OFIXIA_MIGRATION_TARGET=testing` para preparar la base de pruebas: el modo
predeterminado es desarrollo.

## Ejecución de pruebas y verificaciones

Con `TEST_DATABASE_URL` definida en la sesión:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pip check
git diff --check
```

Pytest usa `TEST_DATABASE_URL` para el engine de testing y verifica que la base
esté migrada. No crea tablas por fuera de Alembic y no ejecuta migraciones
automáticamente.

## Integración continua

GitHub Actions ejecuta estas verificaciones en pull requests hacia `main` y en
pushes a `main`. CI usa un service container PostgreSQL 16 exclusivo de cada
runner, sin volumen persistente compartido. Antes de Pytest ejecuta
explícitamente `alembic upgrade head` con `OFIXIA_MIGRATION_TARGET=testing`, y
luego ejecuta Pytest, Ruff y `pip check`.

La configuración de CI no depende del `.env` local ni de la base de desarrollo.
Las ejecuciones simultáneas se aíslan mediante runners independientes y el
workflow cancela ejecuciones anteriores del mismo branch o pull request.

## Detener la base de pruebas

```powershell
docker compose -f docker-compose.test.yml down
```

No uses `down -v` salvo que quieras eliminar explícitamente el volumen de
testing.

El volumen local persiste entre ejecuciones y puede conservar datos o un
esquema anterior. Si necesitás un esquema limpio, detené únicamente el
entorno local de testing y recreá conscientemente su volumen; no es necesario
hacerlo en CI, porque CI no usa volúmenes persistentes.

## Fixtures disponibles

- `client`: `TestClient(app)` sin usuario simulado.
- `client_as(rol, usuario=None)`: reemplaza
  `app.core.dependencies.get_current_user` mediante `app.dependency_overrides`
  para los roles `administrador`, `profesional` y `cliente`.
- `db_session`: sesión aislada en una transacción exterior; los `commit` de la
  sesión quedan en un savepoint y se revierten al terminar cada prueba.
- `client_with_db`: `TestClient` cuyo `get_db` usa `db_session`.

## Limitaciones

`client_as` no prueba autenticación real: no valida JWT, firma, expiración,
bcrypt, `/login` ni rate limiting. Esas pruebas corresponden a las tareas de
autenticación.

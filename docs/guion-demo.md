# Guion de la demo: flujo completo de Ofixia (tarea 5.10)

- **Responsable:** Magali Giubi. **Apoyo:** Ezequiel Prestes.
- **Versión vigente:** instrucciones para `main` desde `2972e08`, con los datos preparados por `scripts/preparar_datos_demo.py` (tarea 6.3). Los `id` se toman siempre del resumen que imprime el script.
- **Validación del script:** completó el recorrido principal en un entorno aislado y descartable (base PostgreSQL 16 propia, API levantada con uvicorn), sobre `2972e08`. No se validó todavía con `docker compose exec` ni en otra computadora.
- **Historial:** la ejecución manual del 18/12/2026 sobre `283d641`, con usuarios y `id` fijos, se conserva al final del documento («Historial»). Sus pasos no son las instrucciones vigentes.
- **Pendiente:** que otra persona siga el guion sin ayuda (criterio de la tarea 5.10) y el ensayo (6.6).

## 1. Requisitos previos

- Docker Desktop abierto, con Docker Compose.
- El repositorio clonado y un `.env` creado a partir de `.env.example`, como indica el README («Configuración y ejecución»).
- Para correr el script desde la computadora: Python 3.12 con las dependencias de `requirements.txt` (el script usa `httpx`, que ya está incluido).
- Un navegador para Swagger UI.

## 2. Configuración del entorno

El script se configura con variables de entorno. No hace falta tocar el `.env`.

| Variable | Obligatoria | Valor por defecto | Uso |
| --- | --- | --- | --- |
| `OFIXIA_DEMO_PASSWORD` | Sí | — | Contraseña de los dos usuarios de demostración, de 8 caracteres o más. El script no la imprime. |
| `OFIXIA_DEMO_BASE_URL` | No | `http://localhost:8000` | URL de la API. |
| `OFIXIA_DEMO_CATEGORIA` | No | `Electricidad` | Categoría del servicio. Tiene que existir y estar activa. |

Elegir una contraseña solo para la demo y anotarla aparte: no se guarda en el repositorio ni aparece en la salida.

## 3. Inicio de la aplicación

```bash
docker compose up -d --build
docker compose ps
```

La base debe figurar `healthy`, el contenedor `migrate` finalizado y la API en marcha. La migración crea el administrador inicial y las categorías Electricidad, Plomería, Carpintería y Pintura: el script no las recrea. Swagger UI queda en `http://localhost:8000/docs`.

## 4. Ejecución del script

Desde la carpeta del repositorio, con el entorno virtual del proyecto:

```bash
OFIXIA_DEMO_PASSWORD='<contraseña de la demo>' python scripts/preparar_datos_demo.py
```

En PowerShell:

```powershell
$env:OFIXIA_DEMO_PASSWORD = '<contraseña de la demo>'
python scripts/preparar_datos_demo.py
```

El script usa solo la API. Imprime una línea `OK` por paso, de `[ 1]` a `[12]`, y al final un resumen. Termina con código 0 si el recorrido quedó completo, o con un mensaje `ERROR en «<paso>»` y código 1 ante el primer fallo.

## 5. Datos y credenciales para la demostración

Cada ejecución crea datos nuevos, con correos únicos que llevan una marca de fecha y hora. No borra ni modifica datos anteriores.

| Dato | Qué crea el script |
| --- | --- |
| CLI | Usuario `cliente` con correo `cli.demo.<marca>@example.com` |
| PRO | Usuario `profesional` con correo `pro.demo.<marca>@example.com` |
| Perfil de PRO | «Juan Electricista», localidad Posadas; la presentación se actualiza a «Electricista matriculado» |
| Servicio | «Instalación eléctrica <marca>», en la categoría configurada |
| Solicitud | Del cliente sobre ese servicio, llevada hasta `finalizada` con presupuesto de 45000.00 |
| Valoración | Puntaje 5 y comentario «Excelente trabajo, muy prolijo» |

Los correos y los `id` salen del resumen; la contraseña es la de `OFIXIA_DEMO_PASSWORD`. Ejemplo de la forma del resumen (los valores cambian en cada ejecución):

```text
Resumen para la demo (contraseña: la de OFIXIA_DEMO_PASSWORD)
----------------------------------------------------------------
API                http://localhost:8000
Categoría          Electricidad (id <id>)
CLI (cliente)      cli.demo.<marca>@example.com (id <id>)
PRO (profesional)  pro.demo.<marca>@example.com (id <id>)
Perfil de PRO      id <perfil_id> - Juan Electricista, Posadas
Servicio           id <servicio_id> - Instalación eléctrica <marca>
Solicitud          id <solicitud_id> - estado finalizada
Valoración         id <id> - puntaje 5
```

## 6. Recorrido principal obligatorio

El script recorre los pasos 1 a 12 contra la API; en la demo se muestra su salida y después se comprueban los resultados en Swagger.

| Paso | Quién | Operación | Resultado esperado |
| --- | --- | --- | --- |
| 1 | — | `POST /registro` (cliente) | 201, rol `cliente` |
| 2 | — | `POST /registro` (profesional) | 201, rol `profesional` |
| 3 | — | `POST /login` con los dos usuarios | 200 con token para cada uno |
| 4 | PRO | `POST /perfiles` y `PATCH /perfiles/{perfil_id}` | 201 y 200, presentación actualizada |
| 5 | PRO | `GET /categorias` y `POST /servicios` | 201, servicio activo |
| 6 | CLI | `GET /servicios` con `categoria_id` y `localidad` | 200, la lista incluye el servicio creado |
| 7 | CLI | `POST /solicitudes` | 201, `pendiente` |
| 8 | PRO | `PATCH /solicitudes/{solicitud_id}/presupuesto` | 200, `presupuestada`, monto 45000.00 |
| 9 | CLI | `PATCH /solicitudes/{solicitud_id}/aceptar` | 200, `aceptada` |
| 10 | PRO | `PATCH /solicitudes/{solicitud_id}/finalizar` | 200, `finalizada` |
| 11 | CLI | `POST /solicitudes/{solicitud_id}/valoracion` | 201, puntaje 5 |
| 12 | CLI | `GET /perfiles/{perfil_id}/valoraciones` y `GET /solicitudes/{solicitud_id}` | 200, la valoración figura y la solicitud sigue `finalizada` |

Comprobación en Swagger, con los datos del resumen:

1. `POST /login` con el correo de CLI y la contraseña de la demo; copiar el `access_token` y cargarlo en **Authorize**.
2. `GET /solicitudes`: la solicitud del resumen figura en `finalizada`.
3. `GET /perfiles/{perfil_id}/valoraciones` con el `perfil_id` del resumen: aparece puntaje 5 con su comentario.
4. **Authorize → Logout**, `POST /login` con el correo de PRO y cargar ese token.
5. `GET /solicitudes/{solicitud_id}`: PRO ve la misma solicitud, porque es de su servicio.

`POST /login` admite 5 intentos por minuto: si responde 429, esperar un minuto.

## 7. Escenarios complementarios

No forman parte del script y no registran usuarios. Se hacen en Swagger con los tokens de CLI y PRO y los `id` del resumen.

| # | Quién | Operación | Resultado esperado |
| --- | --- | --- | --- |
| A | CLI | `POST /solicitudes` sobre el servicio del resumen y, con esa nueva solicitud, `POST /solicitudes/{id}/valoracion` con `{"puntaje": 5, "comentario": "Buen trabajo"}` | 201 y después **409** «Solo se puede valorar una solicitud finalizada» |
| B | CLI | `PATCH /solicitudes/{id de A}/presupuesto` con `{"monto_presupuesto": 1}` | **403** «No tenés permisos para esta acción» |
| C | CLI | `POST /solicitudes/{solicitud_id del resumen}/valoracion` con `{"puntaje": 4, "comentario": "Segunda valoración"}` | **409** «La solicitud ya fue valorada» |
| D | Sin token (Logout) | `GET /solicitudes` | **401** |
| R | PRO y CLI | Con la solicitud de A: PRO `PATCH /presupuesto` con `{"monto_presupuesto": 90000}`, CLI `PATCH /rechazar` y PRO `PATCH /finalizar` | 200 `presupuestada`, 200 `rechazada` y **409** «La solicitud no puede finalizarse en su estado actual» |
| E | CLI | `POST /solicitudes/{id}/valoracion` con `{"puntaje": 5}`, sin comentario | **422**: el comentario es obligatorio |

## 8. Resultados esperados

- El script termina con código 0, doce líneas `OK` y el resumen completo.
- La solicitud del resumen queda en `finalizada` y su valoración figura en `GET /perfiles/{perfil_id}/valoraciones`.
- Los escenarios A a E y R responden los códigos de la tabla anterior.
- Ninguna salida muestra contraseñas, hashes ni tokens.

## 9. Recuperación ante errores

| Síntoma | Causa probable | Qué hacer |
| --- | --- | --- |
| `ERROR en «Configuración»` | Falta `OFIXIA_DEMO_PASSWORD` o tiene menos de 8 caracteres | Definirla y volver a ejecutar |
| `ERROR en «Comprobar la API»: no se pudo conectar` | La API no está levantada o la URL es otra | `docker compose ps`; revisar `OFIXIA_DEMO_BASE_URL` |
| `POST /registro respondió 429` | Se superaron las 3 altas por hora desde la misma dirección; cada ejecución usa 2 | Esperar una hora, o en el entorno de demo `docker compose restart api` (el límite se guarda en memoria). Una ejecución cortada puede dejar un usuario suelto: no afecta a la siguiente |
| `POST /login respondió 429` | Más de 5 intentos por minuto | Esperar un minuto |
| `no existe la categoría activa` | La categoría configurada no existe o está inactiva | Usar `OFIXIA_DEMO_CATEGORIA` con una categoría activa |
| 401 en Swagger | Token vencido (60 minutos) o no cargado | Volver a hacer login y cargarlo en **Authorize** |
| 403 inesperado en Swagger | Está cargado el token del otro usuario | **Authorize → Logout** y cargar el correcto |

Ante cualquier otro `ERROR`, el mensaje indica el paso, la ruta, el código recibido y el esperado. Corregir la causa y ejecutar de nuevo: el script crea un escenario nuevo y no reutiliza el anterior.

## 10. Reconstrucción desde un entorno limpio

> **Advertencia: `docker compose down -v` es destructivo.** Ejecutarlo solo en un entorno de demostración descartable. La opción `-v` elimina los volúmenes de Docker Compose del proyecto, incluido el de PostgreSQL, y con ellos todos los datos persistidos: usuarios, perfiles, servicios, solicitudes y valoraciones. No se puede deshacer. No usarlo en un entorno con datos que haya que conservar ni sobre la base de pruebas.

```bash
docker compose down -v
docker compose up -d --build
docker compose ps
OFIXIA_DEMO_PASSWORD='<contraseña de la demo>' python scripts/preparar_datos_demo.py
```

La migración vuelve a crear el administrador y las categorías, y el script deja un escenario completo con `id` nuevos.

## Correspondencia con lo implementado

Cada operación del recorrido existe en `app/routers/` en `2972e08`:

| Pasos | Requisito | Rutas |
| --- | --- | --- |
| 1 a 3 | RF-01 | `POST /registro`, `POST /login` (`app/routers/auth.py`) |
| 4 | RF-03 | `POST /perfiles`, `PATCH /perfiles/{perfil_id}` (`app/routers/perfiles.py`) |
| 5 | RF-02 y RF-04 | `GET /categorias` (`app/routers/categorias.py`), `POST /servicios` (`app/routers/servicios.py`) |
| 6 | RF-05 | `GET /servicios` con `categoria_id` y `localidad` |
| 7 | RF-06 | `POST /solicitudes` (`app/routers/solicitudes.py`) |
| 8 | RF-07 | `PATCH /solicitudes/{solicitud_id}/presupuesto` |
| 9 y 10 | RF-08 | `PATCH /solicitudes/{solicitud_id}/aceptar` y `/finalizar` |
| 11 | RF-09 | `POST /solicitudes/{solicitud_id}/valoracion` (`app/routers/valoraciones.py`) |
| 12 | RF-05 y RF-10 | `GET /perfiles/{perfil_id}/valoraciones`, `GET /solicitudes/{solicitud_id}` |

Las operaciones del administrador, incluida la desactivación de usuarios (`PATCH /usuarios/{usuario_id}/desactivar`), no forman parte del recorrido.

## Historial: ejecución manual del 18/12/2026 (`283d641`)

Esta sección conserva la prueba manual anterior al script, con usuarios y `id` fijos de una base recién creada. Sirve como antecedente; no son las instrucciones vigentes. En esa versión los usuarios eran `pro.demo@example.com` y `cli.demo@example.com`, registrados a mano en Swagger. La referencia histórica de `main` registrada entonces era `b4f4c32`, sin nueva ejecución del guion sobre ese commit.

### H1. Recorrido principal (ejecución manual)

| # | Usuario (token) | Acción en `/docs` | Datos | Respuesta esperada | Resultado |
| --- | --- | --- | --- | --- | --- |
| 1 | — (sin token) | `POST /registro` | `{"email": "pro.demo@example.com", "password": "demo12345", "rol": "profesional"}` | **201** con `"rol": "profesional"`, `"activo": true` | ✅ |
| 2 | — (sin token) | `POST /registro` | `{"email": "cli.demo@example.com", "password": "demo12345", "rol": "cliente"}` | **201** con `"rol": "cliente"` | ✅ |
| 3 | — (sin token) | `POST /login` | `{"email": "pro.demo@example.com", "password": "demo12345"}` | **200** con `access_token`. Guardarlo como **token PRO** | ✅ |
| 4 | — (sin token) | `POST /login` | `{"email": "cli.demo@example.com", "password": "demo12345"}` | **200** con `access_token`. Guardarlo como **token CLI** | ✅ |
| 5 | PRO | `POST /perfiles` | `{"nombre": "Juan Electricista", "presentacion": "Electricista matriculado", "localidad": "Posadas", "telefono": "3764000000"}` | **201** con el perfil y `"localidad": "Posadas"` | ✅ |
| 6 | PRO | `POST /servicios` | `{"titulo": "Instalación eléctrica", "descripcion": "Cambio de tablero y tomacorrientes", "categoria_id": 1}` | **201** con `"id": 1`, `"activo": true` | ✅ |
| 7 | CLI | `GET /servicios` | `categoria_id` = `1`, `localidad` = `Posadas` | **200** con una lista que incluye «Instalación eléctrica» | ✅ |
| 8 | CLI | `POST /solicitudes` | `{"servicio_id": 1, "mensaje": "Necesito cambiar el tablero de mi casa"}` | **201** con `"estado": "pendiente"` y `"monto_presupuesto": null` | ✅ |
| 9 | PRO | `PATCH /solicitudes/{solicitud_id}/presupuesto` | `solicitud_id` = `1`; cuerpo `{"monto_presupuesto": 45000, "fecha_reunion": "2026-12-22T10:00:00-03:00"}` | **200** con `"estado": "presupuestada"`, `"monto_presupuesto": "45000.00"` | ✅ |
| 10 | CLI | `PATCH /solicitudes/{solicitud_id}/aceptar` | `solicitud_id` = `1` (sin cuerpo) | **200** con `"estado": "aceptada"` | ✅ |
| 11 | PRO | `PATCH /solicitudes/{solicitud_id}/finalizar` | `solicitud_id` = `1` (sin cuerpo) | **200** con `"estado": "finalizada"` | ✅ |
| 12 | CLI | `POST /solicitudes/{solicitud_id}/valoracion` | `solicitud_id` = `1`; cuerpo `{"puntaje": 5, "comentario": "Excelente trabajo, muy prolijo"}` | **201** con `"puntaje": 5` y la `fecha` | ✅ |
| 13 | CLI | `GET /solicitudes` | — | **200** con la solicitud 1 en `"estado": "finalizada"` | ✅ |
| 14 | PRO | `GET /solicitudes/{solicitud_id}` | `solicitud_id` = `1` | **200** con la misma solicitud (el profesional la ve porque es de su servicio) | ✅ |
| 15 | PRO | `PATCH /servicios/{servicio_id}/desactivar` | `servicio_id` = `1` | **200** con `"activo": false`. Si después se repite el paso 7, la lista sale vacía | ✅ |

La fecha de reunión se guarda en UTC: `10:00` de Argentina (`-03:00`) se devuelve como `13:00Z`.

En el paso 12 se envía un comentario obligatorio y no vacío, según `ValoracionCreate`. Los datos inválidos responden 422. El cuerpo mostrado en esta versión fue adaptado al contrato vigente y no debe atribuirse literalmente a la ejecución manual documentada en `283d641`.

### H2. Comprobaciones de reglas y permisos

Muestran que la API rechaza lo que no corresponde. Conviene intercalarlas donde indica la columna «Cuándo». Los cuerpos HTTP de A y C fueron adaptados al contrato vigente y por eso incluyen un comentario válido. En la ejecución histórica de `283d641`, el comentario todavía era opcional y el caso A se envió únicamente con `{"puntaje": 5}`. La marca ✅ de A conserva el resultado de esa comprobación histórica, no acredita la ejecución del cuerpo actualizado. Si falta el comentario según el contrato vigente, la API responde 422. Una segunda valoración válida sobre una solicitud ya valorada responde 409. Los resultados registrados corresponden a la ejecución histórica de `283d641`.

| # | Cuándo | Usuario (token) | Acción | Respuesta esperada | Resultado |
| --- | --- | --- | --- | --- | --- |
| A | Después del paso 8 | CLI | `POST /solicitudes/1/valoracion` con `{"puntaje": 5, "comentario": "Buen trabajo"}` | **409** «Solo se puede valorar una solicitud finalizada» | ✅ |
| B | Después del paso 9 | CLI | `PATCH /solicitudes/1/presupuesto` con `{"monto_presupuesto": 1}` | **403** «No tenés permisos para esta acción» (solo el profesional responde) | ✅ |
| C | Después del paso 12 | CLI | `POST /solicitudes/1/valoracion` con `{"puntaje": 4, "comentario": "Segunda valoración"}` | **409** «La solicitud ya fue valorada» | ☐ |
| D | En cualquier momento | sin token (Logout) | `GET /solicitudes` | **401** «Token inválido o vencido» | ☐ |

### H3. Rama de rechazo

Hacerla antes del paso 15, porque usa un servicio activo.

| # | Usuario (token) | Acción | Datos | Respuesta esperada | Resultado |
| --- | --- | --- | --- | --- | --- |
| R1 | PRO | `POST /servicios` | `{"titulo": "Reparación de enchufes", "descripcion": "Arreglo de enchufes y llaves de luz", "categoria_id": 1}` | **201**, anotar su `id` | ✅ |
| R2 | CLI | `POST /solicitudes` | `{"servicio_id": <id de R1>, "mensaje": "Tengo dos enchufes que no andan"}` | **201**, `"estado": "pendiente"`; anotar su `id` | ✅ |
| R3 | PRO | `PATCH /solicitudes/{id de R2}/presupuesto` | `{"monto_presupuesto": 90000}` | **200**, `"estado": "presupuestada"` | ✅ |
| R4 | CLI | `PATCH /solicitudes/{id de R2}/rechazar` | sin cuerpo | **200**, `"estado": "rechazada"` | ✅ |
| R5 | PRO | `PATCH /solicitudes/{id de R2}/finalizar` | sin cuerpo | **409** «La solicitud no puede finalizarse en su estado actual» (`rechazada` es final) | ✅ |

### H4. Pasos no ejecutados en la prueba

La ejecución manual se realizó sobre `283d641`. Desde entonces, `main` avanzó hasta `b4f4c32` e incorporó la desactivación administrativa de usuarios (PR #31). Los siguientes pasos no se ejecutaron en esa prueba:

- Editar el perfil profesional es una operación disponible mediante PATCH /perfiles/{perfil_id} para su propietario. No se ejecutó en la revisión histórica.
- Consultar las valoraciones está disponible mediante GET /perfiles/{perfil_id}/valoraciones para usuarios autenticados. No se ejecutó en la revisión histórica.
- Operaciones del administrador dentro del recorrido (pendiente de definición del equipo).

La desactivación administrativa de usuarios (`PATCH /usuarios/{usuario_id}/desactivar`, rol `administrador`) ya está integrada en `main` (PR #31), después de la ejecución manual. No forma parte del recorrido de este guion y no se ejecutó con él.

### H5. Registro de la ejecución manual

| Fecha | Quién ejecuta | Computadora | Commit | Pasos OK | Pasos con error | Observaciones |
| --- | --- | --- | --- | --- | --- | --- |
| 18/12/2026 | Magali Giubi (autora) | Computadora de desarrollo propia, Windows + Docker Desktop | `283d641` | 1 a 15, A, B, R1 a R5 | Ninguno | Base recién creada con `docker compose up -d --build`. C y D no se registraron. Swagger marca como «Undocumented» los 403/409 de algunas rutas (funcionan, pero no están declarados en la documentación). |
| | | | | | | |

No anotar tokens, contraseñas reales ni el contenido del `.env`.

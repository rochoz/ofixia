# Guion de la demo: flujo completo de Ofixia (tarea 5.10)

- **Responsable:** Magali Giubi. **Apoyo:** Ezequiel Prestes.
- **Commit de la ejecución manual:** `283d641` (18/12/2026). Es el único commit sobre el que hay evidencia de ejecución de este guion.
- **Referencia histórica de `main`:** `b4f4c32`. Respecto de `283d641` agrega la corrección de errores de validación en autenticación (PR #33) y la desactivación administrativa de usuarios (PR #31). No hay evidencia de una nueva ejecución del guion sobre `b4f4c32`.
- **Dónde se ejecuta:** Swagger UI en `http://localhost:8000/docs`.
- **Estado:** ejecutado a mano en `/docs` por Magali Giubi el 18/12/2026: recorrido principal completo (15 de 15), comprobaciones A y B y rama de rechazo (R1 a R5), todos con la respuesta esperada. **Falta que otra persona lo siga sin ayuda** (criterio de la tarea 5.10).

## Correspondencia con lo implementado

Cada paso usa una ruta que existe en `app/routers/` tanto en `283d641` como en `4af67ee`, y figura en la sección «Uso de la API» del README:

| Pasos | Requisito | Rutas |
| --- | --- | --- |
| 1 a 4 | RF-01 | `POST /registro`, `POST /login` (`app/routers/auth.py`) |
| 5 | RF-03 (creación) | `POST /perfiles` (`app/routers/perfiles.py`) |
| 6, 15, R1 | RF-04 | `POST /servicios`, `PATCH /servicios/{servicio_id}/desactivar` (`app/routers/servicios.py`) |
| 7 | RF-05 (búsqueda) | `GET /servicios` con `categoria_id` y `localidad` (`app/routers/servicios.py`) |
| 8, R2 | RF-06 | `POST /solicitudes` (`app/routers/solicitudes.py`) |
| 9, R3 | RF-07 | `PATCH /solicitudes/{solicitud_id}/presupuesto` |
| 10, 11, R4, R5 | RF-08 | `PATCH /solicitudes/{solicitud_id}/aceptar`, `/rechazar` y `/finalizar` |
| 12, A, C | RF-09 | `POST /solicitudes/{solicitud_id}/valoracion` (`app/routers/valoraciones.py`) |
| 13, 14 | RF-10 | `GET /solicitudes`, `GET /solicitudes/{solicitud_id}` |

Los pasos que no se ejecutaron durante la prueba se identifican en la sección 4.

## 1. Antes de empezar

1. Tener Docker Desktop abierto y un `.env` creado a partir de `.env.example`, como indica el README (sección «Configuración y ejecución»).
2. Levantar el proyecto desde la carpeta del repositorio:

   ```bash
   docker compose up -d --build
   ```

3. Esperar a que los dos servicios estén en marcha (`docker compose ps`, la base debe figurar `healthy`) y abrir `http://localhost:8000/docs`.
4. La migración inicial crea cuatro categorías activas: Electricidad (`id` 1), Plomería, Carpintería y Pintura. El guion usa Electricidad.

### Cómo se usa Swagger

- Cada ruta se abre con un clic, después **Try it out**, se completa el cuerpo y se toca **Execute**. La respuesta aparece abajo, con el código (201, 200, 409…).
- Las rutas con candado necesitan un token: tocar **Authorize** (arriba a la derecha), pegar el `access_token` del login, **Authorize** y **Close**.
- Para cambiar de usuario: **Authorize → Logout** y pegar el token del otro usuario. En cada paso se indica con qué token trabajar.

### Datos de la demo

Son usuarios ficticios que se crean en el paso 1. No son cuentas reales ni credenciales del proyecto.

| Alias | Email | Contraseña | Rol |
| --- | --- | --- | --- |
| PRO | `pro.demo@example.com` | `demo12345` | `profesional` |
| CLI | `cli.demo@example.com` | `demo12345` | `cliente` |

> `/registro` admite 3 altas por hora desde la misma computadora (después responde 429). Si hay que repetir la demo, reutilizar estos usuarios con `/login` en vez de registrarlos de nuevo, o reiniciar la API con `docker compose restart api`.

Los `id` de los ejemplos (servicio 1, solicitud 1) corresponden a una base recién creada. Si la base ya tenía datos, usar los `id` que devuelve cada respuesta.

## 2. Recorrido principal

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

## 3. Comprobaciones de reglas y permisos (opcionales)

Muestran que la API rechaza lo que no corresponde. Conviene intercalarlas donde indica la columna «Cuándo». Los cuerpos HTTP de A y C fueron adaptados al contrato vigente y por eso incluyen un comentario válido. En la ejecución histórica de `283d641`, el comentario todavía era opcional y el caso A se envió únicamente con `{"puntaje": 5}`. La marca ✅ de A conserva el resultado de esa comprobación histórica, no acredita la ejecución del cuerpo actualizado. Si falta el comentario según el contrato vigente, la API responde 422. Una segunda valoración válida sobre una solicitud ya valorada responde 409. Los resultados registrados corresponden a la ejecución histórica de `283d641`.

| # | Cuándo | Usuario (token) | Acción | Respuesta esperada | Resultado |
| --- | --- | --- | --- | --- | --- |
| A | Después del paso 8 | CLI | `POST /solicitudes/1/valoracion` con `{"puntaje": 5, "comentario": "Buen trabajo"}` | **409** «Solo se puede valorar una solicitud finalizada» | ✅ |
| B | Después del paso 9 | CLI | `PATCH /solicitudes/1/presupuesto` con `{"monto_presupuesto": 1}` | **403** «No tenés permisos para esta acción» (solo el profesional responde) | ✅ |
| C | Después del paso 12 | CLI | `POST /solicitudes/1/valoracion` con `{"puntaje": 4, "comentario": "Segunda valoración"}` | **409** «La solicitud ya fue valorada» | ☐ |
| D | En cualquier momento | sin token (Logout) | `GET /solicitudes` | **401** «Token inválido o vencido» | ☐ |

### Rama de rechazo (opcional)

Hacerla antes del paso 15, porque usa un servicio activo.

| # | Usuario (token) | Acción | Datos | Respuesta esperada | Resultado |
| --- | --- | --- | --- | --- | --- |
| R1 | PRO | `POST /servicios` | `{"titulo": "Reparación de enchufes", "descripcion": "Arreglo de enchufes y llaves de luz", "categoria_id": 1}` | **201**, anotar su `id` | ✅ |
| R2 | CLI | `POST /solicitudes` | `{"servicio_id": <id de R1>, "mensaje": "Tengo dos enchufes que no andan"}` | **201**, `"estado": "pendiente"`; anotar su `id` | ✅ |
| R3 | PRO | `PATCH /solicitudes/{id de R2}/presupuesto` | `{"monto_presupuesto": 90000}` | **200**, `"estado": "presupuestada"` | ✅ |
| R4 | CLI | `PATCH /solicitudes/{id de R2}/rechazar` | sin cuerpo | **200**, `"estado": "rechazada"` | ✅ |
| R5 | PRO | `PATCH /solicitudes/{id de R2}/finalizar` | sin cuerpo | **409** «La solicitud no puede finalizarse en su estado actual» (`rechazada` es final) | ✅ |

## 4. Pasos no ejecutados en la prueba

La ejecución manual se realizó sobre `283d641`. Desde entonces, `main` avanzó hasta `b4f4c32` e incorporó la desactivación administrativa de usuarios (PR #31). Los siguientes pasos no se ejecutaron en esa prueba:

- Editar el perfil profesional es una operación disponible mediante PATCH /perfiles/{perfil_id} para su propietario. No se ejecutó en la revisión histórica.
- Consultar las valoraciones está disponible mediante GET /perfiles/{perfil_id}/valoraciones para usuarios autenticados. No se ejecutó en la revisión histórica.
- Operaciones del administrador dentro del recorrido (pendiente de definición del equipo).

La desactivación administrativa de usuarios (`PATCH /usuarios/{usuario_id}/desactivar`, rol `administrador`) ya está integrada en `main` (PR #31), después de la ejecución manual. No forma parte del recorrido de este guion y no se ejecutó con él.

## 5. Registro de ejecución

| Fecha | Quién ejecuta | Computadora | Commit | Pasos OK | Pasos con error | Observaciones |
| --- | --- | --- | --- | --- | --- | --- |
| 18/12/2026 | Magali Giubi (autora) | Computadora de desarrollo propia, Windows + Docker Desktop | `283d641` | 1 a 15, A, B, R1 a R5 | Ninguno | Base recién creada con `docker compose up -d --build`. C y D no se registraron. Swagger marca como «Undocumented» los 403/409 de algunas rutas (funcionan, pero no están declarados en la documentación). |
| | | | | | | |

No anotar tokens, contraseñas reales ni el contenido del `.env`.

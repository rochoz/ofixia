# Informe de validación local — `feature/demo-data-script`

**Fecha de la validación funcional:** 2026-12-20
**Repositorio:** `https://github.com/rochoz/ofixia`
**Objetivo:** validar localmente la rama remota `origin/feature/demo-data-script` sin implementar funcionalidades ni corregir código. La ruta de trabajo local del validador se omite por privacidad.

| Campo | Valor esperado | Valor obtenido |
|---|---|---|
| SHA validado funcionalmente | `271cec069d31f2cc4368dc71390c0cd362fb91f2` | ✅ `271cec069d31f2cc4368dc71390c0cd362fb91f2` |
| HEAD actual del PR auditado | `d0ad3518fde10d5a84c9621b711dfabcf02e4dc0` | ✅ `d0ad3518fde10d5a84c9621b711dfabcf02e4dc0` |
| SHA base (`main`) | `2972e0805f1073214a8f4e3922bf6d8c81d90562` | ✅ `2972e0805f1073214a8f4e3922bf6d8c81d90562` |
| Archivos del diff validados (base ↔ `271cec0`) | `scripts/preparar_datos_demo.py`, `docs/guion-demo.md` | ✅ exactamente esos 2 |
| Archivos del diff en el HEAD auditado (base ↔ `d0ad351`) | los anteriores + `informe.md` | ✅ 3 archivos |
| Cambio posterior a la validación (`271cec0` → `d0ad351`) | exclusivamente documental | ✅ solo se agregó `informe.md` |

---

## 1. Estado inicial del repositorio

- Rama: `main` @ `2972e08` (sincronizada con `origin/main`).
- Sin stash, sin cambios modificados.
- Contenedores existentes: 6 (`ofixia-api-1`, `ofixia-migrate-1`, `ofixia-db-1`, `ofixia-test-db-test-1`, `ofixia-db-test`, `integrador-app-1`), **todos detenidos**.
- Volúmenes/redes ajenos identificados (`ofixia_postgres_data`, `ofixia-test_*`, `integrador_default`, `minikube`) y **no tocados**.
- Versiones: Python 3.12.6 (también disponible 3.13), Docker 29.10.1, Docker Compose v5.8.1.

## 2. Rama y SHA obtenidos

- `git fetch origin` ejecutado y SHA verificados contra los esperados (tabla superior). ✅
- `merge-base(main, feature/demo-data-script)` = `2972e08` = SHA base esperado. ✅
- Rama local creada de forma segura:

```bash
git switch -c feature/demo-data-script --track origin/feature/demo-data-script
```

- HEAD de la rama durante la validación funcional: `271cec0`, con sus 2 commits:
  - `0f04dec` feat(scripts): datos reproducibles para la demo y guion actualizado (6.3)
  - `271cec0` fix(scripts): validar URL base y respuestas sin JSON; reforzar advertencia de down -v
- Con posterioridad a esa validación se incorporó el commit `d0ad351` (`Informe`), que agrega este documento. El HEAD auditado del PR es `d0ad351`; el script y el guion permanecen idénticos a `271cec0`.

## 3. Confirmación de que `main` no fue modificada

- `git rev-parse main` = `2972e0805f1073214a8f4e3922bf6d8c81d90562` (idéntico al inicio). ✅
- Durante la sesión de validación funcional no hubo merge, rebase, commit ni push en ninguna rama. El commit `d0ad351` es posterior a esa sesión y solo incorpora este informe.

## 4. Confirmación de que los cambios locales fueron preservados

- `git status --short` final = idéntico al inicial ✅
- Ningún archivo del repositorio fue modificado por la validación funcional sobre `271cec0`. ✅ El cambio documental posterior está registrado en `d0ad351`.

## 5. Archivos incluidos en el diff

Alcance de la validación funcional (base ↔ `271cec0`), exclusivamente los 2 esperados:

| Archivo | Cambio |
|---|---|
| `scripts/preparar_datos_demo.py` | +481 (archivo nuevo) |
| `docs/guion-demo.md` | +164 / −42 |

En el HEAD auditado (`d0ad351`) se suma `informe.md` (+179). El cambio posterior a `271cec0` fue exclusivamente documental: no modificó el script ni el guion.

## 6. Resultados de Ruff y formato

Ejecutados con **Python 3.12** (`ruff==0.11.2`, versión exacta de `requirements.txt`):

| Comando | Resultado |
|---|---|
| `ruff check .` | ✅ **All checks passed** (exit 0) |
| `ruff format --check .` | ⚠️ exit 1: 18 archivos "would reformat" — **ninguno pertenece al diff**; `scripts/preparar_datos_demo.py` → *1 file already formatted* ✅ |
| `git diff --check main...271cec0` | ✅ exit 0 (sin conflictos ni problemas de whitespace) |

Los mismos 18 archivos ya fallaban en `main` (verificado en un worktree temporal, ya eliminado): el fallo de formato es **preexistente**, no introducido por la rama.

## 7. Contenedores, puertos y aislamiento utilizado

- Proyecto Compose exclusivo: **`ofixia-demo-validation`**.
- Compose **temporal fuera del repositorio** (el `docker-compose.yml` versionado no fue modificado); la ruta exacta se omite por privacidad.
- Puertos de host alternativos, verificados libres antes de asignar:
  - **8001** → API (8000 en contenedor)
  - **5433** → PostgreSQL (5432 en contenedor)
- Red propia: `ofixia-demo-validation_net`
- Volumen propio: `ofixia-demo-validation_postgres_data`
- Los 6 contenedores preexistentes **no se reutilizaron ni se detuvieron** (mismos estados que en la inspección inicial).

## 8. Resultado de PostgreSQL y migraciones

1. `db` → **healthy** (pg_isready) ✅
2. `migrate` → **exit 0** ✅, ejecutó `Running upgrade -> 20261212_01` (schema inicial + seed de admin/categorías) sobre base vacía.
3. API → **disponible**: `GET /docs` y `GET /openapi.json` = **200** ✅
4. Revisión de Alembic: `alembic current` = **`20261212_01 (head)`** = `alembic heads` ✅
5. Conexión API → PostgreSQL ✅ (login, lectura y escritura funcionales).
6. Tablas creadas: `usuarios`, `categorias`, `perfiles_profesionales`, `servicios`, `solicitudes`, `valoraciones`, `alembic_version`.

## 9. Resultado de los doce pasos del script

Ejecutado con `py -3.12 scripts/preparar_datos_demo.py`, con `OFIXIA_DEMO_PASSWORD` generada en la sesión (no mostrada ni registrada) y `OFIXIA_DEMO_BASE_URL=http://localhost:8001`.

**Código de salida: 0** ✅ — **12/12 pasos OK** ✅:

| # | Paso | # | Paso |
|---|---|---|---|
| 1 | Registro del cliente (id 2) | 7 | Solicitud creada (id 1, pendiente) |
| 2 | Registro del profesional (id 3) | 8 | Presupuesto enviado (presupuestada) |
| 3 | Sesión iniciada con los dos usuarios | 9 | Presupuesto aceptado (aceptada) |
| 4 | Perfil creado y actualizado (id 1) | 10 | Solicitud finalizada (**finalizada**) |
| 5 | Servicio publicado (id 1) | 11 | Valoración creada (id 1) |
| 6 | El cliente encuentra el servicio | 12 | La valoración figura en el perfil |

**Identificadores generados:**

- Categoría: `Electricidad` (id 1)
- Cliente (CLI): `cli.demo.20261220234643ff50@example.com` (id 2)
- Profesional (PRO): `pro.demo.20261220234643ff50@example.com` (id 3)
- Perfil del PRO: id 1 — "Juan Electricista, Posadas"
- Servicio: id 1 — "Instalación eléctrica 20261220234643ff50"
- Solicitud: id 1 — estado finalizada
- Valoración: id 1 — puntaje 5

**Ausencia de secretos en la salida:** ✅ no se imprimieron contraseñas, hashes ni tokens (la línea de resumen usa el placeholder `la de OFIXIA_DEMO_PASSWORD`).

## 10. Verificación funcional (mismas llamadas que Swagger UI, sobre `http://localhost:8001`)

- ✅ **Login con el usuario cliente creado** → token emitido.
- ✅ `GET /solicitudes/1` como cliente → **`estado=finalizada`**, `cliente_id=2`, `servicio_id=1`.
- ✅ `GET /perfiles/1/valoraciones` → **count=1**, puntaje 5, comentario "Excelente trabajo, muy prolijo".
- ✅ **Login con el usuario profesional** → token emitido.
- ✅ `GET /solicitudes/1` como profesional → `estado=finalizada` (solicitud de su servicio).

Se ejecutaron **exactamente tres comprobaciones negativas** sobre el escenario creado por el script:

- ✅ `GET /solicitudes/1` sin token → **401**.
- ✅ Cliente intenta `PATCH /solicitudes/1/finalizar` → **403**.
- ✅ Profesional intenta `PATCH /solicitudes/1/aceptar` (no es el cliente dueño) → **403**.

Estas tres comprobaciones **no constituyen una verificación exhaustiva de todo el sistema de permisos**. De los escenarios complementarios del guion (`A` a `E` y `R`) no se ejecutaron `A`, `B`, `C`, `E` ni `R`; el caso `D` se cubrió de forma equivalente con la comprobación de 401 sobre `/solicitudes/1`, no con `GET /solicitudes`. Ver §11.6.

Aclaración: los endpoints de transición de estado usan **PATCH**, no POST (un intento con POST devolvió 405, comportamiento correcto de FastAPI).

## 11. Incidencias y limitaciones

1. **Cupo de registro consumido:** en un intento de escenario complementario, un `POST /registro` devolvió 200, creando un usuario extra (`otro.limit@example.com`) y agotando `RATE_LIMIT_REGISTRO=3/hour` en este entorno aislado. No afecta el recorrido principal (ya completado). No se pueden hacer más registros en este stack sin reiniciar el contenedor de la API.
2. **Contraseña de verificación:** la contraseña original se generó y borró de la sesión; para verificar los logins se aplicó una contraseña nueva **solo a los usuarios del aislamiento** (script temporal fuera del repositorio, `hashes_actualizados=3`, incluyendo el usuario extra).
3. **Contraseña de la BD local expuesta en un traceback:** el primer intento de conexión falló porque psycopg no acepta la URL en formato SQLAlchemy (`postgresql+psycopg://`) y el mensaje de error mostró el valor de `DATABASE_URL` de `.env` (credencial de desarrollo local). No se conserva el mensaje completo ni ningún fragmento del valor en este informe; no afecta al repositorio y conviene rotarla si se considera sensible.
4. **`ruff format --check` falla en 18 archivos preexistentes en `main`** (ninguno de esta rama) — deuda existente, no introducida por el cambio.
5. **Instalaciones locales:** `ruff==0.11.2` y `httpx==0.28.1` (versiones exactas de `requirements.txt`) se instalaron en el intérprete `py -3.12` del sistema; el `.venv` del repositorio usa Python 3.13.2.
6. **Escenarios complementarios no ejecutados:** `A`, `B`, `C`, `E` y `R` del guion; el caso `D` se cubrió solo de forma equivalente con `GET /solicitudes/1` sin token (§10). Además, el cupo de registro estaba agotado (inc. 1), por lo que no se realizaron nuevas altas. La validación de permisos se limitó a las tres comprobaciones negativas registradas y no fue exhaustiva.
7. **Restricciones respetadas durante la validación:** no se abrió PR, no hubo merge, commit ni push en esa sesión; no se modificaron backend, contratos ni archivos fuera de alcance (los únicos archivos creados por la validación fueron temporales). El commit posterior `d0ad351` incorpora este informe y no cambia código.

## 12. Recursos Docker creados y comandos seguros de limpieza

Recursos creados **exclusivamente** para esta validación (no eliminados automáticamente):

- Contenedores: `ofixia-demo-validation-api-1` (Up, :8001), `ofixia-demo-validation-db-1` (healthy, :5433), `ofixia-demo-validation-migrate-1` (Exited 0)
- Volumen: `ofixia-demo-validation_postgres_data`
- Red: `ofixia-demo-validation_net`

Comandos para detener o eliminarlos posteriormente:

```powershell
# Sustituir <compose-temp> y <env-local> por las rutas reales del entorno del validador.
# Detener (conserva los datos):
docker compose -p ofixia-demo-validation `
  -f "<compose-temp>" `
  --env-file "<env-local>" stop

# Eliminar contenedores y red (conserva el volumen):
docker compose -p ofixia-demo-validation `
  -f "<compose-temp>" `
  --env-file "<env-local>" down

# Eliminar también el volumen de datos del aislamiento (SOLO este proyecto):
docker volume rm ofixia-demo-validation_postgres_data

# Borrar los archivos temporales de validación (ruta omitida aquí):
# Remove-Item -Recurse "<directorio-temporal>"
```

> ⚠️ **Nunca** ejecutar `docker compose down -v` sobre el proyecto habitual (`ofixia`): borraría el volumen `ofixia_postgres_data`.

---

## Conclusión

La validación funcional se realizó sobre `271cec0`: pasa `ruff check .` y `git diff --check`, el stack aislado levanta con PostgreSQL healthy y migraciones correctas, y el script completa los 12 pasos con código de salida 0, verificándose el estado `finalizada` y las valoraciones. La validación de permisos se limitó a tres comprobaciones negativas (§10) y no fue exhaustiva (§11.6).

El HEAD auditado `d0ad351` incorpora únicamente `informe.md`. El script y `docs/guion-demo.md` son byte-idénticos a `271cec0`, por lo que **no se repitió la validación funcional** después de agregar este documento.

**La decisión de aprobar la rama corresponde al responsable técnico.**

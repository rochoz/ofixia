# Fixtures de testing (Tarea 2.8)

## Uso rápido

- `client`: `TestClient(app)` sin usuario simulado (útil para rutas públicas o validar `401`).
- `client_as(rol, usuario=None)`: reemplaza `app.core.dependencies.get_current_user` vía `app.dependency_overrides` para los tres roles (`administrador`, `profesional`, `cliente`). Limpia los overrides automáticamente al finalizar cada prueba.
- `db_session`: sesión SQLAlchemy aislada en una transacción que hace `rollback` al terminar cada test. Requiere `TEST_DATABASE_URL` apuntando a una base PostgreSQL **distinta** de `DATABASE_URL` (por ejemplo `localhost:5433` con `docker-compose.test.yml`). Si `TEST_DATABASE_URL` no está definida, el test se omite (`skip`) para no tocar la base de desarrollo.
- `client_with_db`: `TestClient` que inyecta `db_session` en `app.db.session.get_db`.

## Limitaciones

`client_as` **no** prueba autenticación real: no valida JWT, firma, expiración, hashing bcrypt, `/login` ni rate limiting. Eso se cubre una vez integradas las tareas 3.13, 4.1 y 4.2.

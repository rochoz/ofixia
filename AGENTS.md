# AGENTS.md — Ofixia

## 1. Propósito del proyecto

Ofixia es una API REST de marketplace de servicios profesionales orientada a conectar clientes con trabajadores independientes de Misiones, Argentina.

El sistema permite que los profesionales publiquen servicios, los clientes soliciten presupuestos y ambas partes gestionen las solicitudes hasta su finalización. Los clientes pueden valorar los trabajos finalizados.

El proyecto se desarrolla como trabajo integrador de Python Backend.

**Objetivo principal:** implementar un MVP funcional que cumpla los requisitos funcionales y no funcionales establecidos en el documento SRS oficial.

## 2. Jerarquía de documentación

Antes de implementar cualquier funcionalidad, consultar la documentación del repositorio.

La jerarquía de autoridad es:

1. **SRS oficial:** fuente de verdad para requisitos, reglas de negocio y alcance.
2. **Roadmap MVP:** planificación, responsables, cronograma y organización del desarrollo.
3. **AGENTS.md:** convenciones técnicas y reglas de trabajo para desarrolladores y agentes de IA.

Si existe una contradicción entre documentos, prevalece el SRS.

No inventar requisitos ni modificar el alcance del proyecto para facilitar una implementación.

Si una decisión técnica necesaria no está definida, informar la incertidumbre y solicitar confirmación antes de introducir cambios estructurales.

## 3. Stack tecnológico obligatorio

- Python 3.12.
- FastAPI.
- PostgreSQL.
- Docker y Docker Compose.
- SQLAlchemy 2.0.
- Alembic.
- Pydantic.
- Pydantic Settings.
- bcrypt para hashing de contraseñas.
- JWT para autenticación.
- Ruff para análisis y formato de código.
- Pytest para pruebas automatizadas.

Se pueden incorporar dependencias adicionales cuando sean necesarias, estén justificadas y sean compatibles con el proyecto.

No agregar dependencias innecesarias.

## 4. Arquitectura y organización

Respetar la estructura existente del repositorio.

Estructura de referencia:

```text
proyecto/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   ├── db/
│   │   ├── base.py
│   │   └── session.py
│   ├── models/
│   ├── schemas/
│   ├── routers/
│   └── services/
├── alembic/
├── tests/
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── requirements.txt
├── .env.example
├── .gitignore
├── AGENTS.md
└── README.md
```

Responsabilidades generales:

- `main.py`: inicialización de FastAPI y registro de routers.
- `core/`: configuración, seguridad y componentes transversales.
- `db/`: configuración de conexión, sesiones y base declarativa.
- `models/`: modelos ORM de SQLAlchemy.
- `schemas/`: esquemas Pydantic para validación y serialización.
- `routers/`: endpoints y definición de rutas HTTP.
- `services/`: lógica de negocio que no debe quedar mezclada con los endpoints.
- `alembic/`: migraciones de base de datos.
- `tests/`: pruebas automatizadas.

No crear estructuras alternativas ni duplicar responsabilidades sin justificación y coordinación.

## 5. Modelo de datos y base de datos

El modelo de datos debe respetar las entidades y relaciones establecidas en el SRS:

- Usuario.
- PerfilProfesional.
- Categoria.
- Servicio.
- Solicitud.
- Valoracion.

Reglas obligatorias:

- Utilizar SQLAlchemy 2.0.
- Definir relaciones y claves foráneas correctamente.
- Respetar las restricciones de integridad.
- Evitar duplicación de información.
- Respetar la propiedad de los recursos.
- No introducir campos, relaciones o restricciones que contradigan el SRS.
- No agregar restricciones UNIQUE o reglas de negocio no acordadas.
- No utilizar `Base.metadata.create_all()` para crear tablas.
- Toda modificación estructural debe gestionarse mediante Alembic.

### Migraciones

- Las migraciones deben estar versionadas.
- No modificar migraciones compartidas o ya integradas sin coordinación.
- No generar migraciones sin revisar previamente los modelos y el estado de la rama principal.
- Evitar múltiples ramas que generen migraciones incompatibles.
- Antes de crear una migración, comprobar las migraciones existentes.
- La aplicación debe poder iniciar con la base de datos vacía mediante el procedimiento definido en Docker Compose.

**Responsable de coordinación de infraestructura y migraciones:** Santiago Gimenez.

Los cambios en modelos deben coordinarse con el responsable de la entidad correspondiente y con quien administra las migraciones.

## 6. Reglas de negocio y permisos

El sistema contempla tres roles:

### Administrador

Puede:

- Crear, editar y desactivar categorías.
- Desactivar usuarios.
- Desactivar servicios.

No puede:

- Solicitar presupuestos.
- Valorar trabajos.

### Profesional

Puede:

- Editar su propio perfil profesional.
- Publicar servicios.
- Editar y desactivar sus propios servicios.
- Responder solicitudes recibidas.
- Establecer montos de presupuesto.
- Proponer fechas de reunión.
- Marcar como finalizadas las solicitudes aceptadas.

No puede:

- Modificar perfiles o servicios de otros profesionales.
- Responder solicitudes de servicios ajenos.
- Valorar sus propios servicios o trabajos.

### Cliente

Puede:

- Buscar servicios.
- Consultar información de profesionales y valoraciones.
- Solicitar presupuestos.
- Aceptar o rechazar presupuestos.
- Valorar solicitudes propias finalizadas.

No puede:

- Publicar servicios.
- Consultar solicitudes de otros clientes.
- Valorar solicitudes ajenas.
- Valorar solicitudes que no estén finalizadas.

### Regla crítica: autorización

No alcanza con comprobar el rol del usuario.

También se debe comprobar la propiedad del recurso.

Ejemplos:

- Un profesional solo puede editar sus propios servicios.
- Un profesional solo puede responder solicitudes relacionadas con sus servicios.
- Un cliente solo puede aceptar, rechazar o valorar sus propias solicitudes.
- Un usuario no puede acceder a información privada de solicitudes ajenas.

No confiar en identificadores enviados por el cliente sin validar su pertenencia.

## 7. Estados de las solicitudes

Los estados definidos para Solicitud son:

- `pendiente`
- `presupuestada`
- `aceptada`
- `rechazada`
- `finalizada`

Transiciones permitidas:

```text
pendiente
    |
    v
presupuestada
    |
    +------> aceptada
    |            |
    |            v
    |        finalizada
    |
    +------> rechazada
```

Reglas:

- El profesional propietario del servicio puede responder una solicitud pendiente.
- El cliente propietario puede aceptar o rechazar un presupuesto.
- El profesional propietario puede finalizar una solicitud aceptada.
- `rechazada` y `finalizada` son estados terminales.
- No permitir transiciones arbitrarias.
- Centralizar la validación de transiciones en la lógica de negocio.
- Una transición inválida debe producir un error HTTP apropiado, preferentemente `409 Conflict`.

No implementar cambios de estado mediante asignaciones indiscriminadas desde los endpoints.

## 8. Convenciones para la API

Los endpoints deben respetar las siguientes pautas:

- Utilizar métodos HTTP según su semántica.
- Mantener una separación clara entre routers, schemas, modelos y servicios.
- Validar los datos de entrada mediante Pydantic.
- Utilizar códigos HTTP adecuados.
- Evitar exponer información sensible.
- No devolver contraseñas ni hashes en las respuestas.
- Mantener respuestas consistentes.
- Documentar comportamientos relevantes mediante descripciones y esquemas de FastAPI.

Antes de implementar un endpoint, verificar su contrato:

1. Método HTTP.
2. Ruta.
3. Rol autorizado.
4. Datos de entrada.
5. Respuesta esperada.
6. Errores posibles.
7. Validaciones de propiedad.

No inventar rutas o contratos definitivos si todavía no fueron acordados.

## 9. Autenticación y seguridad

La autenticación debe respetar el SRS.

Reglas obligatorias:

- Hashear contraseñas con bcrypt.
- Utilizar JWT para autenticar rutas protegidas.
- No almacenar contraseñas en texto plano.
- No incluir secretos en el código.
- Utilizar variables de entorno mediante Pydantic Settings.
- Aplicar rate limiting a `/login` y `/registro`.
- Validar usuarios activos.
- Validar roles y permisos.
- No confiar en información de identidad o permisos enviada por el cliente.

El administrador no debe poder registrarse públicamente mediante el flujo normal de registro.

Su creación debe realizarse mediante el procedimiento administrativo definido para el proyecto.

## 10. Configuración y variables de entorno

Toda configuración sensible o dependiente del entorno debe gestionarse mediante variables de entorno.

Ejemplos:

- `DATABASE_URL`
- `SECRET_KEY`
- `ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`

Reglas:

- No hardcodear credenciales.
- No subir archivos `.env` al repositorio.
- Mantener actualizado `.env.example`.
- No incluir secretos reales en ejemplos, documentación o logs.
- No cambiar nombres de variables sin coordinarlo con el responsable de infraestructura.

## 11. Docker y ejecución

El proyecto debe poder iniciarse mediante:

```bash
docker compose up -d --build
```

El proceso debe garantizar el orden correcto:

1. PostgreSQL inicia.
2. PostgreSQL alcanza un estado saludable.
3. Se ejecutan las migraciones Alembic.
4. La API inicia cuando las migraciones terminan correctamente.

No asumir que iniciar el contenedor de PostgreSQL significa que la base está lista para recibir conexiones.

No modificar Dockerfile, docker-compose.yml o la configuración de base de datos sin coordinarlo con el responsable de infraestructura.

La solución final debe poder ejecutarse desde un clon limpio del repositorio.

## 12. Calidad y pruebas

Antes de considerar terminada una tarea:

- Verificar que el código sea sintácticamente válido.
- Ejecutar las pruebas correspondientes.
- Ejecutar Ruff.
- Revisar imports y dependencias.
- Comprobar que no se introdujeron cambios ajenos a la tarea.
- Verificar compatibilidad con la arquitectura existente.

Comando obligatorio:

```bash
ruff check .
```

No afirmar que una prueba fue ejecutada si realmente no se ejecutó.

Si no fue posible ejecutar una prueba por falta de dependencias, configuración o infraestructura, indicarlo expresamente.

Las pruebas deben cubrir, según corresponda:

- Casos exitosos.
- Datos inválidos.
- Usuarios no autenticados.
- Roles no autorizados.
- Acceso a recursos ajenos.
- Transiciones de estado inválidas.
- Recursos desactivados o inexistentes.

No limitar las pruebas a verificar respuestas HTTP exitosas.

## 13. Git y colaboración

Reglas obligatorias:

- Trabajar en ramas independientes.
- No desarrollar directamente sobre `main`.
- Realizar commits descriptivos.
- Mantener los cambios acotados a una funcionalidad.
- Integrar cambios mediante Pull Requests.
- Revisar conflictos antes de solicitar integración.
- Ejecutar las verificaciones correspondientes antes de abrir un PR.
- No sobrescribir cambios de otros integrantes.

Antes de modificar un archivo compartido, comprobar si existen cambios recientes en la rama principal.

Archivos especialmente sensibles:

- `app/main.py`
- `app/models/`
- `app/db/`
- `app/core/config.py`
- `app/core/security.py`
- `alembic/`
- `docker-compose.yml`

Los cambios en estos archivos deben coordinarse con sus responsables.

## 14. Reglas específicas para agentes de IA

Todo agente de IA que trabaje en este repositorio debe cumplir estas instrucciones.

### Antes de modificar código

1. Leer este archivo.
2. Inspeccionar la estructura actual del proyecto.
3. Revisar los archivos relacionados con la tarea.
4. Consultar el SRS cuando la tarea involucre requisitos o reglas de negocio.
5. Comprobar si la funcionalidad ya existe.
6. Identificar dependencias y archivos compartidos que podrían verse afectados.

No asumir que el repositorio está en el estado esperado.

### Durante la implementación

- Implementar únicamente el alcance solicitado.
- Respetar la arquitectura existente.
- Reutilizar componentes y funciones existentes.
- No duplicar lógica.
- No cambiar contratos públicos sin autorización.
- No agregar funcionalidades fuera del SRS.
- No eliminar código de otros integrantes.
- No modificar archivos ajenos a la tarea sin justificación.
- No ocultar errores mediante excepciones genéricas.
- No dejar código de prueba o depuración innecesario.
- No instalar dependencias sin justificarlo.
- No generar migraciones automáticamente sin revisar su impacto.

### Al finalizar

El agente debe informar:

1. **Resumen:** qué implementó.
2. **Archivos:** cuáles creó y modificó.
3. **Requisitos:** qué RF o RNF cubrió.
4. **Decisiones:** qué decisiones técnicas tomó.
5. **Pruebas:** cuáles ejecutó y sus resultados.
6. **Pendientes:** qué problemas o limitaciones quedan.
7. **Integración:** qué debe revisar otro integrante antes de integrar el cambio.

Si detecta una contradicción, un problema arquitectónico o una decisión que afecta a otros módulos, debe detenerse y comunicarlo antes de continuar.

### Restricción importante

El agente no tiene autorización para redefinir la arquitectura, el modelo de datos, las reglas de negocio o los contratos compartidos por iniciativa propia.

Puede proponer mejoras, pero debe separarlas de la implementación solicitada y esperar aprobación cuando afecten decisiones comunes.

## 15. Alcance excluido del MVP

No implementar funcionalidades que el SRS identifica como fuera de alcance:

- Pagos en línea.
- Chat en tiempo real.
- Mapas o geolocalización.
- Fotografías.
- Notificaciones por correo electrónico.
- Notificaciones por WhatsApp.

No agregar estas funcionalidades aunque una IA las sugiera como mejoras.

El objetivo es cumplir el MVP, no ampliar el producto.

## 16. Criterio de finalización

Una funcionalidad se considera terminada únicamente cuando:

- Cumple el requisito correspondiente del SRS.
- Respeta los permisos y reglas de negocio.
- Está integrada con la arquitectura existente.
- Tiene pruebas apropiadas.
- No rompe funcionalidades existentes.
- Cumple las convenciones del proyecto.
- Fue revisada antes de integrarse a `main`.

El código generado por IA no se considera automáticamente correcto.

**La responsabilidad final sobre la calidad, seguridad y funcionamiento del código corresponde al integrante que lo presenta para integración.**
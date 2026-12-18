# Etapa 5 — Integración de extremo a extremo y auditoría

**Fuente de planificación:** Roadmap MVP v3.0, §§5.4, 4.5, 8–10. **Fuente de requisitos:** SRS, §§2.1, 3, 4 y 7. La autoridad del SRS prevalece. `AGENTS.md` y los contratos publicados orientan el trabajo técnico, pero no amplían requisitos.

## Propósito y condición de entrada

Comprobar que la aplicación integrada funciona de extremo a extremo, auditar calidad/configuración, completar documentación y probar el proyecto en otra computadora. La dependencia común es **4.14**: cierre e integración de RF-01 a RF-10 en `main` con sus pruebas.

> **Aclaración de baseline:** el párrafo siguiente conserva, sin reescribirlo, el estado observado en el commit histórico `e303ce567bfdb0d18ca90c49bc41323ce448d98b` como registro de la condición de entrada de estas guías. El commit de referencia vigente es `d4e12ecfbf7945dbcbf057c8a4a65fc89e7393d5` (merge de la PR #23, RF-08). Las funcionalidades, el estado de las pruebas y los bloqueos actualizados se documentan en [estado-actual.md](estado-actual.md). La sección «Bloqueos conocidos» de más abajo describe el commit histórico, no el estado actual.

Estado inicial observado en `origin/main` `e303ce567bfdb0d18ca90c49bc41323ce448d98b` (17/12/2026): RF-03 creación de perfil implementada, edición pendiente; RF-04 alta/edición de servicios implementadas, desactivación pendiente; RF-05 búsqueda y consulta de valoraciones pendientes; RF-06 creación de solicitudes implementada; RF-07 respuesta con presupuesto implementada; RF-08 operaciones HTTP de aceptar/rechazar/finalizar pendientes; RF-09 endpoint de valoración pendiente; RF-10 solicitudes propias implementado. Estos son estados observados en ese commit, no garantías sobre commits posteriores. La auditoría no verificó el hito 4.14; no declarar cumplida la condición de entrada mientras falten dependencias.

## Relación con requisitos

- **RF-01–RF-10:** cubiertos por integración, pruebas de flujo y permisos según alcance de cada tarea.
- **RNF-06:** configuración por entorno, sin valores sensibles hardcodeados (5.6).
- **RNF-07:** `ruff check .` limpio (5.5).
- **RNF-08:** Compose desde cero con base, migración y API (5.8).
- La aceptación final del SRS también exige todos los RNF, RF, ejecución en otra computadora y README suficiente (SRS §7); la etapa 5 no debe declarar por sí sola la entrega final.

## Tareas

| ID | Nombre | Responsable / apoyo | Dependencias |
|---|---|---|---|
| [5.1](5.1-integracion-final.md) | Integración final: revisar `app/main.py`, formato de errores y schemas compartidos; resolver conflictos | Santiago Gimenez / Todos | 4.14 |
| [5.2](5.2-prueba-e2e.md) | Prueba E2E automatizada del flujo completo con tres roles y tokens reales | Ezequiel Prestes / Magali Giubi (guion manual equivalente 5.10) | 4.14 |
| [5.3](5.3-pruebas-reglas-negocio.md) | Pruebas de permisos y propiedad con dos usuarios por rol | Constanza Mondadori / Michel Garay (revisa cobertura) | 4.14 |
| [5.4](5.4-matriz-permisos.md) | Matriz de permisos endpoint × rol: pruebas de 401, 403 y 404 sobre todos los endpoints | Michel Garay / Constanza Mondadori | 4.14 |
| [5.5](5.5-ruff-global.md) | RNF-07: ejecutar `ruff check .` sobre todo el código | Todos / Santiago ejecuta verificación global | 4.14 |
| [5.6](5.6-auditoria-configuracion.md) | RNF-06: comprobar valores hardcodeados y completar `.env.example` | Michel Garay / Santiago Gimenez | 4.14 |
| [5.7](5.7-readme-completo.md) | README completo: Michel ensambla; Santiago redacta infraestructura y cada integrante su módulo | Michel Garay / Santiago (infraestructura), todos (sus módulos) | 4.14 |
| [5.8](5.8-compose-desde-cero.md) | RNF-08: Docker Compose desde cero | Santiago Gimenez / — | 5.1 |
| [5.9](5.9-prueba-otra-computadora.md) | Prueba en otra computadora n.º 2 (completa) | Magali Giubi / Constanza Mondadori | 5.7, 5.8 |
| [5.10](5.10-guion-demo.md) | Guion manual del flujo completo para la demo (paso, usuario, rol y respuesta esperada) | Magali Giubi / Ezequiel Prestes | 4.14 |

## Orden recomendado

1. Confirmar 4.14 y su estado real; identificar bloqueos de funcionalidades y contratos (5.1).
2. Resolver dependencias pendientes y acordar contratos antes de pruebas que los requieran.
3. Preparar matriz de reglas y pruebas automatizadas (5.3–5.4); preparar guion E2E y manual (5.2, 5.10) cuando el flujo esté disponible.
4. Auditar configuración y README (5.6–5.7); ejecutar Ruff global (5.5).
5. Validar Compose en entorno descartable (5.8), luego README y flujo en equipo externo (5.9).

El orden es una propuesta de coordinación compatible con las dependencias explícitas del Roadmap; no cambia responsables ni dependencias oficiales.

## Bloqueos conocidos

- La condición 4.14 no está acreditada en el commit de referencia: RF-05, RF-08 y RF-09 están incompletos; RF-03 edición y RF-04 desactivación también faltan.
- Contratos HTTP de búsqueda/consulta de valoraciones, aceptar/rechazar/finalizar, valoración y desactivaciones no están todos aprobados en los contratos publicados.
- La prueba E2E (5.2) y el guion ejecutable (5.10) deben detenerse en pasos que dependan de esas operaciones.
- El Roadmap §4.5 enumera reglas de negocio para 5.3; usar esa lista exacta, sin inferir casos adicionales. La política 401/403/404 se toma del contrato de seguridad publicado y de cada contrato funcional aplicable.
- El criterio de búsqueda de URLs, secretos y credenciales de 5.6 requiere delimitación antes de clasificar hallazgos.
- `docker compose down -v` destruye volúmenes. Solo puede ejecutarse en entorno descartable.

## Reglas generales

- SRS > Roadmap > `AGENTS.md` > contratos publicados. Las guías locales no publicadas son material auxiliar, no acuerdos.
- No inventar rutas, métodos, payloads, respuestas o códigos; no alterar contratos, modelos congelados ni migraciones sin autorización y coordinación.
- Archivos autorizados son los enumerados en cada guía; respetar los archivos compartidos restringidos.
- No ampliar alcance ni incorporar dependencias sin justificación y aprobación.
- Si una dependencia o decisión bloqueante falta, detener solo la parte afectada y reportar el bloqueo.
- No declarar pruebas exitosas sin ejecutarlas; informar comandos, commit y resultados reales.
- Trabajar en rama y PR según `AGENTS.md`; no hacer commit, push o merge sin autorización.

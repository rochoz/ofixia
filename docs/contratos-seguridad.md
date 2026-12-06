# Contrato de seguridad

Basado en Roadmap v3.0 (2.4/2.8), SRS y `AGENTS.md`. Especifica acuerdos y pendientes; no afirma implementación completa.

## Registro y login
- Rutas previstas: `/registro` y `/login`; métodos, cuerpos completos, respuestas y firmas: **PENDIENTE DE DEFINICIÓN** si no constan en el contrato acordado por Michel.
- Registro público solo Cliente o Profesional; Administrador se crea por procedimiento administrativo, nunca por auto-registro.
- Email duplicado se rechaza; código exacto debe confirmarse (409 aparece en códigos a acordar en Roadmap).
- Password almacenado solo con bcrypt, nunca devolver hash.
- Login verifica credenciales. Código para credencial inválida: **PENDIENTE DE DEFINICIÓN**.
- Rate limiting requerido en ambas rutas; responder 429. Nombres/valores de límites: **PENDIENTE DE DEFINICIÓN**.

## JWT y dependencias
JWT protege rutas. Roadmap prevé identidad/rol y expiración; claims, algoritmo, formato bearer y política: **PENDIENTE DE DEFINICIÓN** contra contrato de Michel.

- `get_current_user`: valida token, recupera usuario y verifica que esté activo. La ubicación e identidad estable de la dependencia, el objeto de usuario que devuelve y cómo reemplazar esa misma dependencia mediante `app.dependency_overrides` deben quedar descritos en el contrato confirmado por Michel. Mientras no estén confirmados: **PENDIENTE DE DEFINICIÓN — confirmar Michel**; no inventar una firma ni tratar una identidad supuesta como aprobada.
- `require_role(*roles)`: depende del usuario autenticado y restringe roles. Firma estable según Roadmap; no cambiar sin avisar al equipo.
- Autorización por rol no reemplaza propiedad del recurso. Verificar pertenencia donde se resuelve el recurso; no confiar en IDs enviados por cliente.
- Auth real llega en H3 (14/12). Antes, fixtures como `client_as(rol, usuario)` pueden reemplazar la dependencia confirmada mediante `app.dependency_overrides` y devolver el objeto de usuario acordado con el rol solicitado. Esto permite probar los roles sin JWT real. La ubicación/identidad y objeto devuelto deben confirmarse por Michel antes de fijar el override; si siguen pendientes, 2.8 no debe tratarlos como una interfaz aprobada.

## Matriz SRS
| Rol | Permitido | Límites |
|---|---|---|
| Administrador | Crear/editar/desactivar categorías; desactivar usuarios y servicios. | No solicitar presupuesto ni valorar. Sin auto-registro público. |
| Profesional | Crear/editar perfil propio; publicar/editar/desactivar sus servicios; responder solicitudes recibidas, presupuestar, proponer fecha y finalizar aceptadas. | No modificar perfil/servicio ajeno, responder solicitud de servicio ajeno ni valorarse a sí mismo. |
| Cliente | Buscar/consultar servicios, profesionales y valoraciones; solicitar presupuesto; aceptar/rechazar; valorar solicitud propia finalizada. | No publicar; no consultar solicitudes ajenas ni valorar ajenas/no finalizadas; una sola valoración. |

## Respuestas y configuración
Ruta protegida sin token válido: **401**. Usuario autenticado con rol incorrecto: **403**. Token inválido/vencido: 401 según QA-02 del Roadmap. Otros casos (inactivo, inexistente, recurso ajeno, credenciales inválidas) y política 403/404: **PENDIENTE DE DEFINICIÓN** donde no fije SRS/contrato.

Usar Pydantic Settings y variables de entorno. Identificadas por AGENTS.md: `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`; agregar configuración de rate limiting acordada a `.env.example`, sin secretos. No renombrar sin coordinar con Santiago.

## Responsabilidades
| Componente | Responsable | Alcance |
|---|---|---|
| Contrato de auth, schemas, JWT y firmas | Michel | Definir interfaces antes de integración. |
| Registro, login, JWT, dependencias y rate limiting | Michel | Implementar según contrato. |
| Pruebas de contrato | Constanza; revisión Santiago | Mantener casos visibles; omitir con motivo hasta implementación y desomitir al integrar. |
| Configuración/integración | Santiago colabora | Revisar config y coordinación de infraestructura. |
| Permisos y propiedad de negocio | Dueño de cada endpoint | Verificar rol y pertenencia con pruebas. |

## Pendiente de definición
Métodos y cuerpos exactos; claims/algoritmo/expiración; límites y política de rate limiting; códigos de email duplicado/credenciales/inactivo/no encontrado; política de ocultamiento 404; y, hasta que Michel lo confirme, ubicación/identidad estable de `get_current_user`, objeto que devuelve y uso de `app.dependency_overrides`. No fijar una firma definitiva ni implementar el override contra una identidad supuesta. Resolver contra contrato de Michel y SRS antes de cambiar interfaces.

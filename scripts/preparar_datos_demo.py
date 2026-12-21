"""Prepara, mediante la API HTTP, los datos del recorrido principal de la demo.

Tarea 6.3 (datos de demostración) para el guion `docs/guion-demo.md`.

El script solo usa la API de Ofixia: no se conecta a PostgreSQL ni usa el ORM.
Crea, en orden, un cliente y un profesional con correos únicos por ejecución,
inicia sesión con los dos, crea y actualiza el perfil profesional, publica un
servicio, lo busca, y lleva una solicitud por pendiente, presupuestada,
aceptada y finalizada hasta valorarla y consultar la valoración.

Las categorías y el administrador los crea la migración inicial: el script no
los recrea. Tampoco borra ni modifica datos de ejecuciones anteriores.

Configuración (variables de entorno):

- ``OFIXIA_DEMO_PASSWORD`` (obligatoria): contraseña de los dos usuarios de
  demostración, de 8 caracteres o más. No se imprime.
- ``OFIXIA_DEMO_BASE_URL`` (opcional): URL base de la API. Por defecto
  ``http://localhost:8000``.
- ``OFIXIA_DEMO_CATEGORIA`` (opcional): nombre de la categoría del servicio.
  Por defecto ``Electricidad``.

Uso::

    OFIXIA_DEMO_PASSWORD='<contraseña>' python scripts/preparar_datos_demo.py

Cada ejecución registra dos usuarios. ``POST /registro`` admite 3 altas por
hora desde la misma dirección; si el límite se alcanza, el script se detiene
con el error 429 y no reintenta.

Termina con código 0 si el recorrido queda completo y con código 1 ante el
primer error. Nunca imprime contraseñas, hashes ni tokens.
"""

from __future__ import annotations

import os
import secrets
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlsplit

import httpx

URL_BASE_POR_DEFECTO = "http://localhost:8000"
CATEGORIA_POR_DEFECTO = "Electricidad"
LOCALIDAD = "Posadas"
LARGO_MINIMO_PASSWORD = 8
MONTO_PRESUPUESTO = "45000.00"
PUNTAJE = 5
COMENTARIO = "Excelente trabajo, muy prolijo"


class PasoFallido(Exception):
    """Un paso del recorrido no dio el resultado esperado."""

    def __init__(self, paso: str, motivo: str) -> None:
        super().__init__(f"{paso}: {motivo}")
        self.paso = paso
        self.motivo = motivo


@dataclass
class Configuracion:
    url_base: str
    password: str
    categoria: str


def leer_configuracion() -> Configuracion:
    """Lee la configuración externa; la contraseña es obligatoria."""
    password = os.environ.get("OFIXIA_DEMO_PASSWORD", "")
    if len(password) < LARGO_MINIMO_PASSWORD:
        raise PasoFallido(
            "Configuración",
            "definí OFIXIA_DEMO_PASSWORD con 8 caracteres o más",
        )
    url_base = validar_url_base(
        os.environ.get("OFIXIA_DEMO_BASE_URL", URL_BASE_POR_DEFECTO)
    )
    categoria = os.environ.get("OFIXIA_DEMO_CATEGORIA", CATEGORIA_POR_DEFECTO)
    return Configuracion(
        url_base=url_base,
        password=password,
        categoria=categoria.strip(),
    )


def validar_url_base(valor: str) -> str:
    """Comprueba que la URL base sea http(s) con host, sin credenciales.

    Se valida antes de construir el cliente HTTP para que una configuración
    inválida dé un mensaje claro en vez de un error de conexión confuso.
    """
    url = valor.strip()
    motivo = (
        "OFIXIA_DEMO_BASE_URL no es válida: usá una URL http o https con host, "
        "por ejemplo http://localhost:8000"
    )
    try:
        partes = urlsplit(url)
        _ = partes.port  # un puerto no numérico o fuera de rango lanza ValueError
    except ValueError:
        raise PasoFallido("Configuración", motivo) from None
    if partes.username or partes.password:
        raise PasoFallido(
            "Configuración",
            "OFIXIA_DEMO_BASE_URL no debe incluir usuario ni contraseña",
        )
    if partes.scheme not in ("http", "https") or not partes.hostname:
        raise PasoFallido("Configuración", motivo)
    if partes.query or partes.fragment:
        raise PasoFallido(
            "Configuración",
            "OFIXIA_DEMO_BASE_URL no debe incluir parámetros (?) ni fragmentos (#)",
        )
    return url.rstrip("/")


def detalle_error(response: httpx.Response) -> str:
    """Resume el error de la API sin repetir el cuerpo enviado.

    Para un 422 solo muestra la ubicación y el mensaje de cada error, nunca el
    valor recibido, para no reimprimir datos como la contraseña.
    """
    try:
        cuerpo = response.json()
    except ValueError:
        return response.text[:200] or "(sin cuerpo)"
    detalle = cuerpo.get("detail") if isinstance(cuerpo, dict) else None
    if isinstance(detalle, list):
        partes = []
        for error in detalle:
            if isinstance(error, dict):
                ubicacion = ".".join(str(p) for p in error.get("loc", []))
                partes.append(f"{ubicacion}: {error.get('msg', '')}")
        return "; ".join(partes) or "error de validación"
    if detalle is not None:
        return str(detalle)
    return "(respuesta sin detalle)"


class ClienteDemo:
    """Envuelve las llamadas HTTP y comprueba el código esperado de cada paso."""

    def __init__(self, url_base: str) -> None:
        self._http = httpx.Client(base_url=url_base, timeout=15.0)

    def cerrar(self) -> None:
        self._http.close()

    def llamar(
        self,
        paso: str,
        metodo: str,
        ruta: str,
        *,
        esperado: int,
        token: str | None = None,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self._http.request(
                metodo, ruta, headers=headers, json=json, params=params
            )
        except httpx.HTTPError as exc:
            raise PasoFallido(
                paso, f"no se pudo conectar con la API ({type(exc).__name__})"
            ) from None
        if response.status_code != esperado:
            raise PasoFallido(
                paso,
                f"{metodo} {ruta} respondió {response.status_code} "
                f"(se esperaba {esperado}): {detalle_error(response)}",
            )
        try:
            return response.json()
        except ValueError:
            raise PasoFallido(
                paso,
                f"{metodo} {ruta} respondió {response.status_code} "
                "sin un cuerpo JSON válido",
            ) from None


def comprobar(paso: str, condicion: bool, motivo: str) -> None:
    if not condicion:
        raise PasoFallido(paso, motivo)


def informar(numero: int, texto: str) -> None:
    print(f"[{numero:>2}] OK  {texto}")


def preparar(config: Configuracion) -> dict[str, Any]:
    """Recorre el flujo principal y devuelve los datos para el resumen."""
    marca = datetime.now(UTC).strftime("%Y%m%d%H%M%S") + secrets.token_hex(2)
    email_cliente = f"cli.demo.{marca}@example.com"
    email_profesional = f"pro.demo.{marca}@example.com"
    api = ClienteDemo(config.url_base)
    try:
        api.llamar("Comprobar la API", "GET", "/health", esperado=200)

        paso = "1. Registro del cliente"
        cliente = api.llamar(
            paso,
            "POST",
            "/registro",
            esperado=201,
            json={
                "email": email_cliente,
                "password": config.password,
                "rol": "cliente",
            },
        )
        comprobar(paso, cliente.get("rol") == "cliente", "el rol no es cliente")
        informar(1, f"cliente registrado (id {cliente['id']})")

        paso = "2. Registro del profesional"
        profesional = api.llamar(
            paso,
            "POST",
            "/registro",
            esperado=201,
            json={
                "email": email_profesional,
                "password": config.password,
                "rol": "profesional",
            },
        )
        comprobar(
            paso, profesional.get("rol") == "profesional", "el rol no es profesional"
        )
        informar(2, f"profesional registrado (id {profesional['id']})")

        paso = "3. Inicio de sesión"
        token_cli = api.llamar(
            paso,
            "POST",
            "/login",
            esperado=200,
            json={"email": email_cliente, "password": config.password},
        ).get("access_token")
        token_pro = api.llamar(
            paso,
            "POST",
            "/login",
            esperado=200,
            json={"email": email_profesional, "password": config.password},
        ).get("access_token")
        comprobar(paso, bool(token_cli and token_pro), "el login no devolvió token")
        informar(3, "sesión iniciada con los dos usuarios")

        paso = "4. Perfil profesional"
        perfil = api.llamar(
            paso,
            "POST",
            "/perfiles",
            esperado=201,
            token=token_pro,
            json={
                "nombre": "Juan Electricista",
                "presentacion": "Electricista",
                "localidad": LOCALIDAD,
                "telefono": "3764000000",
            },
        )
        perfil = api.llamar(
            paso,
            "PATCH",
            f"/perfiles/{perfil['id']}",
            esperado=200,
            token=token_pro,
            json={"presentacion": "Electricista matriculado"},
        )
        comprobar(
            paso,
            perfil.get("presentacion") == "Electricista matriculado"
            and perfil.get("localidad") == LOCALIDAD,
            "el perfil no quedó actualizado",
        )
        informar(4, f"perfil creado y actualizado (id {perfil['id']})")

        paso = "5. Servicio"
        categorias = api.llamar(
            paso, "GET", "/categorias", esperado=200, token=token_pro
        )
        categoria = next(
            (
                c
                for c in categorias
                if c.get("nombre") == config.categoria and c.get("activa")
            ),
            None,
        )
        comprobar(
            paso,
            categoria is not None,
            f"no existe la categoría activa '{config.categoria}'",
        )
        servicio = api.llamar(
            paso,
            "POST",
            "/servicios",
            esperado=201,
            token=token_pro,
            json={
                "titulo": f"Instalación eléctrica {marca}",
                "descripcion": "Cambio de tablero y tomacorrientes",
                "categoria_id": categoria["id"],
            },
        )
        comprobar(paso, servicio.get("activo") is True, "el servicio no quedó activo")
        informar(5, f"servicio publicado (id {servicio['id']})")

        paso = "6. Búsqueda del servicio"
        encontrados = api.llamar(
            paso,
            "GET",
            "/servicios",
            esperado=200,
            token=token_cli,
            params={"categoria_id": categoria["id"], "localidad": LOCALIDAD},
        )
        comprobar(
            paso,
            any(s.get("id") == servicio["id"] for s in encontrados),
            "la búsqueda no devolvió el servicio creado",
        )
        informar(6, "el cliente encuentra el servicio")

        paso = "7. Solicitud de presupuesto"
        solicitud = api.llamar(
            paso,
            "POST",
            "/solicitudes",
            esperado=201,
            token=token_cli,
            json={
                "servicio_id": servicio["id"],
                "mensaje": "Necesito cambiar el tablero de mi casa",
            },
        )
        comprobar(paso, solicitud.get("estado") == "pendiente", "no nació en pendiente")
        sid = solicitud["id"]
        informar(7, f"solicitud creada (id {sid}, pendiente)")

        paso = "8. Presupuesto"
        reunion = (datetime.now(UTC) + timedelta(days=3)).replace(
            hour=13, minute=0, second=0, microsecond=0
        )
        solicitud = api.llamar(
            paso,
            "PATCH",
            f"/solicitudes/{sid}/presupuesto",
            esperado=200,
            token=token_pro,
            json={
                "monto_presupuesto": MONTO_PRESUPUESTO,
                "fecha_reunion": reunion.isoformat(),
            },
        )
        comprobar(
            paso,
            solicitud.get("estado") == "presupuestada"
            and solicitud.get("monto_presupuesto") == MONTO_PRESUPUESTO,
            "no quedó presupuestada con el monto enviado",
        )
        informar(8, "presupuesto enviado (presupuestada)")

        paso = "9. Aceptación"
        solicitud = api.llamar(
            paso, "PATCH", f"/solicitudes/{sid}/aceptar", esperado=200, token=token_cli
        )
        comprobar(paso, solicitud.get("estado") == "aceptada", "no quedó aceptada")
        informar(9, "presupuesto aceptado (aceptada)")

        paso = "10. Finalización"
        solicitud = api.llamar(
            paso,
            "PATCH",
            f"/solicitudes/{sid}/finalizar",
            esperado=200,
            token=token_pro,
        )
        comprobar(paso, solicitud.get("estado") == "finalizada", "no quedó finalizada")
        informar(10, "solicitud finalizada (finalizada)")

        paso = "11. Valoración"
        valoracion = api.llamar(
            paso,
            "POST",
            f"/solicitudes/{sid}/valoracion",
            esperado=201,
            token=token_cli,
            json={"puntaje": PUNTAJE, "comentario": COMENTARIO},
        )
        comprobar(
            paso,
            valoracion.get("puntaje") == PUNTAJE
            and valoracion.get("solicitud_id") == sid,
            "la valoración no coincide con lo enviado",
        )
        informar(11, f"valoración creada (id {valoracion['id']})")

        paso = "12. Consulta de la valoración"
        valoraciones = api.llamar(
            paso,
            "GET",
            f"/perfiles/{perfil['id']}/valoraciones",
            esperado=200,
            token=token_cli,
        )
        comprobar(
            paso,
            any(
                v.get("puntaje") == PUNTAJE and v.get("comentario") == COMENTARIO
                for v in valoraciones
            ),
            "la valoración no aparece en el perfil",
        )
        final = api.llamar(
            paso, "GET", f"/solicitudes/{sid}", esperado=200, token=token_cli
        )
        comprobar(
            paso,
            final.get("estado") == "finalizada",
            "el estado final no es finalizada",
        )
        informar(12, "la valoración figura en el perfil")
    finally:
        api.cerrar()

    return {
        "url_base": config.url_base,
        "categoria": f"{categoria['nombre']} (id {categoria['id']})",
        "cliente": f"{email_cliente} (id {cliente['id']})",
        "profesional": f"{email_profesional} (id {profesional['id']})",
        "perfil": f"id {perfil['id']} - {perfil['nombre']}, {perfil['localidad']}",
        "servicio": f"id {servicio['id']} - {servicio['titulo']}",
        "solicitud": f"id {sid} - estado {final['estado']}",
        "valoracion": f"id {valoracion['id']} - puntaje {valoracion['puntaje']}",
    }


def imprimir_resumen(datos: dict[str, Any]) -> None:
    print()
    print("Resumen para la demo (contraseña: la de OFIXIA_DEMO_PASSWORD)")
    print("-" * 64)
    filas = [
        ("API", datos["url_base"]),
        ("Categoría", datos["categoria"]),
        ("CLI (cliente)", datos["cliente"]),
        ("PRO (profesional)", datos["profesional"]),
        ("Perfil de PRO", datos["perfil"]),
        ("Servicio", datos["servicio"]),
        ("Solicitud", datos["solicitud"]),
        ("Valoración", datos["valoracion"]),
    ]
    for etiqueta, valor in filas:
        print(f"{etiqueta:<18} {valor}")


def main() -> int:
    try:
        config = leer_configuracion()
        datos = preparar(config)
    except PasoFallido as error:
        print(f"ERROR en «{error.paso}»: {error.motivo}", file=sys.stderr)
        print("El escenario quedó incompleto.", file=sys.stderr)
        return 1
    imprimir_resumen(datos)
    return 0


if __name__ == "__main__":
    sys.exit(main())

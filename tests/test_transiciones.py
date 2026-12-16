"""Pruebas de la tabla de transiciones de Solicitud (tarea 3.8, Roadmap 4.4).

Mientras no exista la función de la tarea 3.9 (app/services/transiciones.py),
estas pruebas se omiten con motivo en lugar de romper toda la suite.
"""

import pytest

transiciones = pytest.importorskip(
    "app.services.transiciones",
    reason="Pendiente tarea 3.9: función de transiciones de Solicitud",
)

ESTADOS = ["pendiente", "presupuestada", "aceptada", "rechazada", "finalizada"]

PERMITIDAS = {
    ("pendiente", "presupuestada"),
    ("presupuestada", "aceptada"),
    ("presupuestada", "rechazada"),
    ("aceptada", "finalizada"),
}

TODAS = [(actual, nuevo) for actual in ESTADOS for nuevo in ESTADOS]
INVALIDAS = [par for par in TODAS if par not in PERMITIDAS]


@pytest.mark.parametrize(("actual", "nuevo"), sorted(PERMITIDAS))
def test_transicion_permitida(actual: str, nuevo: str) -> None:
    transiciones.validar_transicion(actual, nuevo)


@pytest.mark.parametrize(("actual", "nuevo"), INVALIDAS)
def test_transicion_invalida(actual: str, nuevo: str) -> None:
    with pytest.raises(transiciones.TransicionInvalidaError):
        transiciones.validar_transicion(actual, nuevo)

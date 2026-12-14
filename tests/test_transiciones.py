"""Pruebas de la tabla de transiciones de Solicitud (tarea 3.8, Roadmap 4.4)."""

import pytest

from app.services.transiciones import TransicionInvalidaError, validar_transicion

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
    validar_transicion(actual, nuevo)


@pytest.mark.parametrize(("actual", "nuevo"), INVALIDAS)
def test_transicion_invalida(actual: str, nuevo: str) -> None:
    with pytest.raises(TransicionInvalidaError):
        validar_transicion(actual, nuevo)
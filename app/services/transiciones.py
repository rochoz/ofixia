"""Solicitud state transition validation (RF-07 / RF-08, task 3.9).

This module is a pure function: it validates a state change against the
confirmed transition table and rejects any other attempt. It performs no
database access and knows nothing about users, roles or ownership.

Responsibility split (AGENTS.md section 7, docs/contratos-seguridad.md
section 9):

- Role and resource ownership are checked in the router / service layer of
  each operation (``require_role`` plus the ownership check), never here.
- Routers must map ``TransicionInvalidaError`` to HTTP 409 Conflict, the
  status the SRS prefers for an invalid state transition.
"""

from __future__ import annotations

TRANSICIONES_PERMITIDAS: frozenset[tuple[str, str]] = frozenset(
    {
        ("pendiente", "presupuestada"),
        ("presupuestada", "aceptada"),
        ("presupuestada", "rechazada"),
        ("aceptada", "finalizada"),
    }
)


class TransicionInvalidaError(Exception):
    """Raised when a Solicitud state change is not in the confirmed table."""

    def __init__(self, estado_actual: str, estado_destino: str) -> None:
        self.estado_actual = estado_actual
        self.estado_destino = estado_destino
        super().__init__(
            f"Transición inválida: '{estado_actual}' -> '{estado_destino}'"
        )


def validar_transicion(actual: str, nuevo: str) -> None:
    """Reject any transition outside the confirmed table.

    Args:
        actual: Current state of the Solicitud.
        nuevo: Attempted destination state.

    Raises:
        TransicionInvalidaError: If the pair is not an allowed transition,
            including any transition out of the terminal states
            (``rechazada``, ``finalizada``) and arbitrary jumps.
    """
    if (actual, nuevo) not in TRANSICIONES_PERMITIDAS:
        raise TransicionInvalidaError(actual, nuevo)

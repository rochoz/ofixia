"""Pruebas del hash de contrasenas."""

from app.core.security import hash_password


def test_hash_no_devuelve_la_contrasena() -> None:
    """El valor guardado es un hash bcrypt, no el texto plano."""
    password_hash = hash_password("secreto123")

    assert password_hash != "secreto123"
    assert password_hash.startswith(("$2a$", "$2b$", "$2y$"))
    assert len(password_hash) == 60


def test_dos_hashes_de_la_misma_clave_son_distintos() -> None:
    """Cada hash usa una sal aleatoria."""
    assert hash_password("secreto123") != hash_password("secreto123")

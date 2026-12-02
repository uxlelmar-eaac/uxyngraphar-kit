"""Fachada: reexporta modules.catalogo.application.nomenclatura (API estable)."""
from modules.catalogo.application.nomenclatura import *  # noqa: F403
from modules.catalogo.application import nomenclatura as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

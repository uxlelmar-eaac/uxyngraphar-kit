"""Fachada: reexporta modules.cli.application.cli_analizador (API estable)."""
from modules.cli.application.cli_analizador import *  # noqa: F403
from modules.cli.application import cli_analizador as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

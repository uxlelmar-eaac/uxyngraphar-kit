"""Fachada: reexporta modules.cli.application.cli_comandos (API estable)."""
from modules.cli.application.cli_comandos import *  # noqa: F403
from modules.cli.application import cli_comandos as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

"""Fachada: reexporta modules.cli.application.cli_servidor (API estable)."""
from modules.cli.application.cli_servidor import *  # noqa: F403
from modules.cli.application import cli_servidor as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

"""Fachada: reexporta modules.cli.application.cli (API estable)."""
from modules.cli.application.cli import *  # noqa: F403
from modules.cli.application import cli as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

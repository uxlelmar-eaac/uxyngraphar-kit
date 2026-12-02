"""Fachada: reexporta modules.cli.application.uxyngraphar (API estable)."""
from modules.cli.application.uxyngraphar import *  # noqa: F403
from modules.cli.application import uxyngraphar as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

"""Facade: re-exports modules.panel.application.panel_logs."""
import path_motor
from modules.panel.application import panel_logs as _mod

path_motor.bridge(__name__, _mod)

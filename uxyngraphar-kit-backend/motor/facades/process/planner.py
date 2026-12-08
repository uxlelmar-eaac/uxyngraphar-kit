"""English alias facade for planificador."""
import path_motor
from modules.process.application import planner as _mod

path_motor.enlazar(__name__, _mod)

"""English alias facade for vinculador."""
import path_motor
from modules.process.application import linker as _mod

path_motor.enlazar(__name__, _mod)

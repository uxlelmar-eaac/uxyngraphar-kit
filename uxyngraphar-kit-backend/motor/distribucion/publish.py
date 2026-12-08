"""Distribution facade: modules.distribution.application.publish."""
import path_motor
from modules.distribution.application import publish as _mod
path_motor.enlazar(__name__, _mod)

"""Spanish 1.x alias facade → `my_systems`."""
import path_motor
import my_systems as _mod

path_motor.enlazar(__name__, _mod)

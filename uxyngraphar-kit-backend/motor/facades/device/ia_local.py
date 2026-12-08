"""Spanish 1.x alias facade → `local_ai`."""
import path_motor
import local_ai as _mod

path_motor.enlazar(__name__, _mod)

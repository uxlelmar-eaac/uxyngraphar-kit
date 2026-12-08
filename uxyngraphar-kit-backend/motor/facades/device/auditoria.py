"""Spanish 1.x alias facade → `audit`."""
import path_motor
import audit as _mod

path_motor.enlazar(__name__, _mod)

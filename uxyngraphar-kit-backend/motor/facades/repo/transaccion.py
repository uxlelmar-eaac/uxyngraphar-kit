"""Spanish 1.x alias facade → `transaction`."""
import path_motor
import transaction as _mod

path_motor.enlazar(__name__, _mod)

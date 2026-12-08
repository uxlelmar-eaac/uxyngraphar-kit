"""Spanish 1.x alias facade → `session_state`."""
import path_motor
import session_state as _mod

path_motor.enlazar(__name__, _mod)

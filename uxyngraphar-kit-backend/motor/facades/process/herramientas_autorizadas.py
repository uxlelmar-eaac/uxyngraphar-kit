"""Spanish 1.x alias facade → `authorized_tools`."""
import path_motor
import authorized_tools as _mod

path_motor.enlazar(__name__, _mod)

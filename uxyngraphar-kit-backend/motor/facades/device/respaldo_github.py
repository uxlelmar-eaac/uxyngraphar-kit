"""Spanish 1.x alias facade → `github_backup`."""
import path_motor
import github_backup as _mod

path_motor.enlazar(__name__, _mod)

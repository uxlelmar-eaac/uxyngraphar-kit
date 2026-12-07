"""Cross-platform process liveness check (Linux, macOS, Windows).

Used by the single-instance panel and per-project transaction locks.
"""
from __future__ import annotations

import os
import subprocess

LAUNCHED: dict[int, subprocess.Popen] = {}


def _is_alive_windows(pid: int) -> bool:
    """Query process exit code on Windows without sending CTRL_C_EVENT via os.kill(pid, 0)."""
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]
    kernel32.OpenProcess.restype = ctypes.c_void_p
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ctypes.get_last_error() == 5  # type: ignore[attr-defined]
    try:
        code = ctypes.c_ulong()
        if not kernel32.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code)):
            return False
        return code.value == 259  # STILL_ACTIVE
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(handle))


def is_alive(pid) -> bool:
    """Return True if process `pid` is still running; invalid or non-positive PIDs return False."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0 or pid > 2 ** 31 - 1:
        return False
    child = LAUNCHED.get(pid)
    if child is not None:
        return child.poll() is None
    if os.name == "nt":
        try:
            return _is_alive_windows(pid)
        except (OSError, AttributeError):
            return False
    try:
        if os.waitpid(pid, os.WNOHANG)[0] == pid:
            return False
    except ChildProcessError:
        pass
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except OSError:
        return False
    return True


# 1.x compatibility aliases
LANZADOS = LAUNCHED
_vivo_windows, vivo = _is_alive_windows, is_alive

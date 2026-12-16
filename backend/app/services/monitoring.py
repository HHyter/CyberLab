"""Host resource monitoring using built-in Windows APIs."""

import ctypes
import platform
import time


def windows_host_metrics() -> dict:
    """Read CPU and physical memory on the Windows host without a guest agent."""
    empty = {"cpu_percent": None, "memory_percent": None, "memory_used_gb": None, "memory_total_gb": None}
    if platform.system() != "Windows":
        return empty

    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]

    def value(ft: FILETIME) -> int:
        return (ft.dwHighDateTime << 32) + ft.dwLowDateTime

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)

    def cpu_times():
        idle, kernel_time, user = FILETIME(), FILETIME(), FILETIME()
        if not kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel_time), ctypes.byref(user)):
            return None
        return value(idle), value(kernel_time), value(user)

    before = cpu_times()
    time.sleep(0.12)
    after = cpu_times()
    cpu_percent = None
    if before and after:
        idle_delta = after[0] - before[0]
        total_delta = (after[1] - before[1]) + (after[2] - before[2])
        if total_delta > 0:
            cpu_percent = round(max(0, min(100, (1 - idle_delta / total_delta) * 100)), 1)

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    memory = MEMORYSTATUSEX()
    memory.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    kernel.GlobalMemoryStatusEx(ctypes.byref(memory))
    total = memory.ullTotalPhys / (1024**3) if memory.ullTotalPhys else None
    used = (memory.ullTotalPhys - memory.ullAvailPhys) / (1024**3) if memory.ullTotalPhys else None
    return {
        "cpu_percent": cpu_percent,
        "memory_percent": memory.dwMemoryLoad if memory.ullTotalPhys else None,
        "memory_used_gb": round(used, 1) if used is not None else None,
        "memory_total_gb": round(total, 1) if total is not None else None,
    }

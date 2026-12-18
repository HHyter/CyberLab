"""Host resource monitoring using built-in Windows APIs."""

import ctypes
import os
import platform
import shutil
import time
from datetime import UTC, datetime
from pathlib import Path


def windows_host_metrics() -> dict:
    """Read CPU and physical memory on the Windows host without a guest agent."""
    metrics: dict[str, datetime | int | float | None] = {
        "captured_at": datetime.now(UTC),
        "cpu_percent": None,
        "logical_cpu_count": os.cpu_count(),
        "memory_percent": None,
        "memory_used_gb": None,
        "memory_available_gb": None,
        "memory_total_gb": None,
        "memory_available_mb": None,
        "storage_used_gb": None,
        "storage_available_gb": None,
        "storage_total_gb": None,
    }
    try:
        disk = shutil.disk_usage(Path(__file__).resolve().parents[3])
        gib = 1024**3
        metrics.update(
            storage_used_gb=round((disk.total - disk.free) / gib, 1),
            storage_available_gb=round(disk.free / gib, 1),
            storage_total_gb=round(disk.total / gib, 1),
        )
    except OSError:
        pass
    if platform.system() != "Windows":
        metrics["captured_at"] = datetime.now(UTC)
        return metrics

    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]

    def value(ft: FILETIME) -> int:
        return (ft.dwHighDateTime << 32) + ft.dwLowDateTime

    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    except (AttributeError, OSError):
        metrics["captured_at"] = datetime.now(UTC)
        return metrics

    def cpu_times():
        idle, kernel_time, user = FILETIME(), FILETIME(), FILETIME()
        if not kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel_time), ctypes.byref(user)):
            return None
        return value(idle), value(kernel_time), value(user)

    before = cpu_times()
    time.sleep(0.12)
    after = cpu_times()
    if before and after:
        idle_delta = after[0] - before[0]
        total_delta = (after[1] - before[1]) + (after[2] - before[2])
        if total_delta > 0:
            metrics["cpu_percent"] = round(max(0, min(100, (1 - idle_delta / total_delta) * 100)), 1)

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
    if kernel.GlobalMemoryStatusEx(ctypes.byref(memory)) and memory.ullTotalPhys:
        gib = 1024**3
        metrics.update(
            memory_percent=memory.dwMemoryLoad,
            memory_used_gb=round((memory.ullTotalPhys - memory.ullAvailPhys) / gib, 1),
            memory_available_gb=round(memory.ullAvailPhys / gib, 1),
            memory_total_gb=round(memory.ullTotalPhys / gib, 1),
            memory_available_mb=round(memory.ullAvailPhys / (1024**2)),
        )
    metrics["captured_at"] = datetime.now(UTC)
    return metrics

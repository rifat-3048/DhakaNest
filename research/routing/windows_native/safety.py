"""Native Windows resource measurements and fail-closed Stage B limits."""

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import os
import threading
import time

GIB = 1024 ** 3


class ResourceStop(RuntimeError):
    pass


def memory():
    if os.name != "nt":
        raise ResourceStop("Windows-native execution required")
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [(n, ctypes.c_ulonglong) for n in
                   ("total", "available", "total_page", "available_page", "total_virtual", "available_virtual", "extended")]
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ResourceStop("Cannot measure available physical memory")
    class Counters(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in
                   ("peak_working", "working", "peak_paged", "paged", "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile", "private")]
    counters = Counters()
    counters.size = ctypes.sizeof(counters)
    current = ctypes.windll.kernel32.GetCurrentProcess
    current.restype = wintypes.HANDLE
    get = ctypes.windll.psapi.GetProcessMemoryInfo
    get.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    if not get(current(), ctypes.byref(counters), counters.size):
        raise ResourceStop("Cannot measure process memory")
    return {"total_bytes": status.total, "available_bytes": status.available,
            "working_bytes": counters.working, "peak_working_bytes": counters.peak_working}


@dataclass(frozen=True)
class Limits:
    max_source_bytes: int = 2 * 1024 ** 2
    max_nodes: int = 2048
    max_edges: int = 8192
    max_transitions: int = 50000
    max_coordinates: int = 128
    max_pairs: int = 256
    max_working_bytes: int = 768 * 1024 ** 2
    max_runtime_seconds: int = 120


class Guard:
    """Small synthetic exemption is bounded; real map work remains unauthorized."""
    def __init__(self, *, synthetic=False, probe=memory, limits=Limits()):
        if synthetic and any(getattr(limits, name) > getattr(Limits(), name) for name in Limits.__dataclass_fields__):
            raise ResourceStop("Synthetic exemption cannot be expanded into substantial graph execution")
        self.synthetic, self.probe, self.limits = synthetic, probe, limits
        self.peak_bytes, self.minimum_available_bytes = 0, None
        self.failure = None
        self.stop = threading.Event()
        self.thread = None
        self.started = time.monotonic()

    def check(self, projected_bytes=0):
        if self.failure:
            raise ResourceStop(self.failure)
        if time.monotonic() - self.started > self.limits.max_runtime_seconds:
            raise ResourceStop("Bounded fixture time budget exceeded")
        snapshot = self.probe()
        self.peak_bytes = max(self.peak_bytes, snapshot["peak_working_bytes"], snapshot["working_bytes"])
        self.minimum_available_bytes = min(self.minimum_available_bytes or snapshot["available_bytes"], snapshot["available_bytes"])
        floor = 128 * 1024 ** 2 if self.synthetic else 3 * GIB
        if snapshot["available_bytes"] < floor + projected_bytes or snapshot["working_bytes"] + projected_bytes > self.limits.max_working_bytes:
            raise ResourceStop("Memory budget exceeded; no route may be classified as unreachable")
        if not self.synthetic:
            raise PermissionError("Stage C map execution is not authorized in Stage B, even with sufficient RAM")
        return snapshot

    def __enter__(self):
        self.check()
        def monitor():
            while not self.stop.wait(0.05):
                try:
                    self.check()
                except Exception as error:
                    self.failure = str(error)
                    break
        self.thread = threading.Thread(target=monitor, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join()

    def report(self):
        return {"peak_process_working_bytes": self.peak_bytes,
                "minimum_available_physical_bytes": self.minimum_available_bytes,
                "monitor_failure": self.failure, "synthetic_bounded_exemption": self.synthetic}

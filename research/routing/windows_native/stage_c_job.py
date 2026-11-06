"""Windows Job Object containment for bounded Stage C preparation tests.

The kernel limits job-wide committed memory. The external watchdog also samples
physical availability and the sum of tree working sets; these polls are NOT hard
physical-memory guarantees. A worker starts suspended until job assignment.
"""

import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys
import time

from .integrity import ROOT
from .safety import GIB, ResourceStop, memory


class BasicLimit(c.Structure):
    _fields_ = [("process_time", c.c_longlong), ("job_time", c.c_longlong),
                ("flags", w.DWORD), ("min_ws", c.c_size_t), ("max_ws", c.c_size_t),
                ("active_limit", w.DWORD), ("affinity", c.c_size_t),
                ("priority", w.DWORD), ("scheduling", w.DWORD)]


class IOCounters(c.Structure):
    _fields_ = [(n, c.c_ulonglong) for n in ("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes")]


class ExtendedLimit(c.Structure):
    _fields_ = [("basic", BasicLimit), ("io", IOCounters), ("process_memory", c.c_size_t),
                ("job_memory", c.c_size_t), ("peak_process", c.c_size_t), ("peak_job", c.c_size_t)]


class Startup(c.Structure):
    _fields_ = [("cb", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR),
                ("x", w.DWORD), ("y", w.DWORD), ("width", w.DWORD), ("height", w.DWORD),
                ("cols", w.DWORD), ("rows", w.DWORD), ("fill", w.DWORD), ("flags", w.DWORD),
                ("show", w.WORD), ("reserved_size", w.WORD), ("reserved_ptr", c.c_void_p),
                ("stdin", w.HANDLE), ("stdout", w.HANDLE), ("stderr", w.HANDLE)]


class ProcessInfo(c.Structure):
    _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


class Counters(c.Structure):
    _fields_ = [("size", w.DWORD), ("faults", w.DWORD)] + [(n, c.c_size_t) for n in
        ("peak_working", "working", "peak_paged", "paged", "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile", "private")]


@dataclass(frozen=True)
class Budget:
    committed_bytes: int = 2 * GIB
    available_floor_bytes: int = GIB
    entry_available_bytes: int = 3 * GIB
    seconds: float = 120

    def validate(self):
        if not 32 * 1024 ** 2 <= self.committed_bytes <= 2 * GIB:
            raise ValueError("Worker committed-memory budget must be 32 MiB through 2 GiB")
        if self.available_floor_bytes < GIB or self.entry_available_bytes < 3 * GIB or not 0 < self.seconds <= 120:
            raise ValueError("Do not weaken Stage C resource floors or expand runtime automatically")


def entry_gate(snapshot, budget=Budget()):
    budget.validate()
    if snapshot["available_bytes"] < budget.entry_available_bytes:
        raise ResourceStop("BLOCKED_RESOURCE: less than 3 GiB Windows available physical memory")


class Job:
    """Fail closed if kernel containment or required monitoring cannot be verified."""
    def __init__(self, budget):
        if os.name != "nt":
            raise ResourceStop("Windows-native Job Objects required")
        budget.validate()
        self.k = c.WinDLL("kernel32", use_last_error=True)
        self.ps = c.WinDLL("psapi", use_last_error=True)
        signatures = {
            "CreateJobObjectW": ([c.c_void_p, w.LPCWSTR], w.HANDLE),
            "SetInformationJobObject": ([w.HANDLE, c.c_int, c.c_void_p, w.DWORD], w.BOOL),
            "QueryInformationJobObject": ([w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.c_void_p], w.BOOL),
            "CreateProcessW": ([w.LPCWSTR, w.LPWSTR, c.c_void_p, c.c_void_p, w.BOOL, w.DWORD,
                                c.c_void_p, w.LPCWSTR, c.POINTER(Startup), c.POINTER(ProcessInfo)], w.BOOL),
            "AssignProcessToJobObject": ([w.HANDLE, w.HANDLE], w.BOOL),
            "ResumeThread": ([w.HANDLE], w.DWORD),
            "WaitForSingleObject": ([w.HANDLE, w.DWORD], w.DWORD),
            "GetExitCodeProcess": ([w.HANDLE, c.POINTER(w.DWORD)], w.BOOL),
            "TerminateProcess": ([w.HANDLE, w.UINT], w.BOOL),
            "TerminateJobObject": ([w.HANDLE, w.UINT], w.BOOL),
            "CloseHandle": ([w.HANDLE], w.BOOL),
            "OpenProcess": ([w.DWORD, w.BOOL, w.DWORD], w.HANDLE),
        }
        for name, (args, result) in signatures.items():
            fn = getattr(self.k, name)
            fn.argtypes, fn.restype = args, result
        self.ps.GetProcessMemoryInfo.argtypes = [w.HANDLE, c.c_void_p, w.DWORD]
        self.ps.GetProcessMemoryInfo.restype = w.BOOL
        self.handle = self.k.CreateJobObjectW(None, None)
        self.check(self.handle)
        self.info = None
        try:
            limits = ExtendedLimit()
            # No BREAKAWAY flags: all descendants must remain within this job.
            limits.basic.flags = 0x2000 | 0x200  # KILL_ON_JOB_CLOSE | JOB_MEMORY
            limits.job_memory = budget.committed_bytes
            self.check(self.k.SetInformationJobObject(self.handle, 9, c.byref(limits), c.sizeof(limits)))
            actual = self.limits()
            if actual.basic.flags != limits.basic.flags or actual.job_memory != budget.committed_bytes:
                raise ResourceStop("Kernel memory limit readback differs; worker not started")
        except BaseException:
            self.close()
            raise

    @staticmethod
    def check(value):
        if not value:
            raise c.WinError(c.get_last_error())
        return value

    def limits(self):
        value = ExtendedLimit()
        self.check(self.k.QueryInformationJobObject(self.handle, 9, c.byref(value), c.sizeof(value), None))
        return value

    def pids(self):
        class PIDList(c.Structure):
            _fields_ = [("assigned", w.DWORD), ("count", w.DWORD), ("ids", c.c_size_t * 64)]
        value = PIDList()
        self.check(self.k.QueryInformationJobObject(self.handle, 3, c.byref(value), c.sizeof(value), None))
        if value.assigned > 64 or value.count > 64:
            raise ResourceStop("Worker process tree exceeds monitor capacity")
        return list(value.ids[:value.count])

    def process_memory(self):
        working, private = 0, 0
        for pid in self.pids():
            handle = self.k.OpenProcess(0x1000 | 0x10, False, pid)
            if not handle:
                # A terminated child can disappear between enumeration and open.
                if pid not in self.pids():
                    continue
                self.check(handle)
            try:
                value = Counters()
                value.size = c.sizeof(value)
                ok = self.ps.GetProcessMemoryInfo(handle, c.byref(value), value.size)
                if not ok and pid not in self.pids():
                    continue
                self.check(ok)
                working += value.working
                private += value.private
            finally:
                self.k.CloseHandle(handle)
        return working, private

    def start(self, command):
        startup, info = Startup(), ProcessInfo()
        startup.cb = c.sizeof(startup)
        self.check(self.k.CreateProcessW(str(Path(command[0]).resolve()), c.create_unicode_buffer(subprocess.list2cmdline(command)),
                                        None, None, False, 0x4 | 0x08000000, None, str(ROOT), c.byref(startup), c.byref(info)))
        self.info = info
        try:
            self.check(self.k.AssignProcessToJobObject(self.handle, info.process))
            if info.pid not in self.pids():
                raise ResourceStop("Suspended worker not in job")
            if self.k.ResumeThread(info.thread) == 0xFFFFFFFF:
                raise c.WinError(c.get_last_error())
        except BaseException:
            self.k.TerminateProcess(info.process, 74)
            raise

    def close(self):
        cleaned = True
        if getattr(self, "handle", None):
            # Terminate and observe an empty tree before discarding its handle.
            self.check(self.k.TerminateJobObject(self.handle, 74))
            until = time.monotonic() + 5
            while self.pids() and time.monotonic() < until:
                time.sleep(0.01)
            cleaned = not self.pids()
            self.k.CloseHandle(self.handle)  # KILL_ON_JOB_CLOSE includes descendants.
            self.handle = None
        if self.info:
            self.k.WaitForSingleObject(self.info.process, 5000)
            self.k.CloseHandle(self.info.thread)
            self.k.CloseHandle(self.info.process)
            self.info = None
        return cleaned


def supervise_fixture(mode, *, budget=Budget(committed_bytes=64 * 1024 ** 2), probe=memory):
    """Bounded synthetic tests only; not a real-map authorization bypass.

    The supplied probe permits deterministic floor-failure testing. Real sources
    have no entrypoint here and cannot request this synthetic exemption.
    """
    if mode not in {"success", "allocation", "tree", "sleep", "error"}:
        raise ValueError("Only fixed bounded resource-test workers are accepted")
    budget.validate()
    if budget.committed_bytes > 128 * 1024 ** 2:
        raise ValueError("Synthetic worker exemption capped at 128 MiB, not the real-map budget")
    # Same explicitly bounded synthetic exemption as Stage B. Real-map floors
    # remain 3 GiB at entry / 1 GiB during execution; no real worker runs here.
    floor = 128 * 1024 ** 2
    started = time.monotonic()
    before = probe()
    report = {"synthetic_only": True, "mode": mode, "budget": budget.__dict__, "worker_started": False,
              "minimum_available_bytes": before["available_bytes"], "peak_tree_working_bytes_sampled": 0,
              "kernel_peak_job_memory_counter_bytes": 0, "peak_tree_private_bytes_sampled": 0, "max_processes": 0,
              "synthetic_available_floor_bytes": floor,
              "physical_floor_enforcement": "polling, not a hard physical-memory guarantee"}
    job = None
    try:
        if before["available_bytes"] < floor:
            raise ResourceStop("Available physical memory below watchdog floor before worker start")
        job = Job(budget)
        report["kernel_job_memory_limit_verified"] = job.limits().job_memory
        job.start([sys.executable, "-B", "-m", "research.routing.windows_native.stage_c_job", mode])
        report["worker_started"] = True
        while True:
            snapshot = probe()
            report["minimum_available_bytes"] = min(report["minimum_available_bytes"], snapshot["available_bytes"])
            report["max_processes"] = max(report["max_processes"], len(job.pids()))
            report["kernel_peak_job_memory_counter_bytes"] = max(report["kernel_peak_job_memory_counter_bytes"], job.limits().peak_job)
            working, private = job.process_memory()
            report["peak_tree_working_bytes_sampled"] = max(report["peak_tree_working_bytes_sampled"], working)
            report["peak_tree_private_bytes_sampled"] = max(report["peak_tree_private_bytes_sampled"], private)
            if snapshot["available_bytes"] < floor:
                raise ResourceStop("System available physical memory below floor")
            if report["peak_tree_working_bytes_sampled"] > budget.committed_bytes:
                raise ResourceStop("Sampled process-tree working sets exceed budget")
            if time.monotonic() - started > budget.seconds:
                raise ResourceStop("Worker wall-clock time budget exceeded")
            wait = job.k.WaitForSingleObject(job.info.process, 25)
            if wait == 0:
                code = w.DWORD()
                job.check(job.k.GetExitCodeProcess(job.info.process, c.byref(code)))
                report["exit_code"] = code.value
                report["status"] = "SUCCESS" if code.value == 0 else "BLOCKED_RESOURCE" if code.value == 73 else "PROCESSING_ERROR"
                break
            if wait != 258:
                raise ResourceStop("Cannot monitor worker termination")
    except ResourceStop as error:
        report.update(status="BLOCKED_RESOURCE", error=str(error))
    except Exception as error:
        report.update(status="PROCESSING_ERROR", error=repr(error))
    finally:
        if job:
            try:
                report["tree_cleanup_verified"] = job.close()
                if not report["tree_cleanup_verified"]:
                    report.update(status="PROCESSING_ERROR", error="Could not verify process-tree cleanup")
            except Exception as error:
                report.update(status="PROCESSING_ERROR", error="Job cleanup failed: " + repr(error))
        report["elapsed_seconds"] = time.monotonic() - started
    return report


def fixture_worker(mode):
    # A refusal to allocate is a resource failure, never a no-path measurement.
    if mode == "allocation":
        try:
            block = bytearray(96 * 1024 ** 2)
            time.sleep(0.15)
            return 0 if block[0] == 0 else 2
        except MemoryError:
            return 73
    if mode == "tree":
        child = subprocess.Popen([sys.executable, "-B", "-m", __spec__.name, "sleep"])
        time.sleep(0.5)
        # Parent exit must not leave the sleeping child outside containment.
        return 0 if child.poll() is None else 3
    if mode == "sleep":
        time.sleep(10)
    if mode == "error":
        return 2
    time.sleep(0.15)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in {"success", "allocation", "tree", "sleep", "error"}:
        raise SystemExit("Only bounded synthetic modes are implemented")
    raise SystemExit(fixture_worker(sys.argv[1]))

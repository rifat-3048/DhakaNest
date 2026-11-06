"""Bounded metadata/property preparation; no substantial routing resource gate."""

import threading

from research.routing.windows_native.safety import memory


class Monitor:
    def __init__(self):
        self.peak = 0
        self.minimum_available = None
        self.failure = None
        self.stop = threading.Event()

    def check(self):
        value = memory()  # Native Windows counters only, not a routing engine.
        self.peak = max(self.peak, value["peak_working_bytes"])
        self.minimum_available = min(self.minimum_available or value["available_bytes"], value["available_bytes"])
        if self.failure or value["working_bytes"] > 512 * 1024 ** 2 or value["available_bytes"] < 256 * 1024 ** 2:
            raise MemoryError("Non-commute preparation memory safety stop")
        return value

    def __enter__(self):
        self.check()
        def poll():
            while not self.stop.wait(0.05):
                try:
                    self.check()
                except Exception as error:
                    self.failure = str(error)
                    break
        self.thread = threading.Thread(target=poll, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join()

    def report(self):
        return {"peak_process_working_bytes": self.peak, "minimum_available_physical_bytes": self.minimum_available,
                "monitor_failure": self.failure, "enforcement": "Polling between bounded per-profile allocations, not a hard cap"}

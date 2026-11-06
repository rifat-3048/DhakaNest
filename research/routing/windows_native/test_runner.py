"""Run all Stage B tests and measure actual native Windows process peak memory."""

import json
import sys
import unittest

from .safety import memory


def main():
    suite = unittest.defaultTestLoader.loadTestsFromName("research.routing.windows_native.tests.test_engine")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {"tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
              "skipped": len(result.skipped), "memory": memory(), "source_type": "synthetic_tests_only",
              "real_map_processed": False, "full_acquisition_executed": False}
    print(json.dumps(report, sort_keys=True))
    if not result.wasSuccessful() or result.skipped:
        sys.exit(1)


if __name__ == "__main__":
    main()

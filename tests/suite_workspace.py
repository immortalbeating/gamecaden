"""Manage one disposable workspace per unittest class, retaining failures."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest


def extended_path(path):
    """Allow cleanup of Windows long-path install fixtures, including UNC paths."""
    raw = str(path.absolute())
    if os.name != "nt" or raw.startswith("\\\\?\\"):
        return path
    return Path("\\\\?\\UNC\\" + raw[2:] if raw.startswith("\\\\") else "\\\\?\\" + raw)


def _issues(result):
    if result is None:
        return 0
    return len(result.failures) + len(result.errors) + len(result.unexpectedSuccesses)


class SuiteWorkspaceCase(unittest.TestCase):
    @classmethod
    def new_suite(cls, work):
        work.mkdir(parents=True, exist_ok=True)
        suite = Path(tempfile.mkdtemp(prefix="suite-", dir=work.resolve()))
        cls._suite_result = None
        cls._keep_suite = False
        cls.addClassCleanup(cls._finish_suite, suite, suite.stat())
        return suite

    def run(self, result=None):
        # The runner shares one result across classes. Count only this test's
        # failures (including subtests), errors and unexpected successes.
        cls = type(self)
        cls._suite_result = None  # Fail closed on interruption or an unknown runner.
        if result is not None and not isinstance(result, unittest.TestResult):
            return super().run(result)
        before = _issues(result)
        result = super().run(result)
        cls._last_count = _issues(result)
        cls._keep_suite |= result.shouldStop or cls._last_count != before
        cls._suite_result = result
        return result

    @classmethod
    def _finish_suite(cls, suite, created):
        # tearDownClass errors have reached the result. Earlier cleanup errors
        # are still buffered by unittest until all class cleanups have run.
        result = cls._suite_result
        cls._suite_result = None
        if (result is None or cls._keep_suite or _issues(result) != cls._last_count
                or getattr(cls, "tearDown_exceptions", ())):
            print(f"Retained test workspace: {suite}", file=sys.stderr)
            return
        if suite.resolve(strict=True) != suite or not os.path.samestat(created, suite.lstat()):
            raise RuntimeError(f"Refusing to remove a replaced test workspace: {suite}")
        shutil.rmtree(extended_path(suite))

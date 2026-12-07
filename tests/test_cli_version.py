"""Tests for lifecycle CLI version introspection."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest.mock import patch

import lifecycle


class TestCliVersion(unittest.TestCase):
    def test_version_flags_output_package_version(self) -> None:
        for flag in ("--version", "-V"):
            buf = io.StringIO()
            with (
                patch.object(lifecycle.metadata, "version", return_value="1.2.3"),
                contextlib.redirect_stdout(buf),
                self.assertRaises(SystemExit) as ctx,
            ):
                lifecycle.main([flag])
            self.assertEqual(ctx.exception.code, 0)
            self.assertEqual(buf.getvalue().strip(), "lifecycle 1.2.3")

    def test_version_falls_back_when_package_metadata_missing(self) -> None:
        buf = io.StringIO()
        with (
            patch.object(
                lifecycle.metadata,
                "version",
                side_effect=lifecycle.metadata.PackageNotFoundError,
            ),
            contextlib.redirect_stdout(buf),
            self.assertRaises(SystemExit) as ctx,
        ):
            lifecycle.main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertEqual(buf.getvalue().strip(), "lifecycle 0.1.0.dev0")


if __name__ == "__main__":
    unittest.main()

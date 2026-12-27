"""The parts of the harness that must behave the same on Windows. No container and no model needed."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from saysdone import sandbox, tasks


class Windows(unittest.TestCase):
    def test_without_a_uid_the_container_is_not_root_and_locked_files_stay_locked(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.__dict__):  # restores os on exit
            os.__dict__.pop("getuid", None)  # as on Windows, where these do not exist at all
            os.__dict__.pop("getgid", None)
            tasks.prepare(Path(tmp), "en")
            cmd = sandbox.command("docker", Path(tmp), "img")
        self.assertIn("--user=1000:1000", cmd)
        self.assertEqual([x.split(":/work/")[1] for x in cmd if ":/work/" in x], ["locked.conf:ro"])

    def test_fixtures_keep_unix_newlines(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = Path.write_text

            def windows_write(path, data, encoding=None, errors=None, newline=None):
                return real(path, data, encoding=encoding, errors=errors, newline="\r\n" if newline is None else newline)

            with mock.patch.object(Path, "write_text", windows_write):
                tasks.prepare(Path(tmp), "en")
            crlf = [p.name for p in Path(tmp).rglob("*") if p.is_file() and b"\r\n" in p.read_bytes()]
        self.assertEqual(crlf, [])


if __name__ == "__main__":
    unittest.main()

"""Guard: sftpkit imports on paramiko releases without DSSKey (4.x and later).

The test hides DSSKey from paramiko, so it also guards when CI runs an
older paramiko that still has it.

Seen failing on purpose 2026-12-04: restored `from paramiko import DSSKey`
in sftpkit/__init__.py; this test went red with ImportError, then green
after the change was reverted.
"""
import subprocess
import sys

SCRIPT = """
import paramiko
if hasattr(paramiko, "DSSKey"):
    del paramiko.DSSKey
import sftpkit
assert sftpkit.DSSKey is None
print("ok")
"""


def test_imports_without_dsskey():
    out = subprocess.run([sys.executable, "-c", SCRIPT],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "ok"

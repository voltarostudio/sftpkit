"""Guard: a failed connection raises its own error and nothing from cleanup.

pysftp printed "Exception ignored in: <function Connection.__del__ ...>
AttributeError: 'Connection' object has no attribute '_sftp_live'".

The fix has two layers: the attributes close() reads are set before anything
can fail, and __del__ never raises. Either one alone keeps this test green.

Seen failing on purpose 2026-12-04: removed both layers (the early attribute
setup and the try/except in __del__); this test went red, then green after
revert.
"""
import subprocess
import sys

SCRIPT = """
import gc, sys, tempfile, os
import sftpkit
kh = os.path.join(tempfile.mkdtemp(), "known_hosts")
open(kh, "w").write("other.example ssh-ed25519 "
    "AAAAC3NzaC1lZDI1NTE5AAAAIDBF6mYQZ6LS8bAuqH2KkJ5YuKUQfBRYw1wFLgDbsNbN\\n")
try:
    sftpkit.Connection("127.0.0.1", username="x", password="y",
                       cnopts=sftpkit.CnOpts(knownhosts=kh))
except sftpkit.SSHException as e:
    print("raised:", type(e).__name__)
gc.collect()
"""


def test_failed_connection_has_clean_teardown():
    out = subprocess.run([sys.executable, "-c", SCRIPT],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "raised: SSHException" in out.stdout
    assert "Exception ignored" not in out.stderr, out.stderr

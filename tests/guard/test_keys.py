"""Guard: RSA, ECDSA and Ed25519 keys log in from a path, with or without a
passphrase.

Seen failing on purpose 2026-12-04: replaced _load_private_key with pysftp's
RSA-only loading; the ecdsa and ed25519 cases went red, then green after
revert.
"""
import pytest

import sftpkit
from conftest import PASSPHRASE
from sftp_server import USER


@pytest.mark.parametrize("kind", ["rsa", "ecdsa", "ed25519"])
@pytest.mark.parametrize("encrypted", [False, True])
def test_key_login(server, cnopts, client_keys, kind, encrypted):
    path = client_keys[(kind, encrypted)]
    with sftpkit.Connection(
            "127.0.0.1", username=USER, private_key=path,
            private_key_pass=PASSPHRASE.decode() if encrypted else None,
            port=server.port, cnopts=cnopts) as sftp:
        assert sftp.pwd == "/"

import os
import sys

import paramiko
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa

sys.path.insert(0, os.path.dirname(__file__))
from sftp_server import SFTPTestServer, USER, PASSWORD  # noqa: E402

import sftpkit  # noqa: E402

PASSPHRASE = b"open sesame"


def _write_key(path, private_key, passphrase=None):
    enc = (serialization.BestAvailableEncryption(passphrase) if passphrase
           else serialization.NoEncryption())
    data = private_key.private_bytes(serialization.Encoding.PEM,
                                     serialization.PrivateFormat.OpenSSH, enc)
    path.write_bytes(data)
    os.chmod(path, 0o600)
    return str(path)


KEY_MAKERS = {
    "rsa": lambda: rsa.generate_private_key(public_exponent=65537,
                                            key_size=2048),
    "ecdsa": lambda: ec.generate_private_key(ec.SECP256R1()),
    "ed25519": ed25519.Ed25519PrivateKey.generate,
}


@pytest.fixture(scope="session")
def client_keys(tmp_path_factory):
    """Private key files: {(type, encrypted): path}, all authorised."""
    d = tmp_path_factory.mktemp("keys")
    keys = {}
    for name, make in KEY_MAKERS.items():
        k = make()
        keys[(name, False)] = _write_key(d / f"id_{name}", k)
        keys[(name, True)] = _write_key(d / f"id_{name}_enc", k, PASSPHRASE)
    return keys


@pytest.fixture(scope="session")
def server(tmp_path_factory, client_keys):
    root = tmp_path_factory.mktemp("remote")
    host_key = paramiko.RSAKey.generate(2048)
    authorized = [paramiko.PKey.from_path(p) for (n, enc), p in
                  client_keys.items() if not enc]
    srv = SFTPTestServer(str(root), host_key, authorized)
    srv.root_path = root
    yield srv
    srv.stop()


@pytest.fixture
def known_hosts(tmp_path, server):
    """A known_hosts file holding the server, as OpenSSH writes it."""
    path = tmp_path / "known_hosts"
    key = server.host_key
    path.write_text("[127.0.0.1]:%d %s %s\n"
                    % (server.port, key.get_name(), key.get_base64()))
    return str(path)


@pytest.fixture
def cnopts(known_hosts):
    return sftpkit.CnOpts(knownhosts=known_hosts)


@pytest.fixture
def sftp(server, cnopts):
    with sftpkit.Connection("127.0.0.1", username=USER, password=PASSWORD,
                            port=server.port, cnopts=cnopts) as conn:
        yield conn

"""Guard: host keys are checked, including servers on a port other than 22.

Seen failing on purpose 2026-12-04: (1) made CnOpts.get_hostkey return None
for unknown hosts, so test_unknown_host_is_refused went red; (2) removed the
`[host]:port` lookup, so test_nonstandard_port_known_hosts went red. Both
went green after revert.
"""
import paramiko
import pytest

import sftpkit
from sftp_server import USER, PASSWORD


def test_nonstandard_port_known_hosts(server, cnopts):
    with sftpkit.Connection("127.0.0.1", username=USER, password=PASSWORD,
                            port=server.port, cnopts=cnopts) as sftp:
        assert sftp.pwd == "/"


def test_bare_host_entry_still_works(server, tmp_path):
    path = tmp_path / "known_hosts"
    key = server.host_key
    path.write_text("127.0.0.1 %s %s\n" % (key.get_name(), key.get_base64()))
    opts = sftpkit.CnOpts(knownhosts=str(path))
    with sftpkit.Connection("127.0.0.1", username=USER, password=PASSWORD,
                            port=server.port, cnopts=opts) as sftp:
        assert sftp.pwd == "/"


def test_unknown_host_is_refused(server, tmp_path):
    path = tmp_path / "known_hosts"
    other = paramiko.RSAKey.generate(2048)
    path.write_text("other.example %s %s\n"
                    % (other.get_name(), other.get_base64()))
    opts = sftpkit.CnOpts(knownhosts=str(path))
    with pytest.raises(paramiko.SSHException):
        sftpkit.Connection("127.0.0.1", username=USER, password=PASSWORD,
                           port=server.port, cnopts=opts)


def test_wrong_host_key_is_refused(server, tmp_path):
    path = tmp_path / "known_hosts"
    other = paramiko.RSAKey.generate(2048)
    path.write_text("[127.0.0.1]:%d %s %s\n"
                    % (server.port, other.get_name(), other.get_base64()))
    opts = sftpkit.CnOpts(knownhosts=str(path))
    with pytest.raises(paramiko.SSHException):
        sftpkit.Connection("127.0.0.1", username=USER, password=PASSWORD,
                           port=server.port, cnopts=opts)

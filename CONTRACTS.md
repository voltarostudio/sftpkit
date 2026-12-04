# Contracts

One contract per module: what it **owns**, what it **promises**, and how it **fails**.

## `sftpkit/__init__.py`: `CnOpts` and `Connection`
- **Owns:** the SSH transport, the SFTP session, authentication and host-key checking.
- **Promises:**
  - The same public API as pysftp 0.2.9 (guard: `tests/guard/test_api_compat.py`).
  - Importing works with every supported paramiko, including 4.x and 5.x (guard: `test_import.py`).
  - An unknown host key is refused unless the caller sets `cnopts.hostkeys = None` themself (guard: `test_hostkeys.py`).
  - A server on a port other than 22 is checked against its `[host]:port` entry in `known_hosts` (guard: `test_hostkeys.py`).
  - RSA, Ed25519 and ECDSA private keys load from a path, with or without a passphrase (guard: `test_keys.py`).
- **Fails:** with the same exception types as pysftp: `SSHException` for host-key problems, `AuthenticationException` for a bad login, `CredentialException` when no username or key is found, and `ConnectionException` for a host name that does not resolve. A failed connection raises only its own error, with nothing extra from cleanup (guard: `test_cleanup.py`).

## `sftpkit/helpers.py`
- **Owns:** local path helpers and walk callbacks (`walktree`, `cd`, `reparent`, `path_advance`, `path_retreat`, `st_mode_to_int`, `WTCallbacks`, `known_hosts`).
- **Promises:** unchanged from pysftp 0.2.9.
- **Fails:** with the errors of the `os` calls underneath.

## `sftpkit/exceptions.py`
- **Owns:** `ConnectionException`, `CredentialException`, `HostKeysException`.
- **Promises:** the same names, bases and constructor arguments as pysftp 0.2.9.

## Generated file
- `tests/guard/pysftp_0.2.9_api.json` is produced by `tools/snapshot_api.py` from the first commit (pysftp 0.2.9 unchanged). Never edit it by hand.

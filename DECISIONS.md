# Decisions

Each number is labelled **MEASURED** (we have data), **TARGET** (we chose it) or **GUESS** (nobody knows yet). Change a decision only by editing this file, with the date and the reason.

## D1. What sftpkit is
A maintained, drop-in successor to `pysftp` 0.2.9. Code written for pysftp keeps working after one change:

```python
import sftpkit as pysftp
```

- pysftp 0.2.9 is the last release (2016-07-06) and gets about 11 million downloads a month. **MEASURED** (pypistats, 2026-12-04)
- It fails on import with paramiko 4 and later, because it imports `DSSKey`, which paramiko removed. **MEASURED** (line 14 of pysftp 0.2.9 `__init__.py`; paramiko is at 5.1.0 on 2026-12-04)

## D2. Compatibility comes first
- Every public name, method, signature and default of pysftp 0.2.9 stays. A guard test compares our API against a snapshot taken from the original source.
- Behaviour changes only to fix a bug that makes pysftp fail, and each such change is listed in `CHANGELOG.md` under "Differences from pysftp".
- Exceptions stay the same types, so `except` clauses written for pysftp still catch them.
- New features are allowed only when they add to the API and change nothing that exists.

## D3. Security defaults never get weaker
- Host-key checking stays on by default, as in pysftp. sftpkit never turns it off on its own, and never adds a shortcut that does.
- A server whose key is not in `known_hosts` is refused. A guard test holds this.

## D4. Supported versions
- Python 3.10 and later. **TARGET** (3.9 reached end of life in October 2025)
- paramiko 3.2 and later, including 4.x and 5.x. **TARGET** (3.2 added `PKey.from_path`, which detects the key type)
- CI runs the tests against the oldest and newest paramiko, on the oldest and newest Python.

## D5. Bugs fixed (the reasons people leave pysftp)
1. Import fails on paramiko 4 and later (`DSSKey` was removed).
2. Ed25519 and ECDSA keys are refused: pysftp only tries RSA, then DSA.
3. Servers on a port other than 22 fail host-key checking: OpenSSH saves them in `known_hosts` as `[host]:port`, and pysftp only looks up `host`.
4. A failed connection raises a second, confusing `AttributeError: 'Connection' object has no attribute '_sftp_live'` from `__del__`.
5. A missing space in the `known_hosts` warning ("disableHostKey").

## D6. Default private keys
When no password or key is given, the order stays pysftp's first (`~/.ssh/id_rsa`, then `~/.ssh/id_dsa`), followed by `~/.ssh/id_ed25519` and `~/.ssh/id_ecdsa`. RSA stays first so that nobody who has both an RSA and an Ed25519 key gets a different key after switching.

## D7. Licence and credit
BSD-3-Clause, the same as pysftp. The original copyright notice stays in `LICENSE` beside ours. The first commit is pysftp 0.2.9 unchanged, so every change we made can be seen in the history.

## D8. Name
`sftpkit`, a name of our own. We do not use the name `pysftp` for the package or the module, so nobody mistakes it for the original or installs both by accident.

## D9. Release
- 1.0.0 is the first release (2026-12-04), after the test suite passed against a real OpenSSH 10.5 server with RSA, ECDSA and Ed25519 keys (one with a passphrase). The owner left the release decision to Claude.
- Releases go to PyPI from a version tag, through GitHub Actions and PyPI Trusted Publishing, so no token exists to leak.

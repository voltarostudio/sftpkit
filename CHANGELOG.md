# Changelog

## 1.0.0 (2026-12-04)

First version, from pysftp 0.2.9.

### Differences from pysftp
- Imports with paramiko 4 and 5, which removed `DSSKey`. `sftpkit.DSSKey` is `None` there.
- Loads Ed25519 and ECDSA private keys from a path, with or without a passphrase.
- Checks a server on a port other than 22 against its `[host]:port` entry in `known_hosts`. `CnOpts.get_hostkey` takes an optional `port` argument.
- With no `private_key` given, tries `~/.ssh/id_ed25519` and `~/.ssh/id_ecdsa` after `id_rsa` and `id_dsa`.
- Accepts any loaded `paramiko.PKey` as `private_key`, not only `RSAKey`.
- A failed connection no longer raises a second `AttributeError` from `__del__`.
- `get_r` creates the local folder when it does not exist. pysftp failed with `FileNotFoundError`.
- Fixed a missing space in the `known_hosts` warning.
- Requires Python 3.10 or later and paramiko 3.2 or later.

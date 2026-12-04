# Moving from pysftp to sftpkit

## 1. Swap the package

```bash
pip uninstall pysftp
pip install sftpkit
```

In `requirements.txt`, replace `pysftp` with `sftpkit`. In `pyproject.toml`, replace it in `dependencies`. If you pinned `paramiko<4` to keep pysftp importing, remove the pin.

## 2. Change the import

```python
import sftpkit as pysftp
```

If you import names directly, change only the module name:

```python
from sftpkit import Connection, CnOpts
```

The rest of your code stays as it is: the same classes, methods, arguments, defaults and exceptions.

## 3. Errors this fixes

| What you saw with pysftp | With sftpkit |
|---|---|
| `ImportError: cannot import name 'DSSKey' from 'paramiko'` | Imports on paramiko 3.2 to 5.x. |
| An Ed25519 or ECDSA key refused when passed as `private_key` | Loaded, with or without `private_key_pass`. |
| `SSHException: No hostkey for host ... found.` for a server on a port other than 22 that is in `known_hosts` | The `[host]:port` entry OpenSSH writes is found. |
| `AttributeError: 'Connection' object has no attribute '_sftp_live'` after a failed connection | Only the real error is raised. |
| `FileNotFoundError` from `get_r` when the local folder does not exist | The folder is created. |

## 4. Host keys

Host keys are checked exactly as in pysftp. If you set `cnopts.hostkeys = None` only because a server on a custom port was not found in `known_hosts`, you can remove that line now:

```python
cnopts = pysftp.CnOpts()            # reads ~/.ssh/known_hosts
with pysftp.Connection("example.com", port=2222, username="deploy",
                       cnopts=cnopts) as sftp:
    ...
```

To add a server to `known_hosts`:

```bash
ssh-keyscan -p 2222 example.com >> ~/.ssh/known_hosts
```

Check the fingerprint against one from the server's owner before you trust it.

## 5. Requirements

Python 3.10 or later, and paramiko 3.2 or later.

Something in your code behaves differently after the switch? [Open an issue](https://github.com/voltarostudio/sftpkit/issues) with the pysftp code that worked: keeping pysftp's behaviour is this project's first rule.

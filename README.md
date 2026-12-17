# sftpkit

A maintained successor to [pysftp](https://pypi.org/project/pysftp/), with the same API.

pysftp 0.2.9 was released in 2016 and has not changed since. It fails on import with paramiko 4 and later:

```
ImportError: cannot import name 'DSSKey' from 'paramiko'
```

sftpkit is pysftp 0.2.9 with that fixed, along with the bugs listed below.

## Switch from pysftp

```bash
pip uninstall pysftp
pip install sftpkit
```

Then change one line:

```python
import sftpkit as pysftp
```

The rest of your code stays the same:

```python
with pysftp.Connection("example.com", username="deploy",
                       private_key="~/.ssh/id_ed25519") as sftp:
    sftp.put("report.csv", "/uploads/report.csv")
```

Step by step, with the errors this fixes: [MIGRATING.md](https://github.com/voltarostudio/sftpkit/blob/main/MIGRATING.md).

## Differences from pysftp 0.2.9

- Works with paramiko 3.2 through 5.x.
- Loads Ed25519 and ECDSA private keys. pysftp tried only RSA, then DSA.
- Checks a server on a port other than 22 against its `[host]:port` entry in `known_hosts`, the form OpenSSH writes.
- When `private_key` is not given, tries `~/.ssh/id_ed25519` and `~/.ssh/id_ecdsa` after pysftp's `id_rsa` and `id_dsa`.
- `get_r` creates the local folder when it does not exist.
- A failed connection raises only its own error. pysftp also raised `AttributeError: 'Connection' object has no attribute '_sftp_live'` while cleaning up.

Every public name, method, argument and default of pysftp 0.2.9 is kept, and the exception types are the same. A test checks this against the original source on every change.

Host keys are checked as in pysftp: a server must be in your `known_hosts`, unless you set `cnopts.hostkeys = None`.

## Requirements

Python 3.10 or later, and paramiko 3.2 or later.

## Credit

sftpkit began as pysftp 0.2.9 by Dundee Media & Technology, Inc, under the BSD 3-Clause licence. The first commit in this repository is that release, unchanged, so each of our changes can be read in the history.

## Licence

BSD 3-Clause. See [LICENSE](https://github.com/voltarostudio/sftpkit/blob/main/LICENSE).

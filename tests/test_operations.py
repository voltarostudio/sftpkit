"""Everyday operations against the local test server."""
import io
import os
import stat

import pytest

import sftpkit
from sftp_server import USER, PASSWORD


@pytest.fixture
def remote_dir(sftp, server, request):
    """A fresh remote folder per test, made the working directory."""
    name = "t_" + request.node.name.replace("[", "_").replace("]", "")
    sftp.mkdir("/" + name)
    sftp.chdir("/" + name)
    return server.root_path / name


def test_put_get_roundtrip(sftp, remote_dir, tmp_path):
    src = tmp_path / "a.txt"
    src.write_bytes(b"hello sftp\n" * 100)
    sizes = []
    sftp.put(str(src), "a.txt", callback=lambda done, total: sizes.append(done))
    assert (remote_dir / "a.txt").read_bytes() == src.read_bytes()
    assert sizes and sizes[-1] == src.stat().st_size
    dst = tmp_path / "b.txt"
    sftp.get("a.txt", str(dst))
    assert dst.read_bytes() == src.read_bytes()


def test_preserve_mtime(sftp, remote_dir, tmp_path):
    src = tmp_path / "old.txt"
    src.write_text("x")
    os.utime(src, (1_000_000_000, 1_000_000_000))
    sftp.put(str(src), "old.txt", preserve_mtime=True)
    assert int(sftp.stat("old.txt").st_mtime) == 1_000_000_000
    dst = tmp_path / "back.txt"
    sftp.get("old.txt", str(dst), preserve_mtime=True)
    assert int(dst.stat().st_mtime) == 1_000_000_000


def test_putfo_getfo(sftp, remote_dir):
    sftp.putfo(io.BytesIO(b"in memory"), "mem.bin")
    out = io.BytesIO()
    sftp.getfo("mem.bin", out)
    assert out.getvalue() == b"in memory"


def test_listing_and_tests(sftp, remote_dir):
    sftp.makedirs("x/y/z")
    sftp.putfo(io.BytesIO(b"1"), "x/f.txt")
    assert sorted(sftp.listdir("x")) == ["f.txt", "y"]
    assert {a.filename for a in sftp.listdir_attr("x")} == {"f.txt", "y"}
    assert sftp.isdir("x/y/z") and not sftp.isfile("x/y/z")
    assert sftp.isfile("x/f.txt") and not sftp.isdir("x/f.txt")
    assert sftp.exists("x/f.txt") and not sftp.exists("nope")
    assert sftp.lexists("x/f.txt")


def test_rename_remove_rmdir(sftp, remote_dir):
    sftp.putfo(io.BytesIO(b"1"), "one.txt")
    sftp.rename("one.txt", "two.txt")
    assert sftp.listdir() == ["two.txt"]
    sftp.remove("two.txt")
    sftp.mkdir("empty")
    sftp.rmdir("empty")
    assert sftp.listdir() == []


def test_chmod_octal_style(sftp, remote_dir):
    sftp.putfo(io.BytesIO(b"1"), "m.txt")
    sftp.chmod("m.txt", 640)  # pysftp reads 640 as octal 0o640
    assert stat.S_IMODE(sftp.stat("m.txt").st_mode) == 0o640


def test_cd_context_and_pwd(sftp, remote_dir):
    sftp.mkdir("sub")
    start = sftp.pwd
    with sftp.cd("sub"):
        assert sftp.pwd == start + "/sub"
    assert sftp.pwd == start


def test_put_r_get_r(sftp, remote_dir, tmp_path):
    local = tmp_path / "tree"
    (local / "a" / "b").mkdir(parents=True)
    (local / "top.txt").write_text("top")
    (local / "a" / "b" / "deep.txt").write_text("deep")
    sftp.mkdir("tree")
    sftp.put_r(str(local), "tree")
    assert (remote_dir / "tree" / "a" / "b" / "deep.txt").read_text() == "deep"
    back = tmp_path / "back"
    back.mkdir()
    sftp.get_r("tree", str(back))
    found = {p.name for p in back.rglob("*.txt")}
    assert found == {"top.txt", "deep.txt"}


def test_walktree(sftp, remote_dir):
    sftp.makedirs("w/d")
    sftp.putfo(io.BytesIO(b"1"), "w/d/f.txt")
    cb = sftpkit.WTCallbacks()
    sftp.walktree("w", cb.file_cb, cb.dir_cb, cb.unk_cb)
    assert cb.flist == ["w/d/f.txt"]
    assert cb.dlist == ["w/d"]


def test_symlink_readlink(sftp, remote_dir):
    sftp.putfo(io.BytesIO(b"1"), "target.txt")
    sftp.symlink("target.txt", "link.txt")
    assert sftp.readlink("link.txt").endswith("target.txt")


def test_open_read_write(sftp, remote_dir):
    with sftp.open("o.txt", "w") as f:
        f.write(b"written")
    with sftp.open("o.txt") as f:
        assert f.read() == b"written"


def test_execute(sftp):
    assert sftp.execute("echo hi") == [b"ran: echo hi\n"]


def test_default_path(server, cnopts):
    (server.root_path / "start").mkdir(exist_ok=True)
    with sftpkit.Connection("127.0.0.1", username=USER, password=PASSWORD,
                            port=server.port, cnopts=cnopts,
                            default_path="/start") as sftp:
        assert sftp.pwd == "/start"


def test_bad_password(server, cnopts):
    with pytest.raises(sftpkit.AuthenticationException):
        sftpkit.Connection("127.0.0.1", username=USER, password="wrong",
                           port=server.port, cnopts=cnopts)


def test_unresolvable_host_raises_connection_exception(cnopts):
    cnopts.hostkeys = None
    with pytest.raises(sftpkit.ConnectionException):
        sftpkit.Connection("no-such-host.invalid", username="u",
                           password="p", cnopts=cnopts)


def test_get_r_creates_missing_local_dir(sftp, remote_dir, tmp_path):
    """pysftp failed with FileNotFoundError when localdir did not exist."""
    sftp.makedirs("t/a/b")
    sftp.putfo(io.BytesIO(b"1"), "t/a/b/f.txt")
    with sftp.cd("t"):
        sftp.get_r(".", str(tmp_path / "new" / "dest"))
    assert (tmp_path / "new" / "dest" / "a" / "b" / "f.txt").read_bytes() == b"1"

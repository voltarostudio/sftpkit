"""A small SFTP server for the tests, built on paramiko, serving a local folder.

It accepts the user "tester" with the password "secret", or any public key
listed in `authorized_keys`.
"""
import os
import socket
import threading
import time

import paramiko
from paramiko import SFTPAttributes, SFTPHandle, SFTPServer
from paramiko.sftp import SFTP_OK, SFTP_FAILURE

USER = "tester"
PASSWORD = "secret"


class _Server(paramiko.ServerInterface):
    def __init__(self, authorized_keys):
        self.authorized_keys = authorized_keys

    def check_auth_password(self, username, password):
        if username == USER and password == PASSWORD:
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED

    def check_auth_publickey(self, username, key):
        if username == USER and any(
                key.get_name() == k.get_name() and key.asbytes() == k.asbytes()
                for k in self.authorized_keys):
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED

    def get_allowed_auths(self, username):
        return "password,publickey"

    def check_channel_request(self, kind, chanid):
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_channel_exec_request(self, channel, command):
        def reply():
            # let paramiko answer the exec request before replying
            time.sleep(0.2)
            channel.send(b"ran: " + command + b"\n")
            channel.send_exit_status(0)
            channel.close()
        threading.Thread(target=reply, daemon=True).start()
        return True


class _Handle(SFTPHandle):
    def stat(self):
        try:
            return SFTPAttributes.from_stat(os.fstat(self.readfile.fileno()))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)

    def chattr(self, attr):
        return SFTP_OK


class _SFTP(paramiko.SFTPServerInterface):
    root = None  # set per server

    def _local(self, path):
        path = os.path.normpath("/" + path.lstrip("/")).lstrip("/")
        return os.path.join(self.root, path)

    def canonicalize(self, path):
        return os.path.normpath("/" + path.lstrip("/"))

    def list_folder(self, path):
        local = self._local(path)
        try:
            out = []
            for name in os.listdir(local):
                attr = SFTPAttributes.from_stat(
                    os.lstat(os.path.join(local, name)))
                attr.filename = name
                out.append(attr)
            return out
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)

    def stat(self, path):
        try:
            return SFTPAttributes.from_stat(os.stat(self._local(path)))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)

    def lstat(self, path):
        try:
            return SFTPAttributes.from_stat(os.lstat(self._local(path)))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)

    def open(self, path, flags, attr):
        local = self._local(path)
        try:
            fd = os.open(local, flags | getattr(os, "O_BINARY", 0), 0o644)
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)
        if flags & os.O_WRONLY:
            mode = "ab" if flags & os.O_APPEND else "wb"
        elif flags & os.O_RDWR:
            mode = "a+b" if flags & os.O_APPEND else "r+b"
        else:
            mode = "rb"
        f = os.fdopen(fd, mode)
        handle = _Handle(flags)
        handle.filename = local
        handle.readfile = f
        handle.writefile = f
        return handle

    def remove(self, path):
        try:
            os.remove(self._local(path))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)
        return SFTP_OK

    def rename(self, oldpath, newpath):
        try:
            os.rename(self._local(oldpath), self._local(newpath))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)
        return SFTP_OK

    def mkdir(self, path, attr):
        try:
            os.mkdir(self._local(path))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)
        return SFTP_OK

    def rmdir(self, path):
        try:
            os.rmdir(self._local(path))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)
        return SFTP_OK

    def chattr(self, path, attr):
        local = self._local(path)
        try:
            if attr._flags & attr.FLAG_PERMISSIONS:
                os.chmod(local, attr.st_mode)
            if attr._flags & attr.FLAG_AMTIME:
                os.utime(local, (attr.st_atime, attr.st_mtime))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)
        return SFTP_OK

    def symlink(self, target_path, path):
        try:
            os.symlink(target_path, self._local(path))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)
        return SFTP_OK

    def readlink(self, path):
        try:
            return os.readlink(self._local(path))
        except OSError as e:
            return SFTPServer.convert_errno(e.errno)


class SFTPTestServer:
    """Serve `root` over SFTP on 127.0.0.1 at a free port, in a thread."""

    def __init__(self, root, host_key, authorized_keys=()):
        self.root = root
        self.host_key = host_key
        self.authorized_keys = list(authorized_keys)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(10)
        self.port = self.sock.getsockname()[1]
        self._stop = False
        self._transports = []
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self):
        sftp_cls = type("RootedSFTP", (_SFTP,), {"root": self.root})
        while not self._stop:
            try:
                client, _ = self.sock.accept()
            except OSError:
                return
            t = paramiko.Transport(client)
            t.add_server_key(self.host_key)
            t.set_subsystem_handler("sftp", SFTPServer, sftp_cls)
            self._transports.append(t)
            try:
                t.start_server(server=_Server(self.authorized_keys))
            except (paramiko.SSHException, EOFError, OSError):
                continue

    def stop(self):
        self._stop = True
        for t in self._transports:
            t.close()
        self.sock.close()

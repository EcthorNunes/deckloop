from __future__ import annotations

import getpass
import posixpath
import socket
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import paramiko

from deckloop.core.config import DeckConfig


@dataclass
class CommandResult:
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0


class SSHAdapter:
    """Persistent SSH/SFTP adapter powered by Paramiko."""

    def __init__(
        self,
        deck: DeckConfig,
        password_prompt: Callable[[str], str] | None = None,
    ) -> None:
        self.deck = deck
        self._password_prompt = password_prompt or (lambda prompt: getpass.getpass(prompt))
        self._client: paramiko.SSHClient | None = None
        self._password: str | None = None

    def __enter__(self) -> SSHAdapter:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @property
    def target(self) -> str:
        return f"{self.deck.user}@{self.deck.host}"

    def close(self) -> None:
        """Close the active SSH connection, if any."""
        if self._client is not None:
            self._client.close()
            self._client = None

    def _connect(self, timeout: int = 10) -> paramiko.SSHClient:
        """Return an active SSHClient, connecting and authenticating if needed."""
        if self._client is not None:
            transport = self._client.get_transport()
            if transport is not None and transport.is_active():
                return self._client
            self.close()

        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        connect_kwargs: dict[str, object] = {
            "hostname": self.deck.host,
            "port": self.deck.port,
            "username": self.deck.user,
            "timeout": timeout,
            "allow_agent": True,
            "look_for_keys": True,
        }
        if self.deck.identity_file:
            connect_kwargs["key_filename"] = self.deck.identity_file
        if self._password is not None:
            connect_kwargs["password"] = self._password

        try:
            client.connect(**connect_kwargs)
        except paramiko.SSHException as exc:
            is_auth_needed = isinstance(exc, paramiko.AuthenticationException) or (
                "No authentication methods available" in str(exc)
            )
            if not is_auth_needed or self._password is not None:
                if self._password is not None:
                    self._password = None
                raise
            password = self._password_prompt(f"{self.target}'s password: ")
            self._password = password
            connect_kwargs["password"] = password
            client.connect(**connect_kwargs)

        self._client = client
        return client

    def run(
        self,
        remote_command: str,
        timeout: int = 15,
        stdin_data: str | None = None,
    ) -> CommandResult:
        """Execute a command on the Steam Deck over SSH."""
        try:
            client = self._connect(timeout=min(timeout, 10))
            stdin_ch, stdout_ch, stderr_ch = client.exec_command(remote_command, timeout=timeout)
            if stdin_data is not None:
                stdin_ch.write(stdin_data)
                stdin_ch.flush()
                stdin_ch.channel.shutdown_write()
            stdout = stdout_ch.read().decode("utf-8", errors="replace").strip()
            stderr = stderr_ch.read().decode("utf-8", errors="replace").strip()
            returncode = stdout_ch.channel.recv_exit_status()
            return CommandResult(returncode=returncode, stdout=stdout, stderr=stderr)
        except paramiko.AuthenticationException as exc:
            return CommandResult(returncode=1, stdout="", stderr=f"Authentication failed: {exc}")
        except (paramiko.SSHException, socket.timeout, OSError) as exc:
            self.close()
            return CommandResult(returncode=1, stdout="", stderr=str(exc))

    def run_bash(
        self,
        script: str,
        sudo: bool = False,
        timeout: int = 30,
    ) -> CommandResult:
        """Execute a bash script remotely, optionally with sudo using the session password."""
        escaped = script.replace("'", "'\\''")
        bash_cmd = f"bash -lc '{escaped}'"
        if not sudo:
            return self.run(bash_cmd, timeout=timeout)

        if self._password is not None:
            return self.run(
                f"sudo -S -p '' {bash_cmd}",
                timeout=timeout,
                stdin_data=f"{self._password}\n",
            )

        res = self.run(f"sudo -n {bash_cmd}", timeout=timeout)
        if not res.ok and "a password is required" in res.stderr:
            self._password = self._password_prompt(f"[sudo] password for {self.target}: ")
            return self.run(
                f"sudo -S -p '' {bash_cmd}",
                timeout=timeout,
                stdin_data=f"{self._password}\n",
            )
        return res

    def upload(self, local_path: Path, remote_path: str, recursive: bool = False) -> CommandResult:
        """Copy a local file or directory to the Steam Deck via SFTP."""
        try:
            client = self._connect()
            sftp = client.open_sftp()
            try:
                if local_path.is_dir():
                    if not recursive:
                        return CommandResult(
                            returncode=1,
                            stdout="",
                            stderr=f"'{local_path}' is a directory; pass recursive=True.",
                        )
                    self._upload_dir(sftp, local_path, remote_path)
                else:
                    self._ensure_remote_dir(sftp, posixpath.dirname(remote_path))
                    sftp.put(str(local_path), remote_path)
            finally:
                sftp.close()
            return CommandResult(returncode=0, stdout="", stderr="")
        except paramiko.AuthenticationException as exc:
            return CommandResult(returncode=1, stdout="", stderr=f"Authentication failed: {exc}")
        except (paramiko.SSHException, socket.timeout, OSError) as exc:
            self.close()
            return CommandResult(returncode=1, stdout="", stderr=str(exc))

    @staticmethod
    def _ensure_remote_dir(sftp: paramiko.SFTPClient, remote_dir: str) -> None:
        if not remote_dir or remote_dir == "/":
            return
        parts = remote_dir.strip("/").split("/")
        current = "/" if remote_dir.startswith("/") else ""
        for part in parts:
            current = posixpath.join(current, part) if current else part
            try:
                sftp.stat(current)
            except FileNotFoundError:
                sftp.mkdir(current)

    def _upload_dir(self, sftp: paramiko.SFTPClient, local_dir: Path, remote_dir: str) -> None:
        self._ensure_remote_dir(sftp, remote_dir)
        for item in local_dir.iterdir():
            target = posixpath.join(remote_dir, item.name)
            if item.is_dir():
                self._upload_dir(sftp, item, target)
            else:
                sftp.put(str(item), target)

    def check_connection(self) -> CommandResult:
        return self.run("echo ok")

    def check_decky_service(self) -> CommandResult:
        return self.run("systemctl is-active plugin_loader.service")

    def check_plugins_dir(self) -> CommandResult:
        return self.run(f'test -d "{self.deck.remote_plugins_dir}" && echo exists')

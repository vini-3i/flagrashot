# o instalador só vem do repositório oficial e só roda se o SHA-256 conferir

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QUrl, Signal
from PySide6.QtNetwork import (QNetworkAccessManager, QNetworkProxyFactory, QNetworkReply,
                               QNetworkRequest)

from flagra import REPOSITORY, VERSION
from flagra.core import windows
from flagra.core.i18n import tr

DOWNLOAD_PREFIX = f"https://github.com/{REPOSITORY}/releases/download/"
MANIFEST_URL = f"https://github.com/{REPOSITORY}/releases/latest/download/update.json"
API_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
SITE_URL = "https://flagrashot.shardweb.app"
SITE_MANIFEST_URL = f"{SITE_URL}/update.json"
SITE_DOWNLOAD_PAGE = f"{SITE_URL}/download"
ASSET_NAME = "FlagraSetup.exe"
USER_AGENT = "Flagra-Updater"
MAX_SIZE = 200 * 1024 * 1024
CHECK_TIMEOUT_MS = 15000
DOWNLOAD_TIMEOUT_MS = 10 * 60 * 1000
STALL_MS = 30000
TEMP_PREFIX = "flagra-update-"


@dataclass(frozen=True)
class Release:
    version: str
    url: str
    sha256: str


def version_tuple(text):
    if not isinstance(text, str):
        return None
    match = re.fullmatch(r"v?(\d{1,6})\.(\d{1,6})\.(\d{1,6})", text)
    return tuple(map(int, match.groups())) if match else None


def parse_release(data, current=VERSION):
    if not isinstance(data, dict):
        raise ValueError("resposta inesperada")
    if data.get("draft") or data.get("prerelease"):
        return None
    tag = data.get("tag_name")
    found = version_tuple(tag)
    if not found:
        raise ValueError("resposta sem versão")
    if found <= version_tuple(current):
        return None
    expected = f"{DOWNLOAD_PREFIX}{tag}/{ASSET_NAME}"
    for asset in data.get("assets") or []:
        url = asset.get("browser_download_url") or ""
        digest = re.fullmatch(r"sha256:([0-9a-f]{64})", asset.get("digest") or "")
        # endereço exato: só o começo ainda deixaria passar ".."
        if asset.get("name") == ASSET_NAME and url == expected and digest:
            return Release(".".join(map(str, found)), url, digest.group(1))
    raise ValueError("versão nova sem instalador conferível")


def parse_manifest(data, current=VERSION):
    if not isinstance(data, dict):
        raise ValueError("resposta inesperada")
    found = version_tuple(data.get("version"))
    digest = data.get("sha256")
    if not found or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("update.json incompleto")
    if found <= version_tuple(current):
        return None
    version = ".".join(map(str, found))
    return Release(version, f"{DOWNLOAD_PREFIX}v{version}/{ASSET_NAME}", digest)


SOURCES = ((MANIFEST_URL, parse_manifest), (API_URL, parse_release),
           (SITE_MANIFEST_URL, parse_manifest))


def save_verified(content, sha256):
    if hashlib.sha256(content).hexdigest() != sha256:
        raise OSError(tr("O arquivo baixado veio diferente do original, então cancelei a atualização."))
    path = Path(tempfile.mkdtemp(prefix=TEMP_PREFIX)) / ASSET_NAME
    path.write_bytes(content)
    return path


def remove_old_downloads():
    for folder in Path(tempfile.gettempdir()).glob(f"{TEMP_PREFIX}*"):
        shutil.rmtree(folder, ignore_errors=True)


def run_installer(path):
    subprocess.Popen([str(path), "--atualizar"], env=windows.independent_environment())


def can_self_update():
    return getattr(sys, "frozen", False)


class Updater(QObject):
    available = Signal(object)
    up_to_date = Signal()
    downloaded = Signal(object)
    failed = Signal(str)
    download_failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        QNetworkProxyFactory.setUseSystemConfiguration(True)
        self.network = QNetworkAccessManager(self)
        self.transports = (self._qt, self._curl)
        self.checking = self.downloading = False


    def _fetch(self, url, timeout, finished, transports):
        first, rest = transports[0], transports[1:]

        def done(content):
            if content is None and rest:
                self._fetch(url, timeout, finished, rest)
            else:
                finished(content)

        try:
            first(url, timeout, done)
        except OSError:
            done(None)

    def _qt(self, url, timeout, finished):
        request = QNetworkRequest(QUrl(url))
        request.setRawHeader(b"User-Agent", USER_AGENT.encode())
        request.setTransferTimeout(min(timeout, STALL_MS))
        reply = self.network.get(request)

        def limit(received, total):
            if max(received, total) > MAX_SIZE:
                reply.abort()

        def done():
            reply.deleteLater()
            status = reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)
            ok = reply.error() == QNetworkReply.NoError and status == 200
            finished(bytes(reply.readAll()) if ok else None)

        reply.downloadProgress.connect(limit)
        reply.finished.connect(done)

    def _curl(self, url, timeout, finished):
        handle, name = tempfile.mkstemp(prefix="flagra-curl-")
        os.close(handle)
        target = Path(name)
        process = QProcess(self)
        ended = []

        def end():
            if ended:
                return
            ended.append(True)
            content = None
            try:
                if process.exitStatus() == QProcess.NormalExit and process.exitCode() == 0:
                    content = target.read_bytes() or None
                target.unlink(missing_ok=True)
            except OSError:
                pass
            process.deleteLater()
            finished(content)

        process.finished.connect(lambda *_: end())
        process.errorOccurred.connect(lambda reason: reason == QProcess.FailedToStart and end())
        process.start(windows.system_exe("curl.exe"), [
            "--silent", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https",
            "--max-filesize", str(MAX_SIZE), "--max-time", str(timeout // 1000),
            "--user-agent", USER_AGENT, "--output", str(target), url])


    def check(self):
        if not self.checking:
            self.checking = True
            self._check_source(0)

    def _check_source(self, index):
        if index == len(SOURCES):
            self.checking = False
            self.failed.emit(tr("Não deu para procurar. Sua internet está funcionando?"))
            return
        url, parse = SOURCES[index]

        def answered(content):
            try:
                if content is None:
                    raise ValueError("sem resposta")
                release = parse(json.loads(content))
            except (ValueError, TypeError, AttributeError):
                self._check_source(index + 1)
                return
            self.checking = False
            if release:
                self.available.emit(release)
            else:
                self.up_to_date.emit()

        self._fetch(url, CHECK_TIMEOUT_MS, answered, self.transports)


    def download(self, release):
        if not self.downloading:
            self.downloading = True
            self._download(release, self.transports)

    def _download(self, release, transports):
        def answered(content):
            try:
                if content is None:
                    raise OSError(tr("O download falhou. Tente de novo daqui a pouco."))
                path = save_verified(content, release.sha256)
            except OSError as error:
                if transports[1:]:
                    self._download(release, transports[1:])
                    return
                self.downloading = False
                self.download_failed.emit(str(error))
                return
            self.downloading = False
            self.downloaded.emit(path)

        self._fetch(release.url, DOWNLOAD_TIMEOUT_MS, answered, transports[:1])

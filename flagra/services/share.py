import json
import re
import time
from dataclasses import asdict, dataclass

from PySide6.QtCore import QBuffer, QIODevice, QObject, QTimer, QUrl
from PySide6.QtNetwork import (QNetworkAccessManager, QNetworkProxyFactory, QNetworkReply,
                               QNetworkRequest)

from flagra.core.i18n import tr
from flagra.services.updater import SITE_URL

# vazio esconde o recurso inteiro
SITE = SITE_URL
API = "/api/v1/images"
MAX_SIZE = 10 * 1024 * 1024
MAX_ANSWER = 4096
STALL_MS = 30000
MAX_LINKS = 500
RETRY_MS = 4000
ID = re.compile(r"[0-9a-f]{24}")
KEY = re.compile(r"[\w-]{32}", re.ASCII)
OK, CREATED, REMOVED, REFUSED, MISSING, TOO_BIG, TOO_MANY, BUSY = 200, 201, 204, 403, 404, 413, 429, 503
LIVE, REVIEW, GONE = "live", "review", "gone"


@dataclass(frozen=True)
class Link:
    id: str
    key: str
    created: int
    expires: int

    @property
    def url(self):
        """A página da imagem. Com .png no fim, abre só a imagem."""
        return f"{SITE}/img/{self.id}"


def enabled():
    return bool(SITE)


def _link(data):
    if not isinstance(data, dict):
        return None
    ident, key, created, expires = (data.get(name) for name in ("id", "key", "created", "expires"))
    if not (isinstance(ident, str) and ID.fullmatch(ident) and isinstance(key, str) and KEY.fullmatch(key)):
        return None
    if type(created) is not int or type(expires) is not int or not 0 < created < expires < 10 ** 11:
        return None
    return Link(ident, key, created, expires)


def _field(content, name):
    try:
        return json.loads(content)[name]
    except (ValueError, TypeError, KeyError, RecursionError):
        return None


def parse_answer(content):
    """O endereço é montado aqui: do servidor só vem o código, já conferido."""
    try:
        data = json.loads(content)
        # as duas datas são do site: o relógio deste computador pode estar errado
        return _link({**data, "created": data["created"] // 1000, "expires": data["expires"] // 1000})
    except (ValueError, TypeError, KeyError, RecursionError):
        return None


def load(config, now=None):
    now = now or time.time()
    try:
        saved = json.loads(config.get("links") or "[]")
    except ValueError:
        return []
    links = [_link(item) for item in saved] if isinstance(saved, list) else []
    return [link for link in links if link and link.expires > now]


def _store(config, links):
    config.set("links", json.dumps([asdict(link) for link in links[:MAX_LINKS]]))


def remember(config, link):
    _store(config, [link, *load(config)])


def forget(config, link):
    _store(config, [other for other in load(config) if other.id != link.id])


def as_png(pixmap):
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    return bytes(buffer.data()) if pixmap.save(buffer, "PNG") else b""


class Sharer(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.network = None
        self.active = 0

    def _request(self, path):
        if self.network is None:
            QNetworkProxyFactory.setUseSystemConfiguration(True)
            self.network = QNetworkAccessManager(self)
        request = QNetworkRequest(QUrl(f"{SITE}{path}"))
        request.setRawHeader(b"User-Agent", b"FlagraShot")
        request.setAttribute(QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.ManualRedirectPolicy)
        request.setTransferTimeout(STALL_MS)
        return request

    def _follow(self, reply, finished):
        self.active += 1

        def limit(received, total):
            if max(received, total) > MAX_ANSWER:
                reply.abort()

        def done():
            self.active -= 1
            reply.deleteLater()
            status = reply.attribute(QNetworkRequest.HttpStatusCodeAttribute) or 0
            cut = reply.error() == QNetworkReply.OperationCanceledError
            finished(0 if cut else status, b"" if cut else bytes(reply.readAll()))

        reply.downloadProgress.connect(limit)
        reply.finished.connect(done)

    def publish(self, pixmap, finished):
        """finished(link, erro, em_análise): só um dos dois primeiros vem preenchido."""
        content = as_png(pixmap)
        if not content or len(content) > MAX_SIZE:
            finished(None, tr("A imagem é grande demais para virar link. O limite é 10 MB."))
            return
        request = self._request(API)
        request.setHeader(QNetworkRequest.ContentTypeHeader, "image/png")

        def send(last):
            self._follow(self.network.post(request, content), lambda status, answer: answered(status, answer, last))

        def answered(status, answer, last):
            link = parse_answer(answer) if status == CREATED else None
            if link:
                finished(link, None, _field(answer, "status") == REVIEW)
            elif status == BUSY and not last and _field(answer, "error") == "ocupado":
                QTimer.singleShot(RETRY_MS, self, lambda: send(last=True))
            elif status == TOO_MANY and _field(answer, "error") == "limite_dia":
                finished(None, tr("Você chegou ao limite de links de hoje."))
            elif status == TOO_MANY:
                finished(None, tr("Muitos links em pouco tempo. Espere um minuto."))
            elif status == REFUSED:
                finished(None, tr("O site não aceita essa imagem."))
            elif status == TOO_BIG:
                finished(None, tr("A imagem é grande demais para virar link. O limite é 10 MB."))
            elif status:
                finished(None, tr("O site não conseguiu receber a imagem agora."))
            else:
                finished(None, tr("Não consegui falar com o site. Sua internet está funcionando?"))

        send(last=False)

    def _owned(self, link):
        request = self._request(f"{API}/{link.id}")
        request.setRawHeader(b"Authorization", f"Bearer {link.key}".encode())
        return request

    def check(self, link, finished):
        """finished(situação): LIVE, REVIEW, GONE ou None se não deu para saber."""
        def answered(status, answer):
            if status == MISSING:
                finished(GONE)
                return
            found = _field(answer, "status") if status == OK else None
            finished(found if found in (LIVE, REVIEW) else None)

        request = self._owned(link)
        self._follow(self.network.get(request), answered)

    def remove(self, link, finished):
        """finished(deu_certo). Um link que já não existe conta como apagado."""
        request = self._owned(link)
        self._follow(self.network.deleteResource(request),
                     lambda status, _answer: finished(status in (REMOVED, MISSING)))

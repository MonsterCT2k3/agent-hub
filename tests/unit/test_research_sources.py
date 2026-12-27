import io
import socket
from collections.abc import Callable
from typing import cast

import pytest

from agenthub import research_sources as sources


def _resolve(
    addresses: list[str],
) -> Callable[..., list[sources.AddressInfo]]:
    def resolve(*args: object, **kwargs: object) -> list[sources.AddressInfo]:
        return [
            (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, 80))
            for ip in addresses
        ]

    return resolve


class _Socket(io.BytesIO):
    def __init__(self, reply: bytes) -> None:
        super().__init__(reply)
        self.sent = b""

    def settimeout(self, timeout: float | None) -> None:
        assert timeout is not None and timeout > 0

    def sendall(self, data: bytes) -> None:
        self.sent = data

    def recv_into(self, buffer: bytearray) -> int:
        return self.readinto(buffer)


class _Transport:
    def __init__(self, *replies: bytes) -> None:
        self.replies = iter(replies)
        self.connections: list[sources.AddressInfo] = []
        self.requests: list[_Socket] = []

    def __call__(
        self, target: sources.SourceURL, address: sources.AddressInfo, deadline: float
    ) -> socket.socket:
        self.connections.append(address)
        stream = _Socket(next(self.replies))
        self.requests.append(stream)
        return cast(socket.socket, stream)


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "https://user:password@example.org",
        "http://example.org:8080",
        "https://example.org:",
        "https://example.org\\unsafe/",
        "https://example.org/\tpath",
        "https://[fe80::1%25eth0]",
        "https://[::1]unexpected/",
    ],
)
def test_invalid_source_url(url: str) -> None:
    with pytest.raises(sources.SourceError):
        sources.parse_source_url(url)


@pytest.mark.parametrize("ip", ["127.0.0.1", "169.254.2.2", "224.0.0.1", "100.64.0.1"])
def test_mixed_dns_answers_prevent_any_connection(
    monkeypatch: pytest.MonkeyPatch, ip: str
) -> None:
    transport = _Transport()
    monkeypatch.setattr(sources.socket, "getaddrinfo", _resolve(["93.184.215.14", ip]))
    monkeypatch.setattr(sources, "_connect", transport)

    with pytest.raises(sources.SourceError, match="public destination"):
        sources.fetch_source(sources.parse_source_url("http://example.org"))

    assert transport.connections == []


def test_redirect_is_checked_before_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    def resolve(
        host: str, *args: object, **kwargs: object
    ) -> list[sources.AddressInfo]:
        ip = "93.184.215.14" if host == "example.org" else "10.0.0.1"
        return _resolve([ip])()

    transport = _Transport(
        b"HTTP/1.1 302 Found\r\nLocation: http://other.example/private\r\n\r\n"
    )
    monkeypatch.setattr(sources.socket, "getaddrinfo", resolve)
    monkeypatch.setattr(sources, "_connect", transport)

    with pytest.raises(sources.SourceError, match="public destination"):
        sources.fetch_source(sources.parse_source_url("http://example.org"))

    assert [address[4] for address in transport.connections] == [("93.184.215.14", 80)]


def test_reads_visible_text_after_public_redirect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    transport = _Transport(
        b"HTTP/1.1 301 Moved\r\nLocation: /guide\r\n\r\n",
        b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n"
        b"<script>ignore</script><p>Read &amp; write</p><style>ignore</style>",
    )
    monkeypatch.setattr(sources.socket, "getaddrinfo", _resolve(["93.184.215.14"]))
    monkeypatch.setattr(sources, "_connect", transport)

    page = sources.fetch_source(sources.parse_source_url("http://example.org#part"))

    assert page.url == "http://example.org/guide"
    assert page.text == "Read & write"
    assert transport.requests[1].sent.startswith(
        b"GET /guide HTTP/1.1\r\nHost: example.org\r\n"
    )


@pytest.mark.parametrize(
    ("headers", "body", "reason"),
    [
        (b"Content-Type: application/pdf", b"abc", "unsupported content type"),
        (
            b"Content-Type: text/plain\r\nContent-Encoding: gzip",
            b"abc",
            "unsupported content encoding",
        ),
        (
            b"Content-Type: text/plain\r\nContent-Length: 1048577",
            b"",
            "response is too large",
        ),
        (
            b"Content-Type: text/plain\r\nContent-Length: 5",
            b"abc",
            "incomplete response body",
        ),
        (
            b"Content-Type: text/html",
            b"<title>Sign in</title><form><input type=password></form>",
            "sign-in page",
        ),
    ],
)
def test_unusable_responses(
    monkeypatch: pytest.MonkeyPatch, headers: bytes, body: bytes, reason: str
) -> None:
    reply = b"HTTP/1.1 200 OK\r\n" + headers + b"\r\n\r\n" + body
    monkeypatch.setattr(sources.socket, "getaddrinfo", _resolve(["93.184.215.14"]))
    monkeypatch.setattr(sources, "_connect", _Transport(reply))

    with pytest.raises(sources.SourceError, match=reason):
        sources.fetch_source(sources.parse_source_url("http://example.org"))


def test_deadline_applies_when_http_parser_starts_reading(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    times = iter([0.0, 1.0, 2.0, sources.SOURCE_TIMEOUT_SECONDS + 1])
    transport = _Transport(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\ntext")
    monkeypatch.setattr(sources, "monotonic", lambda: next(times))
    monkeypatch.setattr(sources.socket, "getaddrinfo", _resolve(["93.184.215.14"]))
    monkeypatch.setattr(sources, "_connect", transport)

    with pytest.raises(sources.SourceError, match="timed out"):
        sources.fetch_source(sources.parse_source_url("http://example.org"))


def test_size_cap_applies_without_content_length(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reply = b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n" + b"a" * 17
    monkeypatch.setattr(sources, "MAX_BODY_BYTES", 16)
    monkeypatch.setattr(sources.socket, "getaddrinfo", _resolve(["93.184.215.14"]))
    monkeypatch.setattr(sources, "_connect", _Transport(reply))

    with pytest.raises(sources.SourceError, match="response is too large"):
        sources.fetch_source(sources.parse_source_url("http://example.org"))


def test_https_dials_vetted_numeric_address_and_checks_hostname(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    remote = ("93.184.215.14", 443)
    connected: list[tuple[str, int]] = []
    tls_names: list[str] = []

    class Connection(_Socket):
        def connect(self, address: tuple[str, int]) -> None:
            connected.append(address)

    connection = Connection(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\npage")
    original_tls_context = sources.ssl.create_default_context

    def wrap_socket(
        context: sources.ssl.SSLContext, sock: socket.socket, *, server_hostname: str
    ) -> socket.socket:
        assert context.check_hostname
        assert context.verify_mode == sources.ssl.CERT_REQUIRED
        assert sock is connection
        tls_names.append(server_hostname)
        return sock

    def tls_context() -> sources.ssl.SSLContext:
        context = original_tls_context()

        def wrap(sock: socket.socket, *, server_hostname: str) -> socket.socket:
            return wrap_socket(context, sock, server_hostname=server_hostname)

        monkeypatch.setattr(context, "wrap_socket", wrap)
        return context

    def socket_factory(family: int, kind: int, protocol: int) -> Connection:
        assert family == socket.AF_INET and kind == socket.SOCK_STREAM
        assert protocol == socket.IPPROTO_TCP
        return connection

    def resolve(*args: object, **kwargs: object) -> list[sources.AddressInfo]:
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", remote)]

    monkeypatch.setattr(sources.socket, "getaddrinfo", resolve)
    monkeypatch.setattr(sources.socket, "socket", socket_factory)
    monkeypatch.setattr(sources.ssl, "create_default_context", tls_context)

    page = sources.fetch_source(sources.parse_source_url("https://example.org"))

    assert page.text == "page"
    assert connected == [remote]
    assert tls_names == ["example.org"]
    assert b"Host: example.org\r\n" in connection.sent

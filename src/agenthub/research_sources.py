"""Bounded reading of public HTML and text for research."""

import http.client
import io
import ipaddress
import re
import socket
import ssl
from collections.abc import Buffer
from dataclasses import dataclass
from html.parser import HTMLParser
from time import monotonic
from typing import cast
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

MAX_BODY_BYTES = 1024 * 1024
MAX_TEXT_CHARS = 8000
MAX_REDIRECTS = 3
SOURCE_TIMEOUT_SECONDS = 20.0

type AddressInfo = tuple[
    int, int, int, str, tuple[str, int] | tuple[str, int, int, int]
]
type IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address

_REDIRECTS = {301, 302, 303, 307, 308}
_AUTHORITY = re.compile(r"(?:\[[0-9a-fA-F:.]+\]|[^:\[\]%]+)(?::[0-9]+)?\Z")
_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
_PUBLIC_IPV6 = ipaddress.IPv6Network("2000::/3")
_SPECIAL_IPV6 = tuple(
    ipaddress.IPv6Network(network)
    for network in ("2001::/23", "2002::/16", "3fff::/20")
)
_SPECIAL_IPV4 = tuple(
    ipaddress.IPv4Network(network) for network in ("192.0.0.0/24", "192.88.99.0/24")
)


class SourceError(Exception):
    """A source was invalid, unsafe, inaccessible or unusable."""


@dataclass(frozen=True)
class SourceURL:
    url: str
    scheme: str
    host: str
    authority: str
    port: int
    target: str


@dataclass(frozen=True)
class SourcePage:
    url: str
    text: str


def _check_url_characters(value: str) -> None:
    if any(not char.isprintable() or char.isspace() or char == "\\" for char in value):
        raise SourceError("URL contains unsupported characters.")


def parse_source_url(value: str) -> SourceURL:
    """Validate URL syntax and canonicalize its transport representation."""
    _check_url_characters(value)
    try:
        parts = urlsplit(value)
        port = {"http": 80, "https": 443}.get(parts.scheme)
        if port is None or not parts.hostname:
            raise SourceError("expected an absolute HTTP or HTTPS URL.")
        if "@" in parts.netloc or not _AUTHORITY.fullmatch(parts.netloc):
            raise SourceError("expected a hostname without credentials.")
        if parts.port is not None and parts.port != port:
            raise SourceError("only the default port is supported.")
        host = parts.hostname.encode("idna").decode("ascii").lower()
        if parts.netloc.startswith("["):
            host = str(ipaddress.IPv6Address(host))
            authority = f"[{host}]"
        else:
            host = host.removesuffix(".")
            if len(host) > 253 or any(
                not _DNS_LABEL.fullmatch(label) for label in host.split(".")
            ):
                raise SourceError("invalid hostname.")
            authority = host
    except (ValueError, UnicodeError):
        raise SourceError("invalid URL authority.") from None

    path = quote(parts.path or "/", safe="/!$&'()*+,;=:@%-._~")
    query = quote(parts.query, safe="/?!$&'()*+,;=:@%-._~")
    url = urlunsplit((parts.scheme, authority, path, query, ""))
    target = urlunsplit(("", "", path, query, ""))
    return SourceURL(url, parts.scheme, host, authority, port, target)


def _is_public(address: IPAddress) -> bool:
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    if not address.is_global or address.is_multicast or address.is_reserved:
        return False
    if isinstance(address, ipaddress.IPv4Address):
        return not any(address in network for network in _SPECIAL_IPV4)
    return address in _PUBLIC_IPV6 and not any(
        address in network for network in _SPECIAL_IPV6
    )


def _resolve_public(target: SourceURL) -> list[AddressInfo]:
    try:
        addresses = socket.getaddrinfo(
            target.host,
            target.port,
            socket.AF_UNSPEC,
            socket.SOCK_STREAM,
            socket.IPPROTO_TCP,
        )
    except OSError:
        raise SourceError("DNS resolution failed.") from None

    for family, _, _, _, sockaddr in addresses:
        if family not in (socket.AF_INET, socket.AF_INET6) or not isinstance(
            sockaddr[0], str
        ):
            raise SourceError("unsupported destination address.")
        candidate = ipaddress.ip_address(sockaddr[0])
        if (
            (family == socket.AF_INET) != isinstance(candidate, ipaddress.IPv4Address)
            or (len(sockaddr) == 4 and sockaddr[3] != 0)
            or not _is_public(candidate)
        ):
            raise SourceError("source must resolve exclusively to public destinations.")
    if not addresses:
        raise SourceError("DNS resolution returned no addresses.")
    return cast(list[AddressInfo], addresses)


def _remaining(deadline: float) -> float:
    seconds = deadline - monotonic()
    if seconds <= 0:
        raise TimeoutError
    return seconds


def _connect(target: SourceURL, address: AddressInfo, deadline: float) -> socket.socket:
    family, kind, protocol, _, sockaddr = address
    connection = socket.socket(family, kind, protocol)
    try:
        connection.settimeout(_remaining(deadline))
        connection.connect(sockaddr)
        if target.scheme == "https":
            context = ssl.create_default_context()
            connection.settimeout(_remaining(deadline))
            return context.wrap_socket(connection, server_hostname=target.host)
        return connection
    except BaseException:
        connection.close()
        raise


class _DeadlineReader(io.RawIOBase):
    """Set the remaining budget on each recv, including inside HTTP parsing."""

    def __init__(self, connection: socket.socket, deadline: float) -> None:
        self._connection = connection
        self._deadline = deadline

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Buffer, /) -> int:
        self._connection.settimeout(_remaining(self._deadline))
        return self._connection.recv_into(buffer)


class _ResponseSocket:
    """Provide the makefile interface consumed by HTTPResponse."""

    def __init__(self, connection: socket.socket, deadline: float) -> None:
        self._connection = connection
        self._deadline = deadline

    def makefile(self, mode: str) -> io.BufferedReader:
        return io.BufferedReader(_DeadlineReader(self._connection, self._deadline))


def _read_response(
    target: SourceURL, connection: socket.socket, deadline: float
) -> SourcePage | str:
    request = (
        f"GET {target.target} HTTP/1.1\r\nHost: {target.authority}\r\n"
        "User-Agent: AgentHub/0.1\r\nAccept: text/html, text/plain\r\n"
        "Accept-Encoding: identity\r\nConnection: close\r\n\r\n"
    ).encode("ascii")
    connection.settimeout(_remaining(deadline))
    connection.sendall(request)

    # HTTPResponse only calls makefile("rb"); the adapter applies the deadline
    # even to reads performed internally by its status, header and chunk parsers.
    response_socket = cast(socket.socket, _ResponseSocket(connection, deadline))
    with http.client.HTTPResponse(response_socket, method="GET") as response:
        response.begin()
        if response.status in _REDIRECTS:
            locations = response.headers.get_all("Location", [])
            if len(locations) != 1 or not locations[0]:
                raise SourceError("invalid redirect location.")
            return locations[0]
        if response.status in (401, 403):
            raise SourceError(f"HTTP {response.status} requires access.")
        if not 200 <= response.status < 300:
            raise SourceError(f"HTTP {response.status}.")

        media_types = response.headers.get_all("Content-Type", [])
        content_type = (
            media_types[0].partition(";")[0].strip().lower()
            if len(media_types) == 1
            else ""
        )
        if content_type not in ("text/html", "text/plain"):
            raise SourceError("unsupported content type.")
        if (
            response.headers.get("Content-Encoding", "identity").strip().lower()
            != "identity"
        ):
            raise SourceError("unsupported content encoding.")
        if response.length is not None and response.length > MAX_BODY_BYTES:
            raise SourceError("response is too large.")

        body = response.read(MAX_BODY_BYTES + 1)
        if len(body) > MAX_BODY_BYTES:
            raise SourceError("response is too large.")
        if response.length:
            raise SourceError("incomplete response body.")
        charset = response.headers.get_content_charset() or "utf-8"
        try:
            decoded = body.decode(charset, errors="replace")
        except (LookupError, ValueError):
            raise SourceError("unsupported text encoding.") from None
        return SourcePage(target.url, _extract_text(decoded, content_type))


def _read_hop(target: SourceURL, deadline: float) -> SourcePage | str:
    addresses = _resolve_public(target)
    _remaining(deadline)
    # Try another validated address only when the connection could not be made.
    for address in addresses:
        try:
            connection = _connect(target, address, deadline)
        except ssl.SSLError:
            # A TLS failure must not downgrade the request or bypass verification.
            raise
        except OSError:
            _remaining(deadline)
            continue
        with connection:
            return _read_response(target, connection, deadline)
    raise SourceError("could not connect to the source.")


def fetch_source(source: SourceURL) -> SourcePage:
    """Fetch one public page, checking the destination at every hop."""
    target = source
    deadline = monotonic() + SOURCE_TIMEOUT_SECONDS
    try:
        for _ in range(MAX_REDIRECTS + 1):
            result = _read_hop(target, deadline)
            if isinstance(result, SourcePage):
                return result
            _check_url_characters(result)
            target = parse_source_url(urljoin(target.url, result))
    except TimeoutError:
        raise SourceError("source request timed out.") from None
    except ssl.SSLError:
        raise SourceError(
            "HTTPS connection failed verification or negotiation."
        ) from None
    except (OSError, http.client.HTTPException, ValueError):
        raise SourceError("source request failed.") from None
    raise SourceError("too many redirects.")


class _PageText(HTMLParser):
    _hidden = {"script", "style", "template", "head", "noscript"}
    _blocks = {
        "article",
        "br",
        "dd",
        "div",
        "dt",
        "h1",
        "h2",
        "h3",
        "h4",
        "header",
        "li",
        "main",
        "p",
        "pre",
        "section",
        "td",
        "th",
        "tr",
    }

    def __init__(self) -> None:
        super().__init__()
        self.pieces: list[str] = []
        self.title: list[str] = []
        self.password_field = False
        self._inside_title = False
        self._skip: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "title":
            self._inside_title = True
        if tag in self._hidden:
            self._skip.append(tag)
        if self._skip:
            return
        if tag in self._blocks:
            self.pieces.append(" ")
        if tag == "input":
            self.password_field |= (dict(attrs).get("type") or "").lower() == "password"

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._inside_title = False
        if self._skip and tag == self._skip[-1]:
            self._skip.pop()
        if not self._skip and tag in self._blocks:
            self.pieces.append(" ")

    def handle_data(self, data: str) -> None:
        if self._inside_title:
            self.title.append(data)
        if not self._skip:
            self.pieces.append(data)


def _extract_text(decoded: str, content_type: str) -> str:
    if content_type == "text/html":
        parser = _PageText()
        try:
            parser.feed(decoded)
            parser.close()
        except (AssertionError, ValueError):
            raise SourceError("unusable HTML.") from None
        decoded = "".join(parser.pieces)
        title = "".join(parser.title).casefold().strip()
        if parser.password_field and re.match(
            r"^(?:sign[ -]?in|log[ -]?in|authenticate)\b", title
        ):
            raise SourceError("sign-in page.")
    visible = "".join(char if char.isprintable() else " " for char in decoded)
    text = " ".join(visible.split())[:MAX_TEXT_CHARS].rstrip()
    if not text:
        raise SourceError("no readable text.")
    return text

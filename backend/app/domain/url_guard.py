"""Address checks for every outbound fetch and every stored link (doc 05, Security).

Only `https` to exactly skinnora.com or www.skinnora.com, no credentials, no other port, and no
search or filter query strings (robots.txt).
"""

from urllib.parse import urlsplit

ALLOWED_HOSTS = frozenset({"skinnora.com", "www.skinnora.com"})


def is_allowed_url(url: str) -> bool:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme == "https"
        and parts.hostname is not None
        and parts.hostname.lower() in ALLOWED_HOSTS
        and parts.username is None
        and parts.password is None
        and port in (None, 443)
        and not parts.query
        and "@" not in parts.netloc
    )

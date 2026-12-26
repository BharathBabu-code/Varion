"""Security utilities: SSRF validation, XSS text sanitization, and safe DRF error handling."""

import ipaddress
import logging
import re
import socket
from typing import Tuple
from urllib.parse import urlparse

import requests
from django.conf import settings
from django.utils.html import strip_tags
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)

MAX_RESPONSE_BYTES = 512 * 1024  # 512 KB cap
REQUEST_TIMEOUT_SECONDS = 5


class SSRFValidationError(ValueError):
    """Raised when an external URL fails SSRF or allowlist validation."""


ALLOWED_FEED_CONTENT_TYPES = (
    "text/plain",
    "application/json",
    "application/rss+xml",
    "application/xml",
    "text/xml",
)


def sanitize_plain_text(value: str, max_length: int = 500) -> str:
    """Strip HTML tags and control characters for safe plain-text storage and rendering."""
    if not isinstance(value, str):
        return ""
    cleaned = strip_tags(value)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    return cleaned.strip()[:max_length]


def sanitize_prompt_input(value: str, max_length: int = 600) -> str:
    """
    Harden untrusted text before wrapping in XML delimiters:
    - Strip HTML, XML angle brackets, and delimiter tag substrings.
    - Collapse excessive repeated characters (spam/obfuscation guard).
    """
    cleaned = sanitize_plain_text(value, max_length=max_length)
    cleaned = re.sub(r"</?\s*untrusted_[a-z_]*\s*/?>?", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace("<", " ").replace(">", " ")
    cleaned = re.sub(r"(.)\1{5,}", r"\1\1\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_length]


def _is_disallowed_ip(ip_str: str) -> bool:
    """Return True if IP is private, loopback, link-local, multicast, or reserved."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_external_url(url: str) -> Tuple[str, str]:
    """
    Validate an external URL against HTTPS scheme, host allowlist, and non-private DNS IPs.
    Returns (normalized_url, hostname) or raises SSRFValidationError.
    """
    if not url or not isinstance(url, str):
        raise SSRFValidationError("URL must be a non-empty string.")

    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "https":
        raise SSRFValidationError("Only HTTPS URLs are permitted.")
    if not parsed.hostname:
        raise SSRFValidationError("URL is missing a valid hostname.")
    if parsed.username or parsed.password:
        raise SSRFValidationError("Embedded credentials in URLs are forbidden.")

    hostname = parsed.hostname.lower().rstrip(".")
    allowed_hosts = getattr(settings, "ALLOWED_FEED_HOSTS", [])
    if hostname not in allowed_hosts:
        raise SSRFValidationError(
            f"Host '{hostname}' is not in the permitted feed allowlist."
        )

    # Resolve DNS and block private/internal IP ranges (including cloud metadata 169.254.169.254)
    try:
        addr_info = socket.getaddrinfo(hostname, parsed.port or 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFValidationError("Could not resolve feed hostname.") from exc

    if not addr_info:
        raise SSRFValidationError("Hostname resolved to no addresses.")

    for family, _, _, _, sockaddr in addr_info:
        ip_addr = sockaddr[0]
        if _is_disallowed_ip(ip_addr):
            raise SSRFValidationError("Resolved IP address is in a restricted network range.")

    return parsed.geturl(), hostname


def safe_fetch_url(url: str) -> str:
    """
    Fetch text from an SSRF-validated external URL with strict timeout and size cap.
    Redirects are disabled to prevent redirect-based SSRF bypasses.
    """
    validated_url, _ = validate_external_url(url)
    response = requests.get(
        validated_url,
        timeout=REQUEST_TIMEOUT_SECONDS,
        allow_redirects=False,
        stream=True,
        headers={"User-Agent": "Varion/1.0 (+https://localhost)"},
    )
    if 300 <= response.status_code < 400:
        raise SSRFValidationError("Redirects are not permitted for external feed fetches.")
    response.raise_for_status()

    content_type = (response.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    if content_type and content_type not in ALLOWED_FEED_CONTENT_TYPES:
        raise SSRFValidationError(f"Unsupported feed Content-Type: '{content_type}'.")

    chunks = []
    total_bytes = 0
    for chunk in response.iter_content(chunk_size=8192):
        if chunk:
            total_bytes += len(chunk)
            if total_bytes > MAX_RESPONSE_BYTES:
                raise SSRFValidationError("External feed response exceeded 512 KB size limit.")
            chunks.append(chunk)

    raw_bytes = b"".join(chunks)
    return raw_bytes.decode(response.encoding or "utf-8", errors="replace")


def custom_exception_handler(exc, context):
    """
    DRF exception handler that delegates known API errors and masks unhandled
    internal exceptions when DEBUG=False so stack traces/paths are never leaked.
    """
    response = drf_exception_handler(exc, context)
    if response is not None:
        return response

    logger.exception("Unhandled API exception", exc_info=exc)
    if getattr(settings, "DEBUG", False):
        return Response(
            {"detail": str(exc)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    return Response(
        {"detail": "An internal server error occurred. Please try again later."},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )

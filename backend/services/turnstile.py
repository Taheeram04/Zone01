"""Cloudflare Turnstile verification for the public Hire Talent form.

Turnstile is Cloudflare's privacy-friendly CAPTCHA replacement. The browser
solves a challenge and posts a short-lived token; the server checks that token
with Cloudflare before accepting the form. The secret is never sent to the
browser, and a token is single-use.

Configuration:

* ``TURNSTILE_SITE_KEY``    - public key rendered by the React widget.
* ``TURNSTILE_SECRET_KEY``  - private key used by this module.
* ``TURNSTILE_ENABLED``     - defaults on when either key is present, so a
                              partially configured deployment fails closed.
* ``TURNSTILE_ACTION``      - expected ``action`` value from the widget.
* ``TURNSTILE_EXPECTED_HOSTNAME`` - optional hostname allow-list check.

Verification fails closed: if Turnstile is enabled but the secret is missing,
or Cloudflare cannot be reached, the request is rejected. To keep local
development and the test suite dependency-free, set ``TURNSTILE_ENABLED=false``
(or leave both keys empty, which is the default).
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)

MAX_TOKEN_LENGTH = 2048
MAX_RESPONSE_BYTES = 64 * 1024


def is_configured() -> bool:
    """Whether Turnstile is enabled and has a secret to verify with."""
    return bool(
        getattr(settings, "TURNSTILE_ENABLED", False)
        and getattr(settings, "TURNSTILE_SECRET_KEY", "")
    )


def verify(token: str, remote_ip: str | None = None) -> bool:
    """Return ``True`` only when Cloudflare accepts ``token``.

    ``remote_ip`` is the visitor's address (from the trusted proxy-aware
    helper); Cloudflare uses it to detect token replay from another address.
    """
    if not getattr(settings, "TURNSTILE_ENABLED", False):
        return True

    secret = getattr(settings, "TURNSTILE_SECRET_KEY", "")
    if not secret:
        # Enabled without a secret means a misconfiguration. Never silently
        # accept requests, or the protection can be disabled by forgetting one
        # environment variable.
        logger.error("Turnstile is enabled but TURNSTILE_SECRET_KEY is missing")
        return False

    if not isinstance(token, str):
        return False
    token = token.strip()
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return False

    payload = {"secret": secret, "response": token}
    if remote_ip and remote_ip != "unknown":
        payload["remoteip"] = remote_ip

    request = urllib.request.Request(
        getattr(
            settings,
            "TURNSTILE_VERIFY_URL",
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
        ),
        data=urllib.parse.urlencode(payload).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=float(getattr(settings, "TURNSTILE_TIMEOUT", 5.0)),
        ) as response:
            raw = response.read(MAX_RESPONSE_BYTES)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as exc:
        logger.warning("Turnstile verification request failed: %s", exc)
        return False

    try:
        result = json.loads(raw.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        logger.warning("Turnstile returned a non-JSON response")
        return False

    if not isinstance(result, dict) or result.get("success") is not True:
        logger.warning(
            "Turnstile rejected a token (error-codes=%s)",
            result.get("error-codes") if isinstance(result, dict) else "invalid response",
        )
        return False

    expected_action = getattr(settings, "TURNSTILE_ACTION", "")
    if expected_action and result.get("action") != expected_action:
        logger.warning(
            "Turnstile token action mismatch (expected %r, got %r)",
            expected_action,
            result.get("action"),
        )
        return False

    expected_hostname = getattr(settings, "TURNSTILE_EXPECTED_HOSTNAME", "")
    if expected_hostname and result.get("hostname") != expected_hostname:
        logger.warning(
            "Turnstile token hostname mismatch (expected %r, got %r)",
            expected_hostname,
            result.get("hostname"),
        )
        return False

    return True

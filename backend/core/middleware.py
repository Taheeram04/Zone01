"""Middleware for the public content API and admin login protection."""

import logging

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse

logger = logging.getLogger(__name__)


def _client_ip(request):
    """Return the visitor IP, honouring the hosting proxy's forwarded header.

    Render and Fly set ``X-Forwarded-For`` at the edge and overwrite any value
    supplied by the client, so the first entry is the real client address.
    """
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR") or "unknown"


class AdminLoginRateLimitMiddleware:
    """Lock an IP out for a while after repeated failed admin logins.

    Django's admin has no built-in brute-force protection. Counting failed POSTs
    per address (and clearing the counter on a successful redirect) closes the
    most obvious credential-stuffing path without affecting normal logins.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        is_login_post = request.method == "POST" and request.path.rstrip("/").endswith(
            "/admin/login"
        )
        if not is_login_post:
            return self.get_response(request)

        ip = _client_ip(request)
        key = f"admin-login-attempts:{ip}"
        attempts = cache.get(key, 0) or 0
        if attempts >= settings.ADMIN_LOGIN_MAX_ATTEMPTS:
            logger.warning("Admin login lockout reached for %s", ip)
            return HttpResponse(
                "Too many failed login attempts. Please try again later.",
                status=429,
                content_type="text/plain",
            )

        response = self.get_response(request)
        if response.status_code in (301, 302):
            # A successful login redirects; start the counter over.
            cache.delete(key)
        else:
            try:
                if not cache.add(key, 1, settings.ADMIN_LOGIN_LOCKOUT_SECONDS):
                    cache.incr(key)
            except ValueError:
                # The key expired between add() and incr(); start over.
                cache.set(key, 1, settings.ADMIN_LOGIN_LOCKOUT_SECONDS)
        return response


class ApiNoCacheMiddleware:
    """Tell browsers and proxies never to serve stale CMS JSON.

    Every block of the site (news, community feed, piscine countdown, services)
    is edited in the Django admin. Without explicit cache headers a browser can
    reuse an older API response after a reload, which makes an unrelated edit
    look like it erased or replaced another block. API responses are small, so
    disabling client-side caching is the simplest way to keep every page in
    sync with the CMS.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith("/api/"):
            response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response["Pragma"] = "no-cache"
            response["Expires"] = "0"
        return response

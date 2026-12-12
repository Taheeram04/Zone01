"""Middleware for browser hardening, admin login protection and 2FA."""

import logging

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Return the visitor IP without trusting spoofed forwarding headers.

    A client can send any ``X-Forwarded-For`` value it likes. The edge proxy
    appends the address it actually saw, so the real client is the right-most
    entry for the number of trusted proxies. ``NUM_PROXIES`` defaults to 1 for
    the Render/Fly setup; set it to 0 when Django is exposed directly, or to the
    exact number of proxies in front of the app.
    """
    remote_addr = request.META.get("REMOTE_ADDR") or "unknown"
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    num_proxies = getattr(settings, "NUM_PROXIES", 0)

    if not forwarded or not num_proxies:
        return remote_addr

    addresses = [part.strip() for part in forwarded.split(",") if part.strip()]
    if not addresses:
        return remote_addr
    return addresses[-min(num_proxies, len(addresses))]


# Backwards-compatible private name used by earlier code.
_client_ip = get_client_ip


class SecurityHeadersMiddleware:
    """Add browser-hardening headers that Django does not set by default."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        policy = getattr(settings, "PERMISSIONS_POLICY", "")
        if policy and "Permissions-Policy" not in response:
            response["Permissions-Policy"] = policy
        if "X-Permitted-Cross-Domain-Policies" not in response:
            response["X-Permitted-Cross-Domain-Policies"] = "none"
        return response


def _is_login_post(request):
    """Whether this request is a POST to a configured staff login form."""
    if request.method != "POST":
        return False
    path = request.path.rstrip("/") or "/"
    configured = getattr(settings, "ADMIN_LOGIN_RATE_LIMIT_PATHS", ())
    return path in {candidate.rstrip("/") or "/" for candidate in configured}


class AdminLoginRateLimitMiddleware:
    """Lock an IP out for a while after repeated failed admin/2FA logins.

    Django's admin has no built-in brute-force protection, and the two-factor
    login form is just as sensitive. Counting failed POSTs per address (and
    clearing the counter on a successful redirect) closes the most obvious
    credential-stuffing path without affecting normal logins.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not _is_login_post(request):
            return self.get_response(request)

        ip = get_client_ip(request)
        key = f"admin-login-attempts:{ip}"
        attempts = cache.get(key, 0) or 0
        if attempts >= settings.ADMIN_LOGIN_MAX_ATTEMPTS:
            logger.warning("Admin login lockout reached for %s", ip)
            response = HttpResponse(
                "Too many failed login attempts. Please try again later.",
                status=429,
                content_type="text/plain",
            )
            response["Retry-After"] = str(settings.ADMIN_LOGIN_LOCKOUT_SECONDS)
            return response

        response = self.get_response(request)
        if response.status_code in (301, 302, 303):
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


class AdminOTPEnforcementMiddleware:
    """Block staff who have not completed 2FA from the admin/CMS toolbar.

    The custom admin site already rejects unverified users. This middleware
    also covers the django CMS toolbar on public pages, which otherwise renders
    edit controls for any authenticated staff session (including one created by
    the toolbar's own login form, before an OTP challenge).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not getattr(settings, "ADMIN_2FA_ENABLED", False):
            return self.get_response(request)

        user = getattr(request, "user", None)
        if (
            user is None
            or not getattr(user, "is_authenticated", False)
            or not getattr(user, "is_staff", False)
        ):
            return self.get_response(request)

        is_verified = getattr(user, "is_verified", None)
        if callable(is_verified) and is_verified():
            return self.get_response(request)

        path = request.path_info or "/"
        exempt = getattr(settings, "ADMIN_OTP_EXEMPT_PREFIXES", ())
        if any(path.startswith(prefix) for prefix in exempt):
            return self.get_response(request)

        if path.startswith("/api/"):
            return JsonResponse(
                {"detail": "Two-factor authentication is required."},
                status=403,
            )

        # Imported lazily so URL loading during startup cannot cycle back into
        # the auth views.
        from django.contrib.auth.views import redirect_to_login

        return redirect_to_login(request.get_full_path(), settings.LOGIN_URL)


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

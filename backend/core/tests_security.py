"""Tests for project-wide security middleware and settings."""

from cms.utils.conf import get_cms_setting
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from core.middleware import (
    AdminLoginRateLimitMiddleware,
    AdminOTPEnforcementMiddleware,
    SecurityHeadersMiddleware,
    get_client_ip,
)
from core.views import admin_honeypot


class AdminLoginRateLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.factory = RequestFactory()

    def _request(self, ip="203.0.113.10", forwarded=None, path="/admin/login/"):
        extra = {"REMOTE_ADDR": ip}
        if forwarded:
            extra["HTTP_X_FORWARDED_FOR"] = forwarded
        return self.factory.post(path, **extra)

    @override_settings(ADMIN_LOGIN_MAX_ATTEMPTS=2, ADMIN_LOGIN_LOCKOUT_SECONDS=60)
    def test_repeated_failures_are_locked_out(self):
        middleware = AdminLoginRateLimitMiddleware(lambda request: HttpResponse(status=200))

        self.assertEqual(middleware(self._request()).status_code, 200)
        self.assertEqual(middleware(self._request()).status_code, 200)
        self.assertEqual(middleware(self._request()).status_code, 429)

    @override_settings(ADMIN_LOGIN_MAX_ATTEMPTS=3, ADMIN_LOGIN_LOCKOUT_SECONDS=60)
    def test_successful_login_resets_the_counter(self):
        failures = AdminLoginRateLimitMiddleware(lambda request: HttpResponse(status=200))
        failures(self._request())
        failures(self._request())

        success = AdminLoginRateLimitMiddleware(lambda request: HttpResponse(status=302))
        self.assertEqual(success(self._request()).status_code, 302)

        # The success redirect cleared the counter, so two more failures fit
        # under the limit of three.
        self.assertEqual(failures(self._request()).status_code, 200)
        self.assertEqual(failures(self._request()).status_code, 200)

    def test_non_login_posts_are_not_limited(self):
        middleware = AdminLoginRateLimitMiddleware(lambda request: HttpResponse(status=200))

        for _ in range(20):
            response = middleware(self._request(path="/admin/some-model/add/"))
            self.assertEqual(response.status_code, 200)

    @override_settings(ADMIN_LOGIN_MAX_ATTEMPTS=1, ADMIN_LOGIN_LOCKOUT_SECONDS=60)
    def test_forwarded_client_ip_gets_its_own_bucket(self):
        middleware = AdminLoginRateLimitMiddleware(lambda request: HttpResponse(status=200))

        self.assertEqual(
            middleware(self._request(forwarded="198.51.100.1")).status_code,
            200,
        )
        self.assertEqual(
            middleware(self._request(forwarded="198.51.100.1")).status_code,
            429,
        )
        self.assertEqual(
            middleware(self._request(forwarded="198.51.100.2")).status_code,
            200,
        )

    @override_settings(ADMIN_LOGIN_MAX_ATTEMPTS=1, ADMIN_LOGIN_LOCKOUT_SECONDS=90)
    def test_lockout_response_tells_the_client_when_to_retry(self):
        middleware = AdminLoginRateLimitMiddleware(lambda request: HttpResponse(status=200))

        middleware(self._request())

        response = middleware(self._request())

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response["Retry-After"], "90")

    @override_settings(
        ADMIN_LOGIN_MAX_ATTEMPTS=1,
        ADMIN_LOGIN_LOCKOUT_SECONDS=60,
        ADMIN_LOGIN_RATE_LIMIT_PATHS=["/secret/login/", "/secret/account/login/"],
    )
    def test_login_paths_are_configurable_for_a_hidden_admin_and_two_factor(self):
        middleware = AdminLoginRateLimitMiddleware(lambda request: HttpResponse(status=200))

        self.assertEqual(middleware(self._request(path="/secret/login/")).status_code, 200)
        self.assertEqual(middleware(self._request(path="/secret/login/")).status_code, 429)
        # The old/unrelated path is not limited for this IP.
        self.assertEqual(middleware(self._request(path="/admin/login/")).status_code, 200)
        # The 2FA login path shares the same per-IP lockout, so the same IP is
        # still blocked; a different IP can use it.
        self.assertEqual(
            middleware(self._request(ip="203.0.113.11", path="/secret/account/login/")).status_code,
            200,
        )


class ClientIPResolutionTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    @override_settings(NUM_PROXIES=1)
    def test_rightmost_forwarded_address_is_used(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="10.0.0.5",
            HTTP_X_FORWARDED_FOR="198.51.100.99, 203.0.113.10",
        )

        self.assertEqual(get_client_ip(request), "203.0.113.10")

    @override_settings(NUM_PROXIES=0)
    def test_forwarded_header_is_ignored_when_no_proxy_is_trusted(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="10.0.0.5",
            HTTP_X_FORWARDED_FOR="198.51.100.99",
        )

        self.assertEqual(get_client_ip(request), "10.0.0.5")

    @override_settings(NUM_PROXIES=2)
    def test_configured_proxy_count_selects_the_right_hop(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="10.0.0.5",
            HTTP_X_FORWARDED_FOR="198.51.100.99, 203.0.113.10, 10.0.0.4",
        )

        self.assertEqual(get_client_ip(request), "203.0.113.10")


class SecurityHeadersTests(TestCase):
    def test_permissions_policy_is_added(self):
        middleware = SecurityHeadersMiddleware(lambda request: HttpResponse())
        response = middleware(RequestFactory().get("/"))

        self.assertIn("Permissions-Policy", response)
        self.assertIn("camera=()", response["Permissions-Policy"])
        self.assertEqual(response["X-Permitted-Cross-Domain-Policies"], "none")

    def test_view_can_override_the_policy(self):
        def view(request):
            response = HttpResponse()
            response["Permissions-Policy"] = "camera=(self)"
            return response

        response = SecurityHeadersMiddleware(view)(RequestFactory().get("/"))

        self.assertEqual(response["Permissions-Policy"], "camera=(self)")


class AdminOTPEnforcementTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user = get_user_model().objects.create_user(
            username="editor",
            password="not-used-here",
            is_staff=True,
        )

    def _middleware(self):
        return AdminOTPEnforcementMiddleware(lambda request: HttpResponse(status=200))

    @override_settings(
        ADMIN_2FA_ENABLED=True,
        ADMIN_OTP_EXEMPT_PREFIXES=["/admin/account/"],
        LOGIN_URL="admin:login",
    )
    def test_unverified_staff_are_redirected_to_login(self):
        self.user.is_verified = lambda: False
        request = self.factory.get("/some-page/")
        request.user = self.user

        response = self._middleware()(request)

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response["Location"])

    @override_settings(ADMIN_2FA_ENABLED=True, LOGIN_URL="admin:login")
    def test_verified_staff_can_continue(self):
        self.user.is_verified = lambda: True
        request = self.factory.get("/some-page/")
        request.user = self.user

        self.assertEqual(self._middleware()(request).status_code, 200)

    @override_settings(
        ADMIN_2FA_ENABLED=True,
        ADMIN_OTP_EXEMPT_PREFIXES=["/admin/account/"],
        LOGIN_URL="admin:login",
    )
    def test_two_factor_setup_paths_stay_reachable(self):
        self.user.is_verified = lambda: False
        request = self.factory.get("/admin/account/two_factor/setup/")
        request.user = self.user

        self.assertEqual(self._middleware()(request).status_code, 200)

    @override_settings(ADMIN_2FA_ENABLED=False)
    def test_enforcement_is_off_in_local_development(self):
        # No is_verified attribute is installed when the OTP middleware does not
        # run in a unit test; the disabled flag must short-circuit before use.
        request = self.factory.get("/some-page/")
        request.user = self.user

        self.assertEqual(self._middleware()(request).status_code, 200)


class AdminHoneypotTests(TestCase):
    def test_decoy_login_is_served_and_never_authenticates(self):
        request = RequestFactory().get("/admin/login/")

        response = admin_honeypot(request)
        body = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Zone01 CMS")
        self.assertIn('name="password"', body)
        self.assertNotIn("admin:index", body)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")

    def test_probe_is_logged_without_the_password(self):
        request = RequestFactory().post(
            "/admin/login/",
            {"username": "root", "password": "hunter2"},
            REMOTE_ADDR="203.0.113.9",
        )

        with self.assertLogs("core.views", level="WARNING") as logs:
            response = admin_honeypot(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn("203.0.113.9", "\n".join(logs.output))
        self.assertIn("root", "\n".join(logs.output))
        self.assertNotIn("hunter2", "\n".join(logs.output))


class HardenedSettingsTests(TestCase):
    def test_passwords_must_be_at_least_twelve_characters(self):
        with self.assertRaises(ValidationError):
            validate_password("Short1!")

    def test_cms_toolbar_is_never_shown_to_anonymous_visitors(self):
        self.assertFalse(get_cms_setting("TOOLBAR_ANONYMOUS_ON"))

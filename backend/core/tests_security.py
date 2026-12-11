"""Tests for project-wide security middleware."""

from django.core.cache import cache
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings

from core.middleware import AdminLoginRateLimitMiddleware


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

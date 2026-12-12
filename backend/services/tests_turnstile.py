"""Tests for the Cloudflare Turnstile verification client."""

import json
import urllib.error
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from services import turnstile


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def read(self, _limit):
        return json.dumps(self._payload).encode("utf-8")


class TurnstileVerificationTests(SimpleTestCase):
    @override_settings(TURNSTILE_ENABLED=False)
    def test_disabled_turnstile_accepts_every_request(self):
        self.assertTrue(turnstile.verify("", "203.0.113.1"))

    @override_settings(TURNSTILE_ENABLED=True, TURNSTILE_SECRET_KEY="")
    def test_enabled_without_a_secret_fails_closed(self):
        self.assertFalse(turnstile.verify("token", "203.0.113.1"))

    @override_settings(TURNSTILE_ENABLED=True, TURNSTILE_SECRET_KEY="secret")
    def test_missing_or_oversized_tokens_are_rejected_without_a_network_call(self):
        with patch("services.turnstile.urllib.request.urlopen") as urlopen:
            self.assertFalse(turnstile.verify("", "203.0.113.1"))
            self.assertFalse(turnstile.verify("x" * 2049, "203.0.113.1"))
        urlopen.assert_not_called()

    @override_settings(
        TURNSTILE_ENABLED=True,
        TURNSTILE_SECRET_KEY="secret",
        TURNSTILE_ACTION="talent_request",
        TURNSTILE_EXPECTED_HOSTNAME="www.example.com",
    )
    def test_cloudflare_success_response_with_matching_action_and_hostname(self):
        response = _FakeResponse(
            {
                "success": True,
                "action": "talent_request",
                "hostname": "www.example.com",
            }
        )
        with patch(
            "services.turnstile.urllib.request.urlopen",
            return_value=response,
        ) as urlopen:
            self.assertTrue(turnstile.verify("good-token", "203.0.113.1"))

        request = urlopen.call_args.args[0]
        self.assertIn(b"secret=secret", request.data)
        self.assertIn(b"response=good-token", request.data)
        self.assertIn(b"remoteip=203.0.113.1", request.data)

    @override_settings(
        TURNSTILE_ENABLED=True,
        TURNSTILE_SECRET_KEY="secret",
        TURNSTILE_ACTION="talent_request",
        TURNSTILE_EXPECTED_HOSTNAME="www.example.com",
    )
    def test_wrong_action_is_rejected(self):
        response = _FakeResponse(
            {"success": True, "action": "other_form", "hostname": "www.example.com"}
        )
        with patch("services.turnstile.urllib.request.urlopen", return_value=response):
            self.assertFalse(turnstile.verify("good-token"))

    @override_settings(
        TURNSTILE_ENABLED=True,
        TURNSTILE_SECRET_KEY="secret",
        TURNSTILE_ACTION="talent_request",
        TURNSTILE_EXPECTED_HOSTNAME="www.example.com",
    )
    def test_wrong_hostname_is_rejected(self):
        response = _FakeResponse(
            {"success": True, "action": "talent_request", "hostname": "evil.example"}
        )
        with patch("services.turnstile.urllib.request.urlopen", return_value=response):
            self.assertFalse(turnstile.verify("good-token"))

    @override_settings(TURNSTILE_ENABLED=True, TURNSTILE_SECRET_KEY="secret")
    def test_cloudflare_rejection_is_respected(self):
        response = _FakeResponse({"success": False, "error-codes": ["invalid-input-response"]})
        with patch("services.turnstile.urllib.request.urlopen", return_value=response):
            self.assertFalse(turnstile.verify("bad-token"))

    @override_settings(TURNSTILE_ENABLED=True, TURNSTILE_SECRET_KEY="secret")
    def test_network_failure_fails_closed(self):
        with patch(
            "services.turnstile.urllib.request.urlopen",
            side_effect=urllib.error.URLError("offline"),
        ):
            self.assertFalse(turnstile.verify("good-token"))

"""Security tests for CMS-managed link targets."""

from django.core.exceptions import ValidationError
from django.test import TestCase

from content.models import validate_safe_url


class SafeUrlValidationTests(TestCase):
    def test_internal_paths_and_safe_schemes_are_allowed(self):
        for value in (
            "/",
            "/hire",
            "/about?ref=home",
            "#request",
            "https://example.com/page",
            "http://example.com",
            "mailto:talent@example.com",
            "tel:+254700000000",
            "",
        ):
            with self.subTest(value=value):
                validate_safe_url(value)

    def test_script_and_data_schemes_are_rejected(self):
        for value in (
            "javascript:alert(1)",
            "JavaScript:alert(1)",
            "data:text/html,<script>alert(1)</script>",
            "vbscript:msgbox(1)",
            "file:///etc/passwd",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validate_safe_url(value)

    def test_protocol_relative_and_whitespace_values_are_rejected(self):
        for value in (
            "//evil.example/path",
            "https://example.com/\r\nInjected: yes",
            "https://example.com/ with space",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validate_safe_url(value)

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from applicants.models import Applicant


class ApplicantAPITests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.url = reverse("applicants:apply")

    def test_create_applicant_success(self):
        payload = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "+254700000000",
            "choice": "fullstack",
            "motivation": "I want to learn.",
        }
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data["success"])
        self.assertEqual(Applicant.objects.count(), 1)

    def test_duplicate_email_rejected(self):
        Applicant.objects.create(
            name="Jane Doe",
            email="jane@example.com",
            choice="fullstack",
            motivation="x",
        )
        payload = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "choice": "fullstack",
            "motivation": "x",
        }
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 400)

    def test_duplicate_email_is_case_insensitive(self):
        Applicant.objects.create(
            name="Jane Doe",
            email="Jane@Example.com",
            choice="fullstack",
            motivation="x",
        )
        payload = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "choice": "fullstack",
            "motivation": "x",
        }
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.data["errors"])

    def test_invalid_track_rejected(self):
        payload = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "choice": "not-a-track",
            "motivation": "x",
        }
        res = self.client.post(self.url, payload, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("choice", res.data["errors"])

    def test_missing_fields_rejected(self):
        res = self.client.post(self.url, {}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_non_json_body_is_rejected(self):
        res = self.client.post(self.url, {"name": "Jane"}, format="multipart")
        self.assertEqual(res.status_code, 415)


class ApplicantInputLimitTests(TestCase):
    """Oversized or header-injecting input must be rejected, not stored."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.url = reverse("applicants:apply")

    def _payload(self, **overrides):
        payload = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "+254700000000",
            "choice": "fullstack",
            "motivation": "I want to learn.",
        }
        payload.update(overrides)
        return payload

    def test_oversized_motivation_is_rejected(self):
        response = self.client.post(
            self.url,
            self._payload(motivation="x" * 5001),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("motivation", response.data["errors"])
        self.assertEqual(Applicant.objects.count(), 0)

    def test_line_break_in_name_is_rejected(self):
        response = self.client.post(
            self.url,
            self._payload(name="Jane Doe\r\nBcc: victim@example.com"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data["errors"])
        self.assertEqual(Applicant.objects.count(), 0)

    def test_line_break_in_phone_is_rejected(self):
        response = self.client.post(
            self.url,
            self._payload(phone="+254700000000\nX-Injected: yes"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.data["errors"])

    def test_null_byte_in_motivation_is_rejected(self):
        response = self.client.post(
            self.url,
            self._payload(motivation="I want to learn.\x00DROP TABLE applicants;"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("motivation", response.data["errors"])
        self.assertEqual(Applicant.objects.count(), 0)


class ApplicantInjectionTests(TestCase):
    """SQL metacharacters are data, not executable SQL."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.url = reverse("applicants:apply")

    def test_sql_metacharacters_are_stored_as_text(self):
        payload = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "+254700000000",
            "choice": "fullstack",
            "motivation": "'; DROP TABLE applicants; --",
        }

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 201)
        # The table is intact and the value was saved literally through the ORM.
        self.assertEqual(Applicant.objects.count(), 1)
        self.assertEqual(Applicant.objects.get().motivation, "'; DROP TABLE applicants; --")

"""Security and behaviour tests for the Hire Talent request endpoint."""

from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from services.models import TalentRequest


class TalentRequestApiTests(TestCase):
    def setUp(self):
        # DRF throttles share the process cache; isolate each test's attempts.
        cache.clear()
        self.client = APIClient()
        self.url = reverse("services_api:talent-request-create")
        self.payload = {
            "name": "Amina Otieno",
            "organisation": "Acme Kenya",
            "email": "amina@acme.example",
            "roles": "Backend engineer",
            "skills": "Go, PostgreSQL",
            "people": 2,
            "employment": "Full-time employment",
            "arrangement": "Hybrid",
            "start_date": "2027-02-01",
            "notes": "Two senior engineers for a new team.",
        }

    def _post(self, **overrides):
        payload = {**self.payload, **overrides}
        return self.client.post(self.url, payload, format="json")

    @patch("services.views.send_mail", return_value=1)
    def test_valid_request_is_stored_and_emailed(self, send_mail):
        response = self._post()

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["success"])
        request_row = TalentRequest.objects.get()
        self.assertEqual(request_row.organisation, "Acme Kenya")
        self.assertEqual(request_row.people, 2)
        send_mail.assert_called_once()
        self.assertNotIn("\n", send_mail.call_args.kwargs["subject"])
        self.assertNotIn("\r", send_mail.call_args.kwargs["subject"])

    def test_missing_fields_are_rejected(self):
        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data["success"])
        self.assertEqual(TalentRequest.objects.count(), 0)

    def test_newline_in_organisation_is_rejected(self):
        response = self._post(organisation="Acme\r\nBcc: victim@example.com")

        self.assertEqual(response.status_code, 400)
        self.assertIn("organisation", response.data["errors"])
        self.assertEqual(TalentRequest.objects.count(), 0)

    def test_newline_in_email_is_rejected(self):
        response = self._post(email="amina@acme.example\r\nBcc: victim@example.com")

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data["errors"])

    def test_oversized_roles_are_rejected(self):
        response = self._post(roles="x" * 301)

        self.assertEqual(response.status_code, 400)
        self.assertIn("roles", response.data["errors"])

    def test_oversized_notes_are_rejected(self):
        response = self._post(notes="x" * 601)

        self.assertEqual(response.status_code, 400)
        self.assertIn("notes", response.data["errors"])

    def test_people_count_is_bounded(self):
        self.assertEqual(self._post(people=0).status_code, 400)
        self.assertEqual(self._post(people=1001).status_code, 400)

    def test_invalid_employment_is_rejected(self):
        response = self._post(employment="Not a real option")

        self.assertEqual(response.status_code, 400)
        self.assertIn("employment", response.data["errors"])

    def test_invalid_start_date_is_rejected(self):
        response = self._post(start_date="not-a-date")

        self.assertEqual(response.status_code, 400)
        self.assertIn("start_date", response.data["errors"])

    @patch("services.views.send_mail", return_value=1)
    def test_sql_metacharacters_are_stored_as_text(self, _send_mail):
        response = self._post(notes="'; DROP TABLE services_talentrequest; --")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(TalentRequest.objects.count(), 1)
        self.assertEqual(
            TalentRequest.objects.get().notes,
            "'; DROP TABLE services_talentrequest; --",
        )


@override_settings(
    TURNSTILE_ENABLED=True,
    TURNSTILE_SECRET_KEY="test-secret",
    TURNSTILE_ACTION="talent_request",
)
class TalentRequestTurnstileTests(TestCase):
    """When Turnstile is on, every shortlist request must carry a valid token."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.url = reverse("services_api:talent-request-create")
        self.payload = {
            "name": "Amina Otieno",
            "organisation": "Acme Kenya",
            "email": "amina@acme.example",
            "roles": "Backend engineer",
            "skills": "Go, PostgreSQL",
            "people": 2,
            "employment": "Full-time employment",
            "arrangement": "Hybrid",
            "notes": "Two senior engineers for a new team.",
        }

    def _post(self, **overrides):
        return self.client.post(self.url, {**self.payload, **overrides}, format="json")

    def test_missing_token_is_rejected_before_storage_or_email(self):
        with patch("services.views.send_mail") as send_mail:
            response = self._post()

        self.assertEqual(response.status_code, 400)
        self.assertIn("turnstile", response.data["errors"])
        self.assertEqual(TalentRequest.objects.count(), 0)
        send_mail.assert_not_called()

    @patch("services.views.turnstile.verify", return_value=False)
    def test_failed_verification_is_rejected(self, verify):
        response = self._post(turnstile_token="bad-token")

        self.assertEqual(response.status_code, 400)
        self.assertIn("turnstile", response.data["errors"])
        verify.assert_called_once()
        self.assertEqual(TalentRequest.objects.count(), 0)

    @patch("services.views.send_mail", return_value=1)
    @patch("services.views.turnstile.verify", return_value=True)
    def test_valid_token_allows_the_request(self, verify, _send_mail):
        response = self._post(turnstile_token="good-token")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(TalentRequest.objects.count(), 1)
        verify.assert_called_once_with("good-token", "127.0.0.1")

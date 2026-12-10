"""Security and behaviour tests for the newsletter sign-up endpoint."""

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from content.models import NewsletterSubscriber


class NewsletterSubscribeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.url = reverse("content_api:newsletter-subscribe")

    def test_valid_email_is_stored_lowercase(self):
        response = self.client.post(
            self.url,
            {"email": "  Jane.Doe@Example.COM  "},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["success"])
        subscriber = NewsletterSubscriber.objects.get()
        self.assertEqual(subscriber.email, "jane.doe@example.com")
        self.assertTrue(subscriber.is_active)

    def test_existing_email_is_not_duplicated(self):
        NewsletterSubscriber.objects.create(email="jane@example.com")

        response = self.client.post(
            self.url,
            {"email": "JANE@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["success"])
        self.assertEqual(NewsletterSubscriber.objects.count(), 1)

    def test_inactive_subscriber_is_reactivated(self):
        NewsletterSubscriber.objects.create(email="jane@example.com", is_active=False)

        self.client.post(self.url, {"email": "jane@example.com"}, format="json")

        self.assertTrue(NewsletterSubscriber.objects.get(email="jane@example.com").is_active)

    def test_invalid_email_is_rejected(self):
        response = self.client.post(self.url, {"email": "not-an-email"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data["success"])
        self.assertEqual(NewsletterSubscriber.objects.count(), 0)

    def test_oversized_email_is_rejected(self):
        email = f"{'a' * 250}@example.com"

        response = self.client.post(self.url, {"email": email}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(NewsletterSubscriber.objects.count(), 0)

    def test_line_breaks_are_rejected(self):
        response = self.client.post(
            self.url,
            {"email": "jane@example.com\r\nBcc: victim@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(NewsletterSubscriber.objects.count(), 0)

    def test_script_payload_is_rejected(self):
        response = self.client.post(
            self.url,
            {"email": "<script>alert(1)</script>@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(NewsletterSubscriber.objects.count(), 0)

    def test_get_is_not_allowed(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 405)

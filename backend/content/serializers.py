"""Serializers for the public write endpoints in the content app."""

from rest_framework import serializers

from content.models import NewsletterSubscriber


class NewsletterSubscriberSerializer(serializers.ModelSerializer):
    """Validate one newsletter sign-up.

    Only the email address is accepted. It is trimmed, lower-cased and checked
    against the standard email format and the field's 254-character limit, so
    an oversized or malformed value can never reach the database.
    """

    email = serializers.EmailField(max_length=254)

    class Meta:
        model = NewsletterSubscriber
        fields = ["email"]

    def validate_email(self, value):
        email = value.strip().lower()
        if not email or any(char in email for char in "\x00\r\n\t "):
            raise serializers.ValidationError("Enter a valid email address.")
        return email

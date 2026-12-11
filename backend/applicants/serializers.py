"""Serializers for the Applicant intake API."""

from rest_framework import serializers

from applicants.models import Applicant

#: Longest motivation we accept. The column is a ``TextField`` so the database
#: itself would happily store far more; capping it here keeps a single request
#: from bloating the table or tying up the database while it writes.
MAX_MOTIVATION_LENGTH = 5000


class ApplicantSerializer(serializers.ModelSerializer):
    """Validate one application before it reaches the database.

    Every free-text field is length-capped and single-line fields reject line
    breaks, both so oversized payloads cannot exhaust storage and so a crafted
    name cannot inject extra headers into the notification email.
    """

    name = serializers.CharField(max_length=200)
    email = serializers.EmailField(max_length=254)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    motivation = serializers.CharField(max_length=MAX_MOTIVATION_LENGTH)

    class Meta:
        model = Applicant
        fields = ["name", "email", "phone", "choice", "motivation"]

    @staticmethod
    def _single_line(value):
        """Reject line breaks and NUL bytes in a one-line field."""
        if any(char in value for char in "\x00\r\n"):
            raise serializers.ValidationError("Enter a single line without control characters.")
        return value.strip()

    def validate_name(self, value):
        return self._single_line(value)

    def validate_phone(self, value):
        return self._single_line(value)

    def validate_motivation(self, value):
        if "\x00" in value:
            raise serializers.ValidationError("Remove unsupported control characters.")
        return value

    def validate_email(self, value):
        if Applicant.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An application with this email already exists.")
        return value

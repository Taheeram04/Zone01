"""Serializers for the Hire Talent request API."""

from rest_framework import serializers

from services.models import TalentRequest

#: Text fields that must stay on one line. Line breaks here would otherwise
#: flow into the notification email's subject and could inject extra headers.
SINGLE_LINE_FIELDS = ("name", "organisation", "roles", "skills")


class TalentRequestSerializer(serializers.ModelSerializer):
    """Validate an employer's shortlist request before it reaches the database.

    Every field is length-capped (the model columns and ``max_length`` below),
    single-line fields reject line breaks/NUL bytes, and the choice fields and
    people count are constrained so malformed or hostile values are rejected
    with a 400 instead of reaching storage or an email header.
    """

    name = serializers.CharField(max_length=200)
    organisation = serializers.CharField(max_length=200)
    email = serializers.EmailField(max_length=254)
    roles = serializers.CharField(max_length=300)
    skills = serializers.CharField(max_length=300)
    people = serializers.IntegerField(min_value=1, max_value=1000)
    employment = serializers.ChoiceField(choices=TalentRequest.EMPLOYMENT_CHOICES)
    arrangement = serializers.ChoiceField(choices=TalentRequest.ARRANGEMENT_CHOICES)
    start_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(max_length=600, required=False, allow_blank=True)

    class Meta:
        model = TalentRequest
        fields = [
            "name",
            "organisation",
            "email",
            "roles",
            "skills",
            "people",
            "employment",
            "arrangement",
            "start_date",
            "notes",
        ]

    @staticmethod
    def _single_line(value):
        if any(char in value for char in "\x00\r\n"):
            raise serializers.ValidationError("Enter a single line without control characters.")
        return value.strip()

    def validate_name(self, value):
        return self._single_line(value)

    def validate_organisation(self, value):
        return self._single_line(value)

    def validate_roles(self, value):
        return self._single_line(value)

    def validate_skills(self, value):
        return self._single_line(value)

    def validate_email(self, value):
        return value.strip().lower()

    def validate_notes(self, value):
        if "\x00" in value:
            raise serializers.ValidationError("Remove unsupported control characters.")
        return value.strip()

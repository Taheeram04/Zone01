"""Write endpoint for the *Hire Talent* shortlist form."""

import logging

from django.conf import settings
from django.core.mail import send_mail
from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from core.middleware import get_client_ip
from services import turnstile
from services.serializers import TalentRequestSerializer

logger = logging.getLogger(__name__)

DEFAULT_TALENT_EMAIL = "talent@zone01kisumu.ke"


def _single_line(value):
    """Collapse anything that could break an email header into spaces."""
    return " ".join(str(value or "").split())


def _notify_talent_team(talent_request):
    """Email the talent team a copy of a stored request (best effort).

    The row is already saved before this runs, so a mail outage never loses the
    request. Header values are built from validated single-line fields and then
    collapsed again here as defence in depth.
    """
    recipient = getattr(settings, "TALENT_REQUEST_EMAIL", "") or DEFAULT_TALENT_EMAIL
    subject = f"Talent request — {_single_line(talent_request.organisation)}"
    message = "\n".join(
        [
            "New talent shortlist request — Zone01 Kisumu",
            "",
            f"Name: {talent_request.name}",
            f"Organisation: {talent_request.organisation}",
            f"Work email: {talent_request.email}",
            f"Roles required: {talent_request.roles}",
            f"Skills required: {talent_request.skills}",
            f"Number of people: {talent_request.people}",
            f"Employment type: {talent_request.employment}",
            f"Work arrangement: {talent_request.arrangement}",
            f"Approximate start date: {talent_request.start_date or 'Flexible'}",
            "",
            f"Additional information: {talent_request.notes or 'None'}",
            "",
            f"Request ID: {talent_request.pk}",
        ]
    )

    try:
        sent = send_mail(
            subject=subject,
            message=message,
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@zone01kisumu.ke"),
            recipient_list=[recipient],
            fail_silently=True,
        )
        if not sent:
            logger.error(
                "Talent request %s was stored but the notification email failed",
                talent_request.pk,
            )
    except Exception:  # noqa: BLE001 - the request is already stored
        logger.exception("Failed to send the talent request notification")


class TalentRequestCreateView(APIView):
    """Accept a validated talent shortlist request.

    Public and unauthenticated, so it is deliberately narrow: a Cloudflare
    Turnstile token is verified before anything is stored or emailed, only the
    fields in :class:`~services.serializers.TalentRequestSerializer` are read,
    every value is length-capped and validated, and per-IP throttling limits
    abuse.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "talent_requests"

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        if not turnstile.verify(
            data.get("turnstile_token", ""),
            get_client_ip(request),
        ):
            return Response(
                {
                    "success": False,
                    "errors": {
                        "turnstile": [
                            "The security check could not be verified. "
                            "Please complete it and try again."
                        ]
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = TalentRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"success": False, "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        talent_request = serializer.save()
        _notify_talent_team(talent_request)
        return Response(
            {
                "success": True,
                "message": "Your request has been sent to the Zone01 talent team.",
            },
            status=status.HTTP_201_CREATED,
        )

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver

from applicants.models import Applicant

logger = logging.getLogger(__name__)


def _single_line(value):
    """Collapse anything that could break an email header into spaces."""
    return " ".join(str(value or "").split())


@receiver(post_save, sender=Applicant)
def notify_on_application(sender, instance, created, **kwargs):
    if not created:
        return

    # A failed notification must never make a successfully stored application
    # look like a server error. The serializer already rejects line breaks in
    # ``name``; collapsing here also protects rows created from the admin.
    try:
        # Confirmation to applicant
        send_mail(
            subject="Zone01 Application Received",
            message=(
                f"Hi {instance.name},\n\n"
                f"We received your application for {instance.get_choice_display()}. "
                "We'll be in touch.\n\nZone01 Team"
            ),
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@zone01kisumu.ke"),
            recipient_list=[instance.email],
            fail_silently=True,
        )
        # Staff notification
        staff_email = getattr(settings, "STAFF_NOTIFICATION_EMAIL", None)
        if staff_email:
            send_mail(
                subject=f"New Applicant: {_single_line(instance.name)}",
                message=(
                    "New application submitted.\n"
                    f"Name: {instance.name}\n"
                    f"Email: {instance.email}\n"
                    f"Track: {instance.get_choice_display()}\n"
                    f"Motivation: {instance.motivation}"
                ),
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@zone01kisumu.ke"),
                recipient_list=[staff_email],
                fail_silently=True,
            )
    except Exception:  # noqa: BLE001 - notifications are best-effort
        logger.exception("Failed to send application notification for id=%s", instance.pk)

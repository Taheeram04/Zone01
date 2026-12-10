import sys

from django.apps import AppConfig
from django.core.checks import Warning, register


class WhatsappBotConfig(AppConfig):
    default_auto_field = "django.db.models.AutoField"
    name = "whatsapp_bot"
    verbose_name = "WhatsApp assistant"


@register()
def whatsapp_config_check(app_configs, **kwargs):
    """Warn about incomplete WhatsApp configuration in production.

    These are warnings rather than errors so a deployment without WhatsApp
    enabled can still run. They surface during `manage.py check` and in any
    hosting dashboard that runs Django checks.
    """
    from django.conf import settings

    warnings = []
    # DEBUG and test runs are not production deployments.
    if settings.DEBUG or "test" in sys.argv:
        return warnings

    if not settings.WHATSAPP_VERIFY_TOKEN:
        warnings.append(
            Warning(
                "WHATSAPP_VERIFY_TOKEN is not set; Meta webhook verification will fail.",
                id="whatsapp_bot.W001",
            )
        )
    if settings.WHATSAPP_REQUIRE_SIGNATURE and not settings.WHATSAPP_APP_SECRET:
        warnings.append(
            Warning(
                "WHATSAPP_APP_SECRET is not set; signed webhook deliveries will be rejected.",
                id="whatsapp_bot.W002",
            )
        )
    if not settings.WHATSAPP_ACCESS_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
        warnings.append(
            Warning(
                "WHATSAPP_ACCESS_TOKEN or WHATSAPP_PHONE_NUMBER_ID is missing; "
                "outbound replies will fail.",
                id="whatsapp_bot.W003",
            )
        )
    if settings.WHATSAPP_DRY_RUN:
        warnings.append(
            Warning(
                "WHATSAPP_DRY_RUN is true; replies are logged instead of sent to users.",
                id="whatsapp_bot.W004",
            )
        )
    return warnings

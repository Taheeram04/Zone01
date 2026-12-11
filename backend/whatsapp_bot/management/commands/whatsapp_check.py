"""Diagnose the WhatsApp assistant configuration and recent deliveries.

Run this after setting the deployment secrets, or when users report that the
bot is silent:

    python manage.py whatsapp_check
    python manage.py whatsapp_check --skip-api

The command never prints secrets; it only reports whether each value is set.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.utils import OperationalError

from content.models import FaqItem
from whatsapp_bot.models import WhatsAppMessage


class Command(BaseCommand):
    help = "Check WhatsApp webhook/send configuration and recent delivery errors."

    def add_arguments(self, parser):
        parser.add_argument(
            "--skip-api",
            action="store_true",
            help="Do not call the Graph API to validate the access token.",
        )
        parser.add_argument(
            "--api-timeout",
            type=float,
            default=10.0,
            help="Seconds to wait for the Graph API check (default 10).",
        )

    def handle(self, *args, **options):
        self._check_settings()
        self._check_faqs()
        self._check_recent_messages()

        if options["skip_api"]:
            self.stdout.write("[INFO] Graph API check skipped (--skip-api).")
        else:
            self._check_graph_api(options["api_timeout"])

        self._print_next_steps()

    def _line(self, label, ok, detail):
        if ok is True:
            self.stdout.write(self.style.SUCCESS(f"[OK] {label}: {detail}"))
        elif ok is False:
            self.stdout.write(self.style.ERROR(f"[MISSING] {label}: {detail}"))
        else:
            self.stdout.write(f"[INFO] {label}: {detail}")

    def _check_settings(self):
        self.stdout.write(self.style.MIGRATE_HEADING("WhatsApp configuration"))
        verify_token = bool(settings.WHATSAPP_VERIFY_TOKEN)
        app_secret = bool(settings.WHATSAPP_APP_SECRET)
        access_token = bool(settings.WHATSAPP_ACCESS_TOKEN)
        phone_id = bool(settings.WHATSAPP_PHONE_NUMBER_ID)

        self._line(
            "WHATSAPP_VERIFY_TOKEN",
            verify_token,
            "set" if verify_token else "not set — Meta verification will return 403",
        )
        self._line(
            "WHATSAPP_APP_SECRET",
            app_secret,
            "set" if app_secret else "not set — signed webhook deliveries will be rejected",
        )
        self._line(
            "WHATSAPP_ACCESS_TOKEN",
            access_token,
            "set" if access_token else "not set — the bot cannot send replies",
        )
        self._line(
            "WHATSAPP_PHONE_NUMBER_ID",
            phone_id,
            "set" if phone_id else "not set — the bot cannot send replies",
        )

        if settings.WHATSAPP_DRY_RUN:
            self.stdout.write(
                self.style.WARNING(
                    "[WARN] WHATSAPP_DRY_RUN is true: replies are logged, not sent to users."
                )
            )
        else:
            self._line("WHATSAPP_DRY_RUN", True, "false (real replies enabled)")

        if settings.WHATSAPP_REQUIRE_SIGNATURE:
            self._line(
                "WHATSAPP_REQUIRE_SIGNATURE",
                app_secret,
                "true" if app_secret else "true, but no app secret is set",
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    "[WARN] WHATSAPP_REQUIRE_SIGNATURE is false: unsigned webhook posts "
                    "are accepted."
                )
            )

        self._line("WHATSAPP_API_VERSION", None, settings.WHATSAPP_API_VERSION)
        self._line(
            "WHATSAPP_WEBHOOK_PATH",
            None,
            "/webhooks/whatsapp/ (the no-slash /webhooks/whatsapp also works)",
        )

        if settings.WHATSAPP_AI_ENABLED:
            if settings.WHATSAPP_AI_API_KEY:
                self._line("WHATSAPP_AI", None, f"enabled with {settings.WHATSAPP_AI_MODEL}")
            else:
                self._line(
                    "WHATSAPP_AI",
                    None,
                    "enabled without a key — keyword matching only",
                )
        else:
            self._line("WHATSAPP_AI", None, "disabled — keyword matching only")

    def _check_faqs(self):
        self.stdout.write(self.style.MIGRATE_HEADING("FAQ knowledge base"))
        try:
            count = FaqItem.objects.filter(is_active=True, category__is_active=True).count()
        except OperationalError as exc:
            self.stdout.write(self.style.ERROR(f"[FAIL] Database unavailable: {exc}"))
            return
        if count:
            self._line("Active FAQ items", True, str(count))
        else:
            self._line(
                "Active FAQ items",
                False,
                "none — run `python manage.py seed_faqs` or activate FAQ rows in the admin",
            )

        fallback = (getattr(settings, "WHATSAPP_FALLBACK_MESSAGE", "") or "").strip()
        handoff = (getattr(settings, "WHATSAPP_HANDOFF_NUMBER", "") or "").strip()
        self._line(
            "Unmatched-question reply",
            bool(fallback or handoff),
            "fallback message and/or handoff number configured"
            if fallback or handoff
            else "neither WHATSAPP_FALLBACK_MESSAGE nor WHATSAPP_HANDOFF_NUMBER is set",
        )

    def _check_recent_messages(self):
        self.stdout.write(self.style.MIGRATE_HEADING("Recent outbound messages"))
        try:
            recent = list(
                WhatsAppMessage.objects.filter(direction=WhatsAppMessage.Direction.OUTBOUND)
                .select_related("contact")
                .order_by("-created_at")[:5]
            )
        except OperationalError as exc:
            self.stdout.write(self.style.ERROR(f"[FAIL] Database unavailable: {exc}"))
            return
        if not recent:
            self.stdout.write("[INFO] No outbound messages recorded yet.")
            return

        for message in recent:
            status = message.status
            extra = f" — {message.error[:200]}" if message.error else ""
            line = f"{message.created_at:%Y-%m-%d %H:%M}  {message.contact.wa_id}  {status}{extra}"
            if status == WhatsAppMessage.Status.FAILED:
                self.stdout.write(self.style.ERROR(line))
            elif status == WhatsAppMessage.Status.DRY_RUN:
                self.stdout.write(self.style.WARNING(line))
            else:
                self.stdout.write(line)

    def _graph_get(self, path, timeout):
        """GET a Graph API path, returning ``(data, error_code, error_text)``."""
        url = f"https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/{path}"
        request = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read(1_000_000).decode("utf-8") or "{}"), None, ""
        except urllib.error.HTTPError as exc:
            return None, exc.code, exc.read(500).decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            return None, None, str(exc)

    def _check_graph_api(self, timeout):
        self.stdout.write(self.style.MIGRATE_HEADING("Graph API check"))
        if not settings.WHATSAPP_ACCESS_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
            self.stdout.write(
                self.style.WARNING(
                    "[SKIP] Cannot call Graph API without WHATSAPP_ACCESS_TOKEN and "
                    "WHATSAPP_PHONE_NUMBER_ID."
                )
            )
            return

        me, code, detail = self._graph_get("me?fields=id,name", timeout)
        if me is None:
            if code == 401:
                self.stdout.write(
                    self.style.ERROR(
                        "[FAIL] The access token is invalid or expired. Temporary tokens "
                        "last 24 hours; use a permanent System User token."
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f"[FAIL] Could not validate the access token: {detail}")
                )
            return
        self._line(
            "Access token",
            True,
            f"valid for {me.get('name') or me.get('id', 'the app')}",
        )

        phone, code, detail = self._graph_get(
            f"{settings.WHATSAPP_PHONE_NUMBER_ID}"
            "?fields=display_phone_number,verified_name,quality_rating",
            timeout,
        )
        if phone is None:
            self.stdout.write(
                self.style.ERROR(
                    f"[FAIL] Could not read WHATSAPP_PHONE_NUMBER_ID (HTTP {code}): {detail}"
                )
            )
            self.stdout.write(
                "       Use the Phone number ID (not the phone number itself) and make sure "
                "the token can access it."
            )
            return

        self.stdout.write(
            self.style.SUCCESS(
                "[OK] Phone number "
                f"{phone.get('display_phone_number', 'unknown')} "
                f"({phone.get('verified_name', 'unknown business')}), "
                f"quality={phone.get('quality_rating', 'n/a')}"
            )
        )

    def _print_next_steps(self):
        self.stdout.write(self.style.MIGRATE_HEADING("If users still get no reply"))
        self.stdout.write(
            "  1. Meta → WhatsApp → Configuration → Webhook: use "
            "https://<public-host>/webhooks/whatsapp/ (or without the trailing slash), "
            "enter the same verify token, and subscribe to the `messages` field.\n"
            "  2. Use a permanent System User access token; the 24-hour token from "
            "API Setup expires and the bot silently stops sending.\n"
            "  3. Make sure the app is Live (or the recipient is added as a test number) "
            "and the business phone number is verified.\n"
            "  4. Check Admin → WhatsApp assistant → WhatsApp messages for inbound rows "
            "and failed outbound errors.\n"
            "  5. If there are no inbound rows at all, Meta is not reaching this webhook; "
            "check the callback URL, verify token and app secret."
        )

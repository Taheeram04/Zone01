"""WhatsApp Cloud API webhook.

One endpoint handles both halves of the Meta webhook contract:

* ``GET``  - verification handshake (echo the ``hub.challenge`` when the token
  matches ``WHATSAPP_VERIFY_TOKEN``).
* ``POST`` - event delivery. Each inbound text message is matched against the
  FAQ knowledge base (see :mod:`whatsapp_bot.retrieval`) and answered in the
  visitor's language. The first message of a conversation (or the first after
  24 hours of silence) also gets a welcome message.

If a question cannot be answered from the FAQs, no reply is sent: the message
stays in the admin inbox for the communication team to handle personally.

Processing is synchronous and always returns ``200`` to Meta, even when an
internal error occurs, so a transient failure cannot trigger an endless retry
loop. Failures are logged and captured on the message row for staff to review.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import RequestDataTooBig
from django.http import (
    HttpResponse,
    HttpResponseBadRequest,
    HttpResponseNotAllowed,
    JsonResponse,
)
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from whatsapp_bot import ai, client
from whatsapp_bot.i18n import SWAHILI, detect_language
from whatsapp_bot.models import WhatsAppContact, WhatsAppMessage
from whatsapp_bot.retrieval import get_matcher, tokenize

logger = logging.getLogger(__name__)

#: WhatsApp's customer-service window. A reply more than 24 hours after the
#: last inbound message starts a new conversation, so we greet again.
SESSION_WINDOW = timedelta(hours=24)

#: Hard limits for one delivery. Meta batches a handful of events per call;
#: these caps stop a forged (or absurdly large) payload from turning one HTTP
#: request into thousands of database writes.
MAX_WEBHOOK_BYTES = 1_000_000
MAX_WEBHOOK_ENTRIES = 10
MAX_WEBHOOK_CHANGES = 20
MAX_WEBHOOK_CONTACTS = 100
MAX_WEBHOOK_MESSAGES = 50

#: WhatsApp text messages are limited to 4096 characters; IDs and profile names
#: must fit the model columns. Values outside these bounds are dropped or
#: truncated before they touch the database.
MAX_MESSAGE_CHARS = 4096
MAX_WA_ID_LENGTH = 32
MAX_WA_MESSAGE_ID_LENGTH = 128
MAX_PROFILE_NAME_LENGTH = 150

#: Bare greetings. They get the welcome message but no FAQ answer.
GREETING_WORDS = frozenset(
    {
        "hi",
        "hello",
        "hey",
        "habari",
        "jambo",
        "mambo",
        "sasa",
        "vipi",
        "niaje",
        "hujambo",
        "sijambo",
        "habari yako",
        "habari za asubuhi",
        "habari za mchana",
        "habari za jioni",
        "mambo vipi",
        "morning",
        "afternoon",
        "evening",
        "good morning",
        "good afternoon",
        "good evening",
    }
)


@csrf_exempt
def webhook(request):
    """Dispatch the verification handshake and event deliveries by method."""
    if request.method == "GET":
        return _verify(request)
    if request.method == "POST":
        return _receive(request)
    return HttpResponseNotAllowed(["GET", "POST"])


def _verify(request):
    """Answer Meta's ``hub.challenge`` when the verify token matches."""
    mode = request.GET.get("hub.mode")
    token = request.GET.get("hub.verify_token") or ""
    challenge = request.GET.get("hub.challenge") or ""
    expected = settings.WHATSAPP_VERIFY_TOKEN or ""
    if mode == "subscribe" and expected and hmac.compare_digest(token, expected):
        return HttpResponse(challenge, content_type="text/plain")
    logger.warning(
        "WhatsApp verification failed (mode=%r, verify_token_configured=%s). "
        "Check WHATSAPP_VERIFY_TOKEN matches the Meta dashboard.",
        mode,
        bool(expected),
    )
    return HttpResponse("Verification failed", status=403, content_type="text/plain")


def _signature_ok(request) -> bool:
    """Verify the ``X-Hub-Signature-256`` header against the app secret.

    When ``WHATSAPP_APP_SECRET`` is unset, unsigned deliveries are accepted only
    while ``WHATSAPP_REQUIRE_SIGNATURE`` is false (the default only in DEBUG).
    A production deployment that forgot the secret therefore rejects the
    webhook instead of letting anyone who knows the URL write conversations and
    trigger outbound messages.
    """
    secret = settings.WHATSAPP_APP_SECRET
    if not secret:
        if settings.WHATSAPP_REQUIRE_SIGNATURE:
            logger.error(
                "Rejecting WhatsApp webhook: WHATSAPP_APP_SECRET is not configured "
                "and signature verification is required."
            )
            return False
        return True
    header = request.headers.get("X-Hub-Signature-256", "")
    prefix = "sha256="
    if not header.startswith(prefix):
        logger.warning("WhatsApp webhook rejected: X-Hub-Signature-256 header is missing")
        return False
    expected = hmac.new(secret.encode("utf-8"), request.body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(header[len(prefix) :], expected):
        logger.warning(
            "WhatsApp webhook rejected: signature does not match WHATSAPP_APP_SECRET. "
            "Check the app secret in the Meta dashboard and the deployment environment."
        )
        return False
    return True


def _receive(request):
    try:
        announced_size = int(request.META.get("CONTENT_LENGTH") or 0)
    except (TypeError, ValueError):
        announced_size = 0
    if announced_size > MAX_WEBHOOK_BYTES:
        return HttpResponse("Payload too large", status=413, content_type="text/plain")

    try:
        if not _signature_ok(request):
            return HttpResponse("Invalid signature", status=403, content_type="text/plain")
    except RequestDataTooBig:
        return HttpResponse("Payload too large", status=413, content_type="text/plain")

    try:
        raw_body = request.body
    except RequestDataTooBig:
        return HttpResponse("Payload too large", status=413, content_type="text/plain")
    if len(raw_body) > MAX_WEBHOOK_BYTES:
        return HttpResponse("Payload too large", status=413, content_type="text/plain")
    try:
        payload = json.loads(raw_body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        logger.warning("WhatsApp webhook rejected: request body is not valid JSON")
        return HttpResponseBadRequest("Invalid JSON")
    if not isinstance(payload, dict):
        return HttpResponseBadRequest("Invalid JSON")
    try:
        _process(payload)
    except Exception:  # noqa: BLE001 - never bounce an error back to Meta
        logger.exception("Error while processing WhatsApp webhook payload")
    return JsonResponse({"status": "ok"})


def _process(payload):
    """Walk a webhook payload and answer inbound text messages.

    The payload shape is treated as hostile: every collection is type-checked
    and capped, so a malformed body cannot raise, loop forever or cause an
    unbounded number of database writes.
    """
    matcher = get_matcher()
    entries = payload.get("entry")
    if not isinstance(entries, list):
        return

    processed = 0
    for entry in entries[:MAX_WEBHOOK_ENTRIES]:
        if not isinstance(entry, dict):
            continue
        changes = entry.get("changes")
        if not isinstance(changes, list):
            continue
        for change in changes[:MAX_WEBHOOK_CHANGES]:
            if not isinstance(change, dict):
                continue
            value = change.get("value")
            if not isinstance(value, dict):
                continue

            names = {}
            contacts = value.get("contacts")
            if isinstance(contacts, list):
                for contact in contacts[:MAX_WEBHOOK_CONTACTS]:
                    if not isinstance(contact, dict):
                        continue
                    wa_id = contact.get("wa_id")
                    profile = contact.get("profile")
                    name = profile.get("name", "") if isinstance(profile, dict) else ""
                    if isinstance(wa_id, str) and isinstance(name, str):
                        names[wa_id] = name

            messages = value.get("messages")
            if not isinstance(messages, list):
                continue
            for message in messages:
                if processed >= MAX_WEBHOOK_MESSAGES:
                    logger.warning(
                        "WhatsApp webhook exceeded %s messages; ignoring the rest",
                        MAX_WEBHOOK_MESSAGES,
                    )
                    return
                processed += 1
                if isinstance(message, dict):
                    _handle_message(message, names, matcher)


def _compose_reply(text, matcher, language):
    """Return ``(reply_text | None, matched_faq | None, score)``.

    The AI layer, when configured, answers from the FAQ knowledge base with a
    real language model and mirrors the visitor's language. The keyword matcher
    runs first so its best FAQ is recorded for the audit trail and used as the
    fallback if the AI call fails or is disabled.

    ``None`` means the question is not covered by the FAQs. The caller then
    sends nothing, leaving the conversation for the communication team.
    """
    item, score = matcher.best_match(text)
    ai_reply = ai.generate_reply(
        text,
        items=getattr(matcher, "items", None),
        language=language,
    )
    if ai_reply:
        return ai_reply, item, score
    if item is not None:
        return item.answer_for(language), item, score
    return None, None, score


def _welcome_for(language: str) -> str:
    """Return the welcome message for ``language`` (English if untranslated)."""
    setting = "WHATSAPP_WELCOME_MESSAGE_SW" if language == SWAHILI else "WHATSAPP_WELCOME_MESSAGE"
    return (
        getattr(settings, setting, "") or getattr(settings, "WHATSAPP_WELCOME_MESSAGE", "") or ""
    ).strip()


def _is_greeting(text: str) -> bool:
    """Whether a message is only a greeting (so no FAQ answer is needed)."""
    cleaned = " ".join(text.lower().strip("!.,?¿¡ ").split())
    return not cleaned or cleaned in GREETING_WORDS or not tokenize(cleaned)


def _starts_new_session(contact) -> bool:
    """Whether this inbound message opens a fresh 24-hour conversation."""
    if contact.message_count == 0:
        return True
    return timezone.now() - contact.last_seen > SESSION_WINDOW


def _contact_rate_limited(wa_id: str) -> bool:
    """Whether one sender has exceeded the per-minute message allowance.

    Anyone can message the public WhatsApp number, so without a ceiling one
    person could drive unlimited AI calls, outbound replies and database rows.
    The counter is intentionally per contact rather than global.
    """
    key = f"whatsapp-rate:{wa_id}"
    limit = settings.WHATSAPP_MAX_MESSAGES_PER_MINUTE
    try:
        if cache.add(key, 1, timeout=60):
            return False
        count = cache.incr(key)
    except ValueError:
        # The key expired between add() and incr(); start a new window.
        cache.set(key, 1, timeout=60)
        return False
    return count > limit


def _send_and_record(contact, wa_id, body, matched=None, score=None):
    """Send one outbound message and persist it, logging any delivery error."""
    outbound = WhatsAppMessage(
        contact=contact,
        direction=WhatsAppMessage.Direction.OUTBOUND,
        body=body,
        matched_faq=matched,
        match_score=score,
    )
    try:
        message_id, status = client.send_text(wa_id, body)
        outbound.wa_message_id = message_id
        outbound.status = status
    except client.WhatsAppSendError as exc:
        outbound.status = WhatsAppMessage.Status.FAILED
        outbound.error = str(exc)
        logger.warning("Failed to send WhatsApp reply to %s: %s", wa_id, exc)
    outbound.save()
    return outbound


def _handle_message(message, names, matcher):
    """Answer one inbound message, logging both sides of the exchange."""
    if message.get("type") != "text":
        return
    wa_id = message.get("from")
    wa_message_id = message.get("id")
    if not isinstance(wa_id, str) or not isinstance(wa_message_id, str):
        return
    wa_id = wa_id.strip()
    wa_message_id = wa_message_id.strip()
    if not wa_id or not wa_message_id:
        return
    if len(wa_id) > MAX_WA_ID_LENGTH or len(wa_message_id) > MAX_WA_MESSAGE_ID_LENGTH:
        logger.warning("Ignoring WhatsApp message with an oversized sender or message id")
        return

    # Meta retries deliveries; a known id means we already handled this one.
    if WhatsAppMessage.objects.filter(wa_message_id=wa_message_id).exists():
        return

    if _contact_rate_limited(wa_id):
        logger.warning("Rate limit reached for WhatsApp contact %s; ignoring message", wa_id)
        return

    text = message.get("text")
    raw_body = text.get("body") if isinstance(text, dict) else None
    if not isinstance(raw_body, str):
        return
    body = raw_body.strip()
    if len(body) > MAX_MESSAGE_CHARS:
        logger.warning("Truncating an oversized WhatsApp message from %s", wa_id)
        body = body[:MAX_MESSAGE_CHARS]
    language = detect_language(body)
    name = names.get(wa_id, "")
    name = name.strip()[:MAX_PROFILE_NAME_LENGTH] if isinstance(name, str) else ""

    contact, _created = WhatsAppContact.objects.get_or_create(
        wa_id=wa_id, defaults={"profile_name": name}
    )
    new_session = _starts_new_session(contact)
    if name and name != contact.profile_name:
        contact.profile_name = name
    contact.message_count += 1
    contact.save(update_fields=["profile_name", "message_count", "last_seen"])

    WhatsAppMessage.objects.create(
        contact=contact,
        direction=WhatsAppMessage.Direction.INBOUND,
        body=body,
        wa_message_id=wa_message_id,
        status=WhatsAppMessage.Status.RECEIVED,
    )

    if new_session:
        welcome = _welcome_for(language)
        if welcome:
            _send_and_record(contact, wa_id, welcome)
        # A bare "hi"/"hello" is answered by the welcome itself.
        if _is_greeting(body):
            return

    reply, matched, score = _compose_reply(body, matcher, language)
    if reply:
        _send_and_record(contact, wa_id, reply, matched, score)
        return

    # Nothing in the FAQ knowledge base covers this question. Acknowledge it so
    # the visitor knows it was received, then forward it to a human inbox when
    # one is configured.
    handoff = (getattr(settings, "WHATSAPP_HANDOFF_NUMBER", "") or "").strip()
    if wa_id == handoff:
        return

    fallback = (getattr(settings, "WHATSAPP_FALLBACK_MESSAGE", "") or "").strip()
    if fallback:
        _send_and_record(contact, wa_id, fallback)

    if not fallback and not handoff:
        logger.warning(
            "No FAQ/AI answer for %s and neither WHATSAPP_FALLBACK_MESSAGE nor "
            "WHATSAPP_HANDOFF_NUMBER is configured; the visitor received no reply.",
            wa_id,
        )

    if handoff:
        forward = f"New WhatsApp question from {name or wa_id} (+{wa_id}):\n\n{body}"
        # Record the handoff on the handoff number's own thread, so staff can
        # confirm from the admin messages whether it was sent and see any error.
        handoff_contact, _created = WhatsAppContact.objects.get_or_create(
            wa_id=handoff,
            defaults={"profile_name": "Zone01 handoff inbox"},
        )
        _send_and_record(handoff_contact, handoff, forward)

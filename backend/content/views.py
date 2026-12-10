"""Write endpoints for the content app.

* The admin-side upload endpoint backs the CKEditor toolbar on
  ``CommunityPost.body``. Files are stored through Django's default storage
  (filesystem locally, S3 when configured) and the editor gets back the public
  URL.
* The newsletter sign-up endpoint is the only public write route here; it is
  validated and throttled before touching the database.
"""

import logging
import os
import uuid

from django.conf import settings
from django.core.files.storage import default_storage
from django.db import IntegrityError
from django.http import JsonResponse
from django.utils.text import get_valid_filename
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from content.models import NewsletterSubscriber
from content.serializers import NewsletterSubscriberSerializer

logger = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
DOCUMENT_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".ppt",
    ".pptx",
    ".txt",
    ".csv",
}


def _error(message, status=400):
    """Return the JSON shape CKEditor expects for a failed upload."""
    return JsonResponse(
        {"uploaded": 0, "error": {"message": message}},
        status=status,
    )


def _same_origin(request) -> bool:
    """Whether a browser request came from an allowed origin.

    The editor upload is CSRF-exempt (CKEditor's XHR upload does not send the
    CSRF header), so check the browser's ``Origin`` as extra defence. Requests
    without an ``Origin`` (non-browser clients) still need a staff session.
    """
    origin = request.headers.get("Origin")
    if not origin:
        return True
    allowed = {f"{request.scheme}://{request.get_host()}"}
    allowed.update(getattr(settings, "CSRF_TRUSTED_ORIGINS", []))
    return origin.rstrip("/") in {url.rstrip("/") for url in allowed}


# CKEditor's XHR upload does not send Django's CSRF header, so this endpoint is
# CSRF-exempt. It is restricted to authenticated staff and to a small allow-list
# of image/document extensions, and every file is stored under ``community/``.
@csrf_exempt
@require_POST
def community_upload(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return _error("You do not have permission to upload files.", status=403)
    if not _same_origin(request):
        return _error("Cross-origin uploads are not allowed.", status=403)

    upload = request.FILES.get("upload")
    if not upload:
        return _error("No file was received.")

    if upload.size > MAX_UPLOAD_BYTES:
        return _error("The file is larger than the 10 MB limit.")

    kind = request.GET.get("type", "image")
    allowed = IMAGE_EXTENSIONS if kind == "image" else IMAGE_EXTENSIONS | DOCUMENT_EXTENSIONS

    extension = os.path.splitext(upload.name)[1].lower()
    if extension not in allowed:
        labels = "images" if kind == "image" else "images or documents"
        return _error(f"Only {labels} can be uploaded here.")

    original_name = get_valid_filename(os.path.basename(upload.name)) or f"upload{extension}"
    stored_name = default_storage.save(
        f"community/{uuid.uuid4().hex[:8]}-{original_name}",
        upload,
    )

    return JsonResponse(
        {
            "uploaded": 1,
            "fileName": original_name,
            "url": default_storage.url(stored_name),
        }
    )


class NewsletterSubscribeView(APIView):
    """Subscribe an email address to the community newsletter.

    This is a public, unauthenticated endpoint, so it is deliberately narrow:

    * only ``POST`` is routed here and only an ``email`` field is read;
    * the value is validated and length-capped by the serializer before any
      database access (the ORM parameterises it, so it cannot inject SQL);
    * per-IP throttling limits how many rows one client can create;
    * the same success response is returned for new and existing addresses, so
      the endpoint cannot be used to test whether an address is already on the
      list.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "newsletter"

    def post(self, request):
        serializer = NewsletterSubscriberSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"success": False, "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = serializer.validated_data["email"]
        try:
            subscriber, _created = NewsletterSubscriber.objects.get_or_create(email=email)
            if not _created and not subscriber.is_active:
                subscriber.is_active = True
                subscriber.save(update_fields=["is_active", "updated_at"])
        except IntegrityError:
            # Another request inserted the same address between the lookup and
            # the insert. That is still a successful sign-up.
            pass
        except Exception:  # noqa: BLE001 - never expose database details publicly
            logger.exception("Failed to store newsletter subscriber")
            return Response(
                {"success": False, "error": "Unable to subscribe right now. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "You're subscribed to the Zone01 community list.",
            }
        )

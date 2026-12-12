"""Root URL configuration for the Zone01 site.

One Django service hosts the whole product:

* ``/api/``     - the JSON API the React frontend consumes. Most routes are
  read-only content; ``/api/applicants/``, ``/api/newsletter/`` and
  ``/api/services/talent-requests/`` accept validated, throttled POSTs.
  ``/api/services/`` serves the Hire Talent service catalogue.
* ``/<admin path>/`` - the Django admin and the two-factor setup/login flow.
  The path is ``DJANGO_ADMIN_PATH`` (default ``admin``) so it can be hidden in
  production. The old ``/admin/`` path becomes a honeypot when it is moved.
* ``/healthz``  - liveness check.
* ``/webhooks/whatsapp/`` - Meta WhatsApp Cloud API webhook (FAQ assistant).
* everything else - the built React SPA (client-side routing), served by
  :func:`core.views.spa`. Build it with ``make frontend``.
"""

import re

from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView
from django.views.i18n import JavaScriptCatalog
from two_factor.urls import urlpatterns as two_factor_urls

from content import views as content_views
from core.views import (
    admin_honeypot,
    api_not_found,
    frontend_status,
    health,
    robots_txt,
    sitemap_xml,
    spa,
)
from whatsapp_bot import views as whatsapp_views

#: Admin prefix without leading/trailing slashes, e.g. ``admin``.
ADMIN_PATH = settings.ADMIN_URL_PATH
ADMIN_PREFIX = f"{ADMIN_PATH}/"

admin.site.site_header = "Zone01 CMS"
admin.site.site_title = "Zone01 CMS"
admin.site.index_title = "Content dashboard"
admin.site.index_template = "admin/frontend_status_index.html"

urlpatterns = [
    path("healthz", health, name="health"),
    path("api/services/", include("services.urls")),
    path("api/", include("content.urls")),
    path("api/applicants/", include("applicants.urls")),
    # Rich-text editor uploads (staff only; see content.views.community_upload).
    path(
        f"{ADMIN_PREFIX}community-upload/",
        content_views.community_upload,
        name="community-upload",
    ),
    # Unknown API paths must 404 as JSON, not fall through to the SPA.
    re_path(r"^api/.*$", api_not_found, name="api-not-found"),
    # WhatsApp Cloud API webhook (GET verify + POST events). Public and
    # CSRF-exempt; see whatsapp_bot.views. Meta's dashboard sometimes stores
    # the callback URL without the trailing slash, so route both forms to the
    # same view instead of letting APPEND_SLASH redirect a POST (Meta does not
    # replay failed POSTs).
    path("webhooks/whatsapp", whatsapp_views.webhook, name="whatsapp-webhook-no-slash"),
    path("webhooks/whatsapp/", include("whatsapp_bot.urls")),
]

i18n_urlpatterns = [
    path("jsi18n/", JavaScriptCatalog.as_view(), name="javascript-catalog"),
    path(
        f"{ADMIN_PREFIX}frontend-status/",
        frontend_status,
        name="frontend-status",
    ),
    # People often type the admin URL without the trailing slash. Without this
    # the SPA catch-all would swallow it and the CMS login would never appear.
    path(
        ADMIN_PATH,
        RedirectView.as_view(pattern_name="admin:index", permanent=False),
        name="admin-slash-redirect",
    ),
]

if settings.ADMIN_2FA_ENABLED:
    # TOTP setup, challenge, backup tokens and the login wizard live beside the
    # admin (so they share the same discoverable-but-hidden prefix). The package
    # ships a ``(patterns, app_name)`` tuple, so include it directly rather than
    # passing the module path.
    i18n_urlpatterns.append(path(ADMIN_PREFIX, include(two_factor_urls)))

i18n_urlpatterns += [
    path(ADMIN_PREFIX, admin.site.urls),
    path("filer/", include("filer.urls")),
]

urlpatterns += i18n_patterns(*i18n_urlpatterns, prefix_default_language=False)

if settings.ADMIN_HONEYPOT_ENABLED:
    # A moved admin leaves the conventional /admin/ path free for a decoy login
    # that logs probes. It never authenticates anyone and never redirects to the
    # real admin, so scanners cannot confirm which path is live.
    honeypot = re.escape(settings.ADMIN_HONEYPOT_PATH)
    urlpatterns += [
        re_path(rf"^{honeypot}(?:/.*)?$", admin_honeypot, name="admin-honeypot"),
    ]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Crawler files must live at the domain root, before the SPA catch-all. The
# built frontend ships both files; the views read them from FRONTEND_DIST.
urlpatterns += [
    path("robots.txt", robots_txt, name="robots-txt"),
    path("sitemap.xml", sitemap_xml, name="sitemap"),
]

# The SPA is the catch-all and must be registered last: it owns every remaining
# public path (client-side routing). Assets are requested under /static/, which
# the staticfiles app (dev) or WhiteNoise (production) serves before this.
urlpatterns += [re_path(r"^(?P<path>.*)$", spa, name="spa")]

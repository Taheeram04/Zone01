"""The project's Django admin site.

When ``ADMIN_2FA_ENABLED`` is true, every staff account must have completed a
second-factor challenge before any admin view (including the login redirect)
becomes available. Local development and the test suite run with DEBUG=true and
therefore use the standard admin site unless the setting is overridden.
"""

from django.conf import settings
from django.contrib.admin import AdminSite

if settings.ADMIN_2FA_ENABLED:
    from two_factor.admin import AdminSiteOTPRequired

    _AdminSiteBase = AdminSiteOTPRequired
else:
    _AdminSiteBase = AdminSite


class Zone01AdminSite(_AdminSiteBase):
    """Admin site with an optional OTP-verified staff requirement."""

"""App configuration that swaps in the hardened admin site.

Django's admin app instantiates ``default_site`` lazily. Pointing it at our
subclass (rather than patching ``admin.site`` after the fact) is the supported
way to install an ``AdminSite`` that enforces two-factor authentication.
"""

from django.contrib.admin.apps import AdminConfig


class Zone01AdminConfig(AdminConfig):
    default_site = "config.admin_site.Zone01AdminSite"

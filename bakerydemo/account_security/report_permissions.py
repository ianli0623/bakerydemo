"""Explicit, read-only grants for the four reports exposed by this site."""

from django.conf import settings
from django.contrib.auth.models import Permission
from django.utils.translation import gettext_lazy as _

REPORT_LABELS = {
    "view_password_expiry_report": _("Password expiry reminders"),
    "view_windows_hello_report": _("Windows Hello management"),
    "view_site_history_report": _("Site history"),
    "view_aging_pages_report": _("Aging pages"),
}


def report_permissions():
    return Permission.objects.filter(
        content_type__app_label="account_security",
        content_type__model="reportaccess",
        codename__in=REPORT_LABELS,
    )


def can_view_report(user, codename):
    if not user.is_authenticated or not user.is_active or codename not in REPORT_LABELS:
        return False
    if codename == "view_aging_pages_report" and not getattr(
        settings, "WAGTAIL_AGING_PAGES_ENABLED", True
    ):
        return False
    return user.has_perms(
        [
            "wagtailadmin.access_admin",
            "account_security." + codename,
        ]
    )

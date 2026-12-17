from django.urls import path, reverse
from django.utils.translation import gettext_lazy as _
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from . import browse_hooks  # noqa: F401
from .passkey_views import (
    passkey_generate_enrolment,
    passkey_management,
    passkey_revoke,
)
from .report_permissions import can_view_report
from .reports import password_expiry_report
from .user_bulk_actions import SecureDeleteBulkAction

hooks.register("register_bulk_action", SecureDeleteBulkAction, order=100)


class PasswordExpiryReportMenuItem(MenuItem):
    def is_shown(self, request):
        return can_view_report(request.user, "view_password_expiry_report")


class PasskeyManagementReportMenuItem(MenuItem):
    def is_shown(self, request):
        return can_view_report(request.user, "view_windows_hello_report")


@hooks.register("construct_reports_menu")
def apply_report_browse_permissions(request, menu_items):
    reports = (
        (
            "site-history",
            "view_site_history_report",
            _("Site history"),
            "history",
            "site_history",
            1000,
        ),
        (
            "aging-pages",
            "view_aging_pages_report",
            _("Aging pages"),
            "time",
            "aging_pages",
            1100,
        ),
    )
    menu_items[:] = [
        item for item in menu_items if item.name not in {"site-history", "aging-pages"}
    ]
    for name, permission, label, icon, route, order in reports:
        if can_view_report(request.user, permission):
            menu_items.append(
                MenuItem(
                    label,
                    reverse("wagtailadmin_reports:" + route),
                    name=name,
                    icon_name=icon,
                    order=order,
                )
            )


@hooks.register("register_admin_urls")
def register_account_security_report_urls():
    return [
        path(
            "reports/password-expiry/",
            password_expiry_report,
            name="account_security_password_expiry_report",
        ),
        path(
            "reports/windows-hello/",
            passkey_management,
            name="account_security_passkey_management",
        ),
        path(
            "reports/windows-hello/users/<int:user_id>/enrolment/",
            passkey_generate_enrolment,
            name="account_security_passkey_generate_enrolment",
        ),
        path(
            "reports/windows-hello/credentials/<int:credential_id>/revoke/",
            passkey_revoke,
            name="account_security_passkey_revoke",
        ),
    ]


@hooks.register("register_reports_menu_item")
def register_password_expiry_report_menu_item():
    return PasswordExpiryReportMenuItem(
        _("Password expiry reminders"),
        reverse("account_security_password_expiry_report"),
        name="password-expiry-reminders",
        icon_name="date",
        order=600,
    )


@hooks.register("register_reports_menu_item")
def register_passkey_management_report_menu_item():
    return PasskeyManagementReportMenuItem(
        _("Windows Hello management"),
        reverse("account_security_passkey_management"),
        name="windows-hello-management",
        icon_name="user",
        order=610,
    )

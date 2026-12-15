from django.urls import path, reverse
from django.utils.translation import gettext_lazy as _
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from . import content_review
from .content_roles import can_review_content, is_supervisor
from .passkey_views import (
    passkey_generate_enrolment,
    passkey_management,
    passkey_revoke,
)
from .reports import password_expiry_report
from .user_bulk_actions import SecureDeleteBulkAction

hooks.register("register_bulk_action", SecureDeleteBulkAction, order=100)


class PasswordExpiryReportMenuItem(MenuItem):
    def is_shown(self, request):
        return request.user.is_superuser


class PasskeyManagementReportMenuItem(MenuItem):
    def is_shown(self, request):
        return request.user.is_superuser


@hooks.register("register_admin_urls")
def register_account_security_report_urls():
    return [
        path("content-review/", content_review.page_index, name="content_review_index"),
        path(
            "content-review/<int:page_id>/",
            content_review.page_detail,
            name="content_review_detail",
        ),
        path(
            "content-review/<int:page_id>/preview/<str:version>/",
            content_review.page_preview,
            name="content_review_preview",
        ),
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


class ContentReviewMenuItem(MenuItem):
    def is_shown(self, request):
        return can_review_content(request.user)


@hooks.register("register_admin_menu_item")
def register_content_review_menu():
    return ContentReviewMenuItem(
        "頁面唯讀預覽",
        reverse("content_review_index"),
        name="content-review",
        icon_name="view",
        order=90,
    )


@hooks.register("construct_main_menu")
def restrict_supervisor_menu(request, menu_items):
    if is_supervisor(request.user):
        menu_items[:] = [item for item in menu_items if item.name == "content-review"]


@hooks.register("construct_wagtail_userbar")
def hide_supervisor_edit_userbar(request, items, page):
    if is_supervisor(request.user):
        items[:] = []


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

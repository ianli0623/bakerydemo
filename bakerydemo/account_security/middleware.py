from django.conf import settings
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from wagtail.admin import messages

from .content_roles import is_supervisor
from .models import FastIdUserLink
from .services import (
    get_password_expiry_status,
    get_security_state,
    password_is_expired,
)
from .views import RETURN_TO_SESSION_KEY

ALLOWED_URL_NAMES = {
    "admin:logout",
    "wagtailadmin_javascript_catalog",
    "wagtailadmin_logout",
    "wagtailadmin_sprite",
}
LEGACY_PASSWORD_CHANGE_URL_NAMES = {
    "admin:password_change",
}
PASSWORD_EXPIRY_NOTICE_SESSION_KEY = "account_security_password_expiry_notice"


class SupervisorReadOnlyMiddleware:
    """Fail closed on every admin route except the dedicated read-only views."""

    def __init__(self, get_response):
        self.get_response = get_response

    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        if not is_supervisor(request.user) or not match:
            return None
        is_wagtail_admin = getattr(view_func, "_wagtail_admin_view", False)
        # Resolve URL names rather than trusting a caller-controlled path prefix.
        admin_prefix = reverse("wagtailadmin_home")
        django_admin_prefix = reverse("admin:index")
        protected = is_wagtail_admin or request.path_info.startswith(
            (admin_prefix, django_admin_prefix)
        )
        if not protected:
            return None
        name = match.view_name
        if name == "wagtailadmin_home" and request.method in ("GET", "HEAD"):
            return redirect("content_review_index")
        if name == "wagtailadmin_logout" and request.method in ("GET", "POST"):
            return None
        if request.method in ("GET", "HEAD") and name in {
            "content_review_index",
            "content_review_detail",
            "content_review_preview",
            "wagtailadmin_javascript_catalog",
            "wagtailadmin_sprite",
        }:
            return None
        return HttpResponseForbidden("Supervisor 為唯讀角色，無法執行此操作。")

    def __call__(self, request):
        return self.get_response(request)


def is_passkey_only_user(user):
    if user.has_usable_password():
        return False
    if user.passkey_credentials.filter(revoked_at__isnull=True).exists():
        return True
    if not getattr(settings, "FAST_ID_ENABLED", False):
        return False

    tenant_key = getattr(settings, "FAST_ID_TENANT_KEY", "")
    return (
        bool(tenant_key)
        and FastIdUserLink.objects.filter(
            user=user,
            tenant_key=tenant_key,
            registered_at__isnull=False,
        ).exists()
    )


class PasswordPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if not user.is_authenticated or not (user.is_staff or user.is_superuser):
            return self.get_response(request)

        change_url = reverse("account_security:password_change")
        if request.path_info == change_url:
            return self.get_response(request)

        protected_prefixes = getattr(
            settings,
            "ACCOUNT_SECURITY_PROTECTED_PREFIXES",
            ("/admin/", "/django-admin/"),
        )
        if not request.path_info.startswith(tuple(protected_prefixes)):
            return self.get_response(request)

        if is_passkey_only_user(user):
            return self.get_response(request)

        try:
            view_name = resolve(request.path_info).view_name
        except Resolver404:
            view_name = None

        if view_name in LEGACY_PASSWORD_CHANGE_URL_NAMES:
            return redirect("account_security:password_change")
        if view_name in ALLOWED_URL_NAMES:
            return self.get_response(request)

        state = get_security_state(user)
        if state.must_change_password or password_is_expired(user):
            request.session[RETURN_TO_SESSION_KEY] = request.get_full_path()
            return redirect("account_security:password_change")

        self._add_password_expiry_notice(request, change_url)

        return self.get_response(request)

    def _add_password_expiry_notice(self, request, change_url):
        status = get_password_expiry_status(request.user)
        if status is None or status.warning_level is None:
            return

        marker = f"{status.expires_at.isoformat()}:{status.warning_level}"
        if request.session.get(PASSWORD_EXPIRY_NOTICE_SESSION_KEY) == marker:
            return

        expiry_date = timezone.localtime(status.expires_at).strftime("%Y/%m/%d")
        message = _(
            "Your password will expire on %(date)s. %(days)d days remaining."
        ) % {
            "date": expiry_date,
            "days": status.remaining_days,
        }
        buttons = [messages.button(change_url, _("Change password now"))]
        if status.warning_level == "critical":
            messages.error(request, message, buttons=buttons)
        else:
            messages.warning(request, message, buttons=buttons)

        request.session[PASSWORD_EXPIRY_NOTICE_SESSION_KEY] = marker

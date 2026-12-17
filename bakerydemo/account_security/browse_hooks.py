from django.urls import path, reverse
from django.utils.translation import gettext as _
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from .browse_permissions import browse_model, can_browse, has_editor_access
from .browse_views import browse_detail, browse_index, browse_preview


@hooks.register("register_admin_urls")
def register_browse_urls():
    return [
        path(
            "browse/pages/<int:pk>/preview/",
            browse_preview,
            name="account_security_browse_preview",
        ),
        path("browse/<slug:kind>/", browse_index, name="account_security_browse_index"),
        path(
            "browse/<slug:kind>/<int:pk>/",
            browse_detail,
            name="account_security_browse_detail",
        ),
    ]


def add_browse_menu(request, menu_items, kinds):
    if request.user.is_superuser:
        return
    for order, kind in enumerate(kinds):
        if not can_browse(request.user, kind):
            continue
        model, label, icon = browse_model(kind)[:3]
        if kind not in {
            "pages",
            "documents",
            "images",
            "collections",
        } and request.user.has_perm(
            f"{model._meta.app_label}.change_{model._meta.model_name}"
        ):
            continue
        can_edit = has_editor_access(request.user, kind)
        if can_edit:
            label = _("%(name)s (browse)") % {"name": label}
        else:
            original_name = {
                "pages": "explorer",
                "navigation": "base-sitesettings",
            }.get(kind, kind)
            menu_items[:] = [item for item in menu_items if item.name != original_name]
        menu_items.append(
            MenuItem(
                label,
                reverse("account_security_browse_index", args=[kind]),
                name="browse-" + kind,
                icon_name=icon,
                order=250 + order,
            )
        )


@hooks.register("construct_main_menu")
def browse_main_menu(request, menu_items):
    add_browse_menu(request, menu_items, ["pages", "images", "documents"])


@hooks.register("construct_settings_menu")
def browse_settings_menu(request, menu_items):
    add_browse_menu(
        request,
        menu_items,
        ["users", "groups", "site-content", "navigation", "collections"],
    )

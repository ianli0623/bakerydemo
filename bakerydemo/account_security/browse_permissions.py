"""Read access uses separate view permissions, never editor permissions."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import Http404
from django.utils.translation import gettext_lazy as _
from wagtail.documents import get_document_model
from wagtail.documents.permissions import permission_policy as document_policy
from wagtail.images import get_image_model
from wagtail.images.permissions import permission_policy as image_policy
from wagtail.models import Collection, GroupCollectionPermission, Page
from wagtail.permission_policies.pages import PagePermissionPolicy
from wagtail.permissions import collection_permission_policy

from bakerydemo.base.models import LocalizedSiteContent, SiteSettings

from .report_permissions import report_permissions

BROWSE_LABEL = _("Browse")


def object_browse_permissions():
    user_meta = get_user_model()._meta
    return report_permissions() | Permission.objects.filter(
        Q(
            content_type__app_label=user_meta.app_label,
            content_type__model=user_meta.model_name,
            codename="view_" + user_meta.model_name,
        )
        | Q(
            content_type__app_label="auth",
            content_type__model="group",
            codename="view_group",
        )
        | Q(
            content_type__app_label="base",
            content_type__model="localizedsitecontent",
            codename="view_localizedsitecontent",
        )
        | Q(
            content_type__app_label="base",
            content_type__model="sitesettings",
            codename="view_sitesettings",
        )
    )


def browse_models():
    return {
        "users": (get_user_model(), _("Users"), "user", "email"),
        "groups": (Group, _("Groups"), "group", "name"),
        "site-content": (
            LocalizedSiteContent,
            _("Localized site content"),
            "globe",
            "site_name",
        ),
        "navigation": (
            SiteSettings,
            _("SEMI E187 navigation settings"),
            "site",
            "site__hostname",
        ),
        "pages": (Page, _("Pages"), "folder-open-inverse", "title"),
        "documents": (
            get_document_model(),
            _("Documents"),
            "doc-full-inverse",
            "title",
        ),
        "images": (get_image_model(), _("Images"), "image", "title"),
        "collections": (Collection, _("Collections"), "folder-open-inverse", "name"),
    }


def browse_model(kind):
    try:
        return browse_models()[kind]
    except KeyError:
        raise Http404 from None


def has_editor_access(user, kind, instance=None):
    policies = {
        "pages": PagePermissionPolicy(),
        "documents": document_policy,
        "images": image_policy,
        "collections": collection_permission_policy,
    }
    if kind in policies:
        actions = {"add", "change", "delete", "publish", "lock", "unlock"}
        if instance is not None:
            return policies[kind].user_has_any_permission_for_instance(
                user, actions, instance
            )
        return policies[kind].user_has_any_permission(user, actions)
    model, _, _, _ = browse_model(kind)
    return any(
        user.has_perm(f"{model._meta.app_label}.{action}_{model._meta.model_name}")
        for action in ["add", "change", "delete"]
    )


def collection_browse_grants(user, kind):
    app, model = {
        "documents": ("wagtaildocs", "document"),
        "images": ("wagtailimages", "image"),
        "collections": ("wagtailcore", "collection"),
    }[kind]
    return GroupCollectionPermission.objects.filter(
        group__user=user,
        permission__content_type__app_label=app,
        permission__content_type__model=model,
        permission__codename="view_" + model,
    )


def can_browse(user, kind):
    model, _, _, _ = browse_model(kind)
    if not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    if kind == "pages":
        return PagePermissionPolicy().user_has_permission(user, "view")
    if kind in {"documents", "images", "collections"}:
        return collection_browse_grants(user, kind).exists()
    return user.has_perm(f"{model._meta.app_label}.view_{model._meta.model_name}")


def browse_queryset(user, kind):
    model, _, _, _ = browse_model(kind)
    if not can_browse(user, kind):
        raise PermissionDenied
    queryset = model._default_manager.all()
    if kind == "pages":
        return (
            PagePermissionPolicy()
            .instances_user_has_permission_for(user, "view")
            .exclude(depth=1)
        )
    if kind in {"documents", "images", "collections"} and not user.is_superuser:
        paths = collection_browse_grants(user, kind).values_list(
            "collection__path", flat=True
        )
        scope = Q(pk__in=[])
        for path in paths:
            scope |= Q(path__startswith=path)
        collections = Collection.objects.filter(scope)
        return (
            collections
            if kind == "collections"
            else queryset.filter(collection__in=collections)
        )
    return queryset


def grant_browse_admin_access(group):
    has_view = (
        group.permissions.filter(pk__in=object_browse_permissions()).exists()
        or group.page_permissions.filter(permission__codename="view_page").exists()
        or group.collection_permissions.filter(
            permission__codename__in=["view_document", "view_image", "view_collection"]
        ).exists()
    )
    if has_view:
        group.permissions.add(
            Permission.objects.get(
                content_type__app_label="wagtailadmin", codename="access_admin"
            )
        )

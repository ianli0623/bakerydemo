from dataclasses import dataclass

from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .browse_permissions import browse_model, browse_queryset
from .native_preview import (
    BrowseDocumentsIndexView,
    BrowseImagesIndexView,
    page_editor_preview,
)


@dataclass
class BrowseField:
    label: str
    value: object = ""
    lines: tuple = ()


def display_title(kind, obj):
    if kind == "users":
        return obj.email
    if kind == "site-content":
        return obj.site_name or str(obj)
    if kind == "navigation":
        return str(obj.site)
    return str(obj)


def common_context(kind):
    _, label, icon, _ = browse_model(kind)
    return {
        "kind": kind,
        "header_title": label,
        "page_title": label,
        "header_icon": icon,
        "index_url": reverse("account_security_browse_index", args=[kind]),
    }


@never_cache
@require_safe
def browse_index(request, kind):
    if kind == "documents":
        return BrowseDocumentsIndexView.as_view()(request)
    if kind == "images":
        return BrowseImagesIndexView.as_view()(request)
    _, _, _, search_field = browse_model(kind)
    queryset = browse_queryset(request.user, kind)
    query = request.GET.get("q", "").strip()[:200]
    if query:
        queryset = queryset.filter(**{search_field + "__icontains": query})
    items = Paginator(queryset.order_by("pk"), 25).get_page(request.GET.get("p"))
    rows = [
        {
            "title": display_title(kind, obj),
            "url": reverse("account_security_browse_detail", args=[kind, obj.pk]),
        }
        for obj in items
    ]
    return render(
        request,
        "account_security/browse/index.html",
        {**common_context(kind), "rows": rows, "items": items, "query": query},
    )


def object_fields(kind, obj):
    if kind == "users":
        return [
            BrowseField(_("Email (account ID)"), obj.email),
            BrowseField(_("Alias / display name"), obj.username),
            BrowseField(_("Active"), _("Yes") if obj.is_active else _("No")),
            BrowseField(
                _("Groups"), ", ".join(obj.groups.values_list("name", flat=True))
            ),
        ]
    if kind == "groups":
        return [
            BrowseField(_("Name"), obj.name),
            BrowseField(
                _("Object permissions"),
                lines=tuple(str(item) for item in obj.permissions.all()),
            ),
            BrowseField(
                _("Page permissions"),
                lines=tuple(
                    f"{item.page.title}: {item.permission.name}"
                    for item in obj.page_permissions.select_related(
                        "page", "permission"
                    )
                ),
            ),
            BrowseField(
                _("Collection permissions"),
                lines=tuple(
                    f"{item.collection.name}: {item.permission.name}"
                    for item in obj.collection_permissions.select_related(
                        "collection", "permission"
                    )
                ),
            ),
        ]
    if kind == "pages":
        return [
            BrowseField(_("Title"), obj.title),
            BrowseField(_("Slug"), obj.slug),
            BrowseField(_("Language"), obj.locale),
            BrowseField(_("Live"), _("Yes") if obj.live else _("No")),
        ]
    if kind == "collections":
        return [BrowseField(_("Name"), obj.name)]
    if kind in {"images", "documents"}:
        return [
            BrowseField(_("Title"), obj.title),
            BrowseField(_("Collection"), obj.collection.name),
            BrowseField(_("File"), obj.file.name),
        ]
    if kind == "navigation":
        return [
            BrowseField(_("Site"), obj.site),
            BrowseField(_("Footer logo"), obj.footer_logo),
            BrowseField(_("Primary navigation"), obj.primary_navigation),
        ]
    excluded = {
        "id",
        "translation_key",
        "live_revision",
        "latest_revision",
        "locked_by",
        "locked_at",
    }
    return [
        BrowseField(str(field.verbose_name), getattr(obj, field.name))
        for field in obj._meta.concrete_fields
        if field.name not in excluded
    ]


@never_cache
@require_safe
def browse_detail(request, kind, pk):
    if kind == "pages":
        return page_editor_preview(request, pk)
    obj = get_object_or_404(browse_queryset(request.user, kind), pk=pk)
    if kind == "pages":
        obj = obj.specific.get_latest_revision_as_object()
    elif kind == "site-content":
        obj = obj.get_latest_revision_as_object()
    context = {
        **common_context(kind),
        "object_title": display_title(kind, obj),
        "fields": object_fields(kind, obj),
    }
    if kind == "pages":
        context["body"] = getattr(obj, "body", None)
        if obj.preview_modes:
            context["preview_url"] = reverse(
                "account_security_browse_preview", args=[pk]
            )
    if kind in {"images", "documents"}:
        context["file_url"] = obj.file.url if kind == "images" else obj.url
    return render(request, "account_security/browse/detail.html", context)


@never_cache
@require_safe
def browse_preview(request, pk):
    page = get_object_or_404(
        browse_queryset(request.user, "pages"), pk=pk
    ).specific.get_latest_revision_as_object()
    if not page.preview_modes:
        from django.http import Http404

        raise Http404
    request.is_preview = True
    return page.serve_preview(request, page.default_preview_mode)

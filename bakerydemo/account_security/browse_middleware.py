"""Send native admin read requests to the scoped, read-only screens."""

from django.shortcuts import get_object_or_404, redirect
from wagtail.admin.localization import get_localized_response

from .browse_permissions import (
    browse_model,
    browse_queryset,
    can_browse,
    has_editor_access,
)
from .native_preview import (
    BrowseDocumentsIndexView,
    BrowseImagesIndexView,
    page_editor_preview,
)
from .report_views import REPORT_ROUTES


class BrowseOnlyMiddleware:
    detail_routes = {
        "wagtailadmin_pages:edit": ("pages", "page_id"),
        "wagtailimages:edit": ("images", "image_id"),
        "wagtaildocs:edit": ("documents", "document_id"),
    }
    image_indexes = {"wagtailimages:index", "wagtailimages:index_results"}
    document_indexes = {"wagtaildocs:index", "wagtaildocs:index_results"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        user = request.user
        if not user.is_authenticated or not user.is_active or user.is_superuser:
            return None
        route = request.resolver_match.view_name
        if route in REPORT_ROUTES:
            report_class, results_only = REPORT_ROUTES[route]
            return get_localized_response(
                report_class.as_view(results_only=results_only), request
            )
        if request.method not in {"GET", "HEAD"}:
            return None
        if route in self.document_indexes:
            if not can_browse(user, "documents") or has_editor_access(
                user, "documents"
            ):
                return None
            return get_localized_response(
                BrowseDocumentsIndexView.as_view(
                    results_only=route == "wagtaildocs:index_results"
                ),
                request,
            )
        if route in self.image_indexes:
            if not can_browse(user, "images") or has_editor_access(user, "images"):
                return None
            return BrowseImagesIndexView.as_view(
                results_only=route == "wagtailimages:index_results"
            )(request)
        if route not in self.detail_routes:
            return None
        kind, key = self.detail_routes[route]
        if kind == "documents" and not user.has_perm("wagtailadmin.access_admin"):
            return None
        if not can_browse(user, kind):
            return None
        model = browse_model(kind)[0]
        obj = get_object_or_404(model, pk=view_kwargs[key])
        if has_editor_access(user, kind, obj):
            return None
        get_object_or_404(browse_queryset(user, kind), pk=obj.pk)
        if kind == "pages":
            return page_editor_preview(request, obj.pk)
        return redirect("account_security_browse_detail", kind=kind, pk=obj.pk)

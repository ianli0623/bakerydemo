"""Read-only access using the existing Wagtail editor and media list UI."""

from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from wagtail.admin.telepath import JSContext
from wagtail.admin.ui.components import MediaContainer
from wagtail.admin.utils import set_query_params
from wagtail.documents.views.documents import (
    DocumentsFilterSet,
)
from wagtail.documents.views.documents import (
    IndexView as DocumentsIndexView,
)
from wagtail.images.views.images import ImagesFilterSet
from wagtail.images.views.images import IndexView as ImagesIndexView
from wagtail.models import Collection, ReferenceIndex

from .browse_permissions import browse_queryset, can_browse, collection_browse_grants


@never_cache
@require_safe
def page_editor_preview(request, pk):
    page = get_object_or_404(browse_queryset(request.user, "pages"), pk=pk)
    page = page.specific.get_latest_revision_as_object()
    handler = page.get_edit_handler()
    form = handler.get_form_class()(
        instance=page, parent_page=page.get_parent(), for_user=request.user
    )
    panel = handler.get_bound_panel(instance=page, request=request, form=form)
    js_context = JSContext()
    panel_data = js_context.pack(panel)
    return render(
        request,
        "account_security/browse/page_editor.html",
        {
            "page": page,
            "page_for_status": page,
            "object": page,
            "header_title": page.get_admin_display_title(),
            "header_buttons": [],
            "edit_handler": panel,
            "edit_handler_data": panel_data,
            "form": form,
            "media": MediaContainer([panel, form, js_context]).media,
            "autosave_enabled": False,
            "index_url": reverse("account_security_browse_index", args=["pages"]),
        },
    )


class CollectionBrowsePolicy:
    def __init__(self, kind):
        self.kind = kind

    def collections_user_has_any_permission_for(self, user, actions):
        if user.is_superuser:
            return Collection.objects.all()
        scope = Q(pk__in=[])
        paths = collection_browse_grants(user, self.kind).values_list(
            "collection__path", flat=True
        )
        for path in paths:
            scope |= Q(path__startswith=path)
        return Collection.objects.filter(scope)


class BrowseImagesFilterSet(ImagesFilterSet):
    permission_policy = CollectionBrowsePolicy("images")


class BrowseImagesIndexView(ImagesIndexView):
    http_method_names = ["get", "head", "options"]
    filterset_class = BrowseImagesFilterSet
    template_name = "account_security/browse/images.html"
    results_template_name = "account_security/browse/image_results.html"

    def user_has_any_permission(self, permissions):
        return can_browse(self.request.user, "images")

    def get_base_queryset(self):
        images = (
            browse_queryset(self.request.user, "images")
            .select_related("collection")
            .prefetch_renditions("max-165x165")
        )
        if self.needs_usage_count_subquery:
            images = images.annotate(
                usage_count=ReferenceIndex.usage_count_subquery(self.model)
            )
        return images

    def get_add_url(self):
        return None


class BrowseDocumentsFilterSet(DocumentsFilterSet):
    permission_policy = CollectionBrowsePolicy("documents")


class BrowseDocumentsIndexView(DocumentsIndexView):
    http_method_names = ["get", "head", "options"]
    filterset_class = BrowseDocumentsFilterSet
    template_name = "account_security/browse/documents.html"
    results_template_name = "account_security/browse/document_results.html"

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def user_has_any_permission(self, permissions):
        return self.request.user.has_perm("wagtailadmin.access_admin") and can_browse(
            self.request.user, "documents"
        )

    def get_base_queryset(self):
        documents = browse_queryset(self.request.user, "documents").select_related(
            "collection"
        )
        if self.needs_usage_count_subquery:
            documents = documents.annotate(
                usage_count=ReferenceIndex.usage_count_subquery(self.model)
            )
        return documents

    def get_add_url(self):
        return None

    def get_edit_url(self, instance):
        # Keep native title links; browse-only requests open the read-only detail.
        return set_query_params(
            reverse(self.edit_url_name, args=[instance.pk]),
            {"next": self.get_next_url()},
        )

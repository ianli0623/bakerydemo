"""Preview persisted page revisions without granting editing permissions."""

from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from wagtail.models import Page

from .content_roles import can_review_content


def require_reviewer(request):
    if not can_review_content(request.user):
        raise PermissionDenied


def review_pages():
    return Page.objects.filter(depth__gt=1).select_related(
        "locale", "latest_revision", "live_revision"
    )


@never_cache
@require_GET
def page_index(request):
    require_reviewer(request)
    pages = review_pages().order_by("path")
    query = request.GET.get("q", "").strip()[:200]
    if query:
        pages = pages.filter(
            Q(title__icontains=query)
            | Q(slug__icontains=query)
            | Q(latest_revision__content__title__icontains=query)
        )
    return render(
        request,
        "account_security/content_review/index.html",
        {
            "listing": Paginator(pages, 50).get_page(request.GET.get("p")),
            "query": query,
        },
    )


@never_cache
@require_GET
def page_detail(request, page_id):
    require_reviewer(request)
    page = get_object_or_404(review_pages(), pk=page_id)
    return render(
        request,
        "account_security/content_review/detail.html",
        {
            "review_page": page,
            "draft": page.get_latest_revision_as_object(),
        },
    )


@never_cache
@require_GET
def page_preview(request, page_id, version):
    require_reviewer(request)
    page = get_object_or_404(review_pages(), pk=page_id)
    if version == "draft":
        preview_page = page.get_latest_revision_as_object()
    elif version == "live" and page.live:
        preview_page = (
            page.live_revision.as_object() if page.live_revision_id else page.specific
        )
    else:
        raise Http404
    modes = dict(preview_page.preview_modes)
    if not modes:
        raise Http404
    mode = request.GET.get("mode", preview_page.default_preview_mode)
    if mode not in modes:
        raise Http404
    return preview_page.make_preview_request(request, mode)

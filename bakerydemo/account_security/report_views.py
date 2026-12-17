"""Native Wagtail reports whose read access is independent of editing rights."""

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.db.models import IntegerField, OuterRef, Subquery, Value
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from wagtail.admin.filters import ContentTypeFilter
from wagtail.admin.views.reports.aging_pages import AgingPagesView
from wagtail.admin.views.reports.audit_logging import (
    LogEntriesView,
    SiteHistoryReportFilterSet,
)
from wagtail.log_actions import registry as log_action_registry
from wagtail.models import Page, PageLogEntry

from .report_permissions import can_view_report


def report_log_values(field):
    values = set()
    for model in log_action_registry.get_log_entry_models():
        values.update(model.objects.order_by().values_list(field, flat=True).distinct())
    return values


class ReportHistoryFilterSet(SiteHistoryReportFilterSet):
    object_type = ContentTypeFilter(
        label=_("Type"),
        method="filter_object_type",
        queryset=lambda request: ContentType.objects.filter(
            pk__in=report_log_values("content_type_id")
        ),
    )

    def get_action_choices(self):
        used_actions = report_log_values("action")
        return [
            choice
            for choice in log_action_registry.get_choices()
            if choice[0] in used_actions
        ]

    def get_user_choices(self):
        user_model = get_user_model()
        return user_model.objects.filter(pk__in=report_log_values("user_id")).order_by(
            user_model.USERNAME_FIELD
        )


class ReportAccessMixin:
    http_method_names = ["get", "head", "options"]
    report_permission = None
    any_permission_required = None

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        if not can_view_report(request.user, self.report_permission):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class SiteHistoryBrowseView(ReportAccessMixin, LogEntriesView):
    report_permission = "view_site_history_report"
    filterset_class = ReportHistoryFilterSet

    def get_filtered_queryset(self):
        # The explicit report grant covers report rows, not editing the logged objects.
        # Retain Wagtail's union/pagination/decorating flow across its log models.
        self.log_models = list(log_action_registry.get_log_entry_models())
        queryset = None
        for index, model in enumerate(self.log_models):
            rows = model.objects.values("pk", "timestamp").annotate(
                log_model_index=Value(index, output_field=IntegerField())
            )
            rows = self.filter_queryset(rows).order_by()
            queryset = rows if queryset is None else queryset.union(rows, all=True)
        return queryset.order_by("-timestamp")


class AgingPagesBrowseView(ReportAccessMixin, AgingPagesView):
    report_permission = "view_aging_pages_report"

    def get_queryset(self):
        latest_publishing_log = PageLogEntry.objects.filter(
            page=OuterRef("pk"), action="wagtail.publish"
        )
        return (
            Page.objects.exclude(last_published_at__isnull=True)
            .exclude(depth=1)
            .prefetch_workflow_states()
            .select_related("content_type")
            .annotate_approved_schedule()
            .order_by("last_published_at")
            .annotate(
                last_published_by=Subquery(latest_publishing_log.values("user")[:1])
            )
        )


REPORT_ROUTES = {
    "wagtailadmin_reports:site_history": (SiteHistoryBrowseView, False),
    "wagtailadmin_reports:site_history_results": (SiteHistoryBrowseView, True),
    "wagtailadmin_reports:aging_pages": (AgingPagesBrowseView, False),
    "wagtailadmin_reports:aging_pages_results": (AgingPagesBrowseView, True),
}

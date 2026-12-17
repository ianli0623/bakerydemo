from django.db import transaction
from django.utils.functional import cached_property
from wagtail.contrib.settings.forms import SitePermissionForm
from wagtail.users.forms import BaseGroupPagePermissionFormSet
from wagtail.users.views.groups import CreateView, EditView, GroupViewSet

from .browse_forms import BROWSE_COLLECTION_PANELS, BrowseGroupPagePermissionFormSet
from .browse_permissions import grant_browse_admin_access
from .group_forms import SecureGroupForm


class GroupPermissionsVisibilityMixin:
    @cached_property
    def permission_panel_forms(self):
        # Exclude the hidden form from validation and saving as well as rendering.
        # Otherwise an absent sites field would clear existing site permissions.
        panels = []
        for panel in super().permission_panel_forms:
            if (
                isinstance(panel, SitePermissionForm)
                and panel.settings_model._meta.label_lower == "base.sitesettings"
            ):
                continue
            panel_class = None
            if isinstance(panel, BaseGroupPagePermissionFormSet):
                panel_class = BrowseGroupPagePermissionFormSet
            elif getattr(panel, "default_prefix", None) in BROWSE_COLLECTION_PANELS:
                panel_class = BROWSE_COLLECTION_PANELS[panel.default_prefix]
            if panel_class:
                panel = panel_class(
                    **self.get_permission_panel_form_kwargs(panel_class)
                )
            panels.append(panel)
        return panels

    @transaction.atomic
    def process_form(self):
        response = super().process_form()
        if response.status_code == 302:
            grant_browse_admin_access(self.object)
        return response


class SecureGroupCreateView(GroupPermissionsVisibilityMixin, CreateView):
    pass


class SecureGroupEditView(GroupPermissionsVisibilityMixin, EditView):
    pass


class SecureGroupViewSet(GroupViewSet):
    add_view_class = SecureGroupCreateView
    edit_view_class = SecureGroupEditView

    def get_form_class(self, for_update=False):
        return SecureGroupForm

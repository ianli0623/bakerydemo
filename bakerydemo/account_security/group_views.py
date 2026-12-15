from django.utils.functional import cached_property
from wagtail.contrib.settings.forms import SitePermissionForm
from wagtail.users.views.groups import CreateView, EditView, GroupViewSet

from .group_forms import SecureGroupForm


class GroupPermissionsVisibilityMixin:
    @cached_property
    def permission_panel_forms(self):
        # Exclude the hidden form from validation and saving as well as rendering.
        # Otherwise an absent sites field would clear existing site permissions.
        return [
            panel
            for panel in super().permission_panel_forms
            if not (
                isinstance(panel, SitePermissionForm)
                and panel.settings_model._meta.label_lower == "base.sitesettings"
            )
        ]


class SecureGroupCreateView(GroupPermissionsVisibilityMixin, CreateView):
    pass


class SecureGroupEditView(GroupPermissionsVisibilityMixin, EditView):
    pass


class SecureGroupViewSet(GroupViewSet):
    add_view_class = SecureGroupCreateView
    edit_view_class = SecureGroupEditView

    def get_form_class(self, for_update=False):
        return SecureGroupForm

from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from wagtail.users.views.groups import DeleteView, EditView, GroupViewSet

from .content_roles import CONTENT_ROLES, DEVELOPER
from .group_forms import SecureGroupForm


class ContentRoleEditView(EditView):
    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.name in CONTENT_ROLES:
            return render(
                request,
                "account_security/content_review/role.html",
                {
                    "role": self.object,
                    "is_developer": self.object.name == DEVELOPER,
                },
            )
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if self.get_object().name in CONTENT_ROLES:
            raise PermissionDenied
        return super().post(request, *args, **kwargs)


class ContentRoleDeleteView(DeleteView):
    def get_object(self, queryset=None):
        group = super().get_object(queryset)
        if group.name in CONTENT_ROLES:
            raise PermissionDenied
        return group


class SecureGroupViewSet(GroupViewSet):
    edit_view_class = ContentRoleEditView
    delete_view_class = ContentRoleDeleteView

    def get_form_class(self, for_update=False):
        return SecureGroupForm

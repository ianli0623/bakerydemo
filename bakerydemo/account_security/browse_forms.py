from django import forms
from django.contrib.auth.models import Permission
from django.db.models import Case, When
from wagtail.admin.forms.collections import (
    GroupCollectionManagementPermissionFormSet,
    collection_member_permission_formset_factory,
)
from wagtail.documents.forms import GroupDocumentPermissionFormSet
from wagtail.documents.models import Document
from wagtail.images.forms import GroupImagePermissionFormSet
from wagtail.images.models import Image
from wagtail.models import Collection
from wagtail.users.forms import BaseGroupPagePermissionFormSet, PagePermissionsForm

from .browse_permissions import BROWSE_LABEL

PAGE_BROWSE_TYPES = [
    ("view_page", BROWSE_LABEL, BROWSE_LABEL),
    *BaseGroupPagePermissionFormSet.permission_types,
]


def permissions_in_column_order(queryset, permission_types):
    return queryset.order_by(
        Case(
            *[
                When(codename=codename, then=index)
                for index, (codename, _, _) in enumerate(permission_types)
            ],
            default=len(permission_types),
        ),
        "pk",
    )


class BrowsePagePermissionsForm(PagePermissionsForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["permissions"].queryset |= Permission.objects.filter(
            content_type__app_label="wagtailcore",
            content_type__model="page",
            codename="view_page",
        )
        self.fields["permissions"].queryset = permissions_in_column_order(
            self.fields["permissions"].queryset, PAGE_BROWSE_TYPES
        )


class BrowsePagePermissionFormSet(BaseGroupPagePermissionFormSet):
    permission_types = PAGE_BROWSE_TYPES


BrowseGroupPagePermissionFormSet = forms.formset_factory(
    BrowsePagePermissionsForm,
    formset=BrowsePagePermissionFormSet,
    extra=0,
    can_delete=True,
)


def collection_browse_formset(model, original):
    permission_types = [
        ("view_" + model._meta.model_name, BROWSE_LABEL, BROWSE_LABEL),
        *original.permission_types,
    ]
    formset = collection_member_permission_formset_factory(
        model,
        permission_types,
        original.template,
        default_prefix=original.default_prefix,
    )
    field = formset.form.base_fields["permissions"]
    field.queryset = permissions_in_column_order(field.queryset, permission_types)
    return formset


BROWSE_COLLECTION_PANELS = {
    "document_permissions": collection_browse_formset(
        Document, GroupDocumentPermissionFormSet
    ),
    "image_permissions": collection_browse_formset(Image, GroupImagePermissionFormSet),
    "collection_permissions": collection_browse_formset(
        Collection, GroupCollectionManagementPermissionFormSet
    ),
}

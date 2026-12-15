from django import template
from django.contrib.auth import get_user_model
from django.utils.translation import gettext
from wagtail.users.templatetags.wagtailusers_tags import (
    format_permissions as wagtail_format_permissions,
)

register = template.Library()


@register.inclusion_tag("account_security/groups/object_permissions.html")
def format_group_permissions(permission_bound_field):
    context = wagtail_format_permissions(permission_bound_field)
    user_label = str(get_user_model()._meta.verbose_name)
    context["object_perms"].sort(key=lambda group: str(group["object"]) != user_label)
    for permission_group in context["object_perms"]:
        permission_group["object"] = gettext(str(permission_group["object"]))
    return context

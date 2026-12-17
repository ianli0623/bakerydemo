from django import template
from django.contrib.auth import get_user_model
from django.utils.html import format_html
from django.utils.translation import gettext
from wagtail.users.templatetags.wagtailusers_tags import (
    format_permissions as wagtail_format_permissions,
)

from ..report_permissions import REPORT_LABELS

register = template.Library()


@register.inclusion_tag("account_security/groups/object_permissions.html")
def format_group_permissions(permission_bound_field):
    context = wagtail_format_permissions(permission_bound_field)
    normal_groups = []
    report_groups = {}
    for group in context["object_perms"]:
        if any(
            item["perm"].content_type.app_label == "account_security"
            and item["perm"].content_type.model == "reportaccess"
            for item in group["custom"]
        ):
            for item in group["custom"]:
                code = item["perm"].codename
                if code in REPORT_LABELS:
                    report_groups[code] = {
                        "object": gettext("Reports: %(name)s")
                        % {"name": str(REPORT_LABELS[code])},
                        "custom": [item],
                    }
        else:
            normal_groups.append(group)
    context["object_perms"] = normal_groups + [
        report_groups[code] for code in REPORT_LABELS if code in report_groups
    ]
    user_label = str(get_user_model()._meta.verbose_name)
    context["object_perms"].sort(key=lambda group: str(group["object"]) != user_label)
    for permission_group in context["object_perms"]:
        permission_group["object"] = gettext(str(permission_group["object"]))
        custom = []
        for item in permission_group["custom"]:
            if (
                item["perm"].codename == "view_" + item["perm"].content_type.model
                or item["perm"].codename in report_groups
            ):
                item["attrs"]["data-w-bulk-group-param"] = "view"
                item["label"] = format_html(
                    '<span class="w-sr-only">{}：{}</span>',
                    permission_group["object"],
                    gettext("Browse"),
                )
                permission_group["view"] = item
            else:
                custom.append(item)
        permission_group["custom"] = custom
    context["extra_perms_exist"]["custom"] = any(
        item["custom"] for item in context["object_perms"]
    )
    return context

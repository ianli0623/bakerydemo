from django.utils.html import format_html
from wagtail import hooks
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.userbar import ContentCheckerItem
from wagtail.admin.views.account import (
    AvatarSettingsPanel,
    NameEmailSettingsPanel,
    NotificationsSettingsPanel,
    ThemeSettingsPanel,
)
from wagtail.admin.views.pages.history import PageHistoryView
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet, SnippetViewSetGroup

from bakerydemo.account_security.csp import current_nonce
from bakerydemo.account_security.forms import AccountAliasForm
from bakerydemo.base.admin_history import (
    get_collapsed_page_history_columns,
    get_collapsed_page_history_queryset,
)
from bakerydemo.base.filters import RevisionFilterSetMixin
from bakerydemo.base.forms import (
    HiddenNotificationPreferencesForm,
    ResettableAvatarPreferencesForm,
    SimplifiedThemePreferencesForm,
)
from bakerydemo.base.models import (
    BilingualNews,
    FooterText,
    LocalizedSiteContent,
    Person,
)

# Use the same display alias field on the account page as the user editor.
NameEmailSettingsPanel.form_class = AccountAliasForm
# Ensure the account panel treats the clear checkbox as an explicit reset.
AvatarSettingsPanel.form_class = ResettableAvatarPreferencesForm
# Keep the remaining theme controls while hiding Wagtail-specific shortcuts.
ThemeSettingsPanel.form_class = SimplifiedThemePreferencesForm
# An empty notifications form makes Wagtail omit the panel and its tab.
NotificationsSettingsPanel.form_class = HiddenNotificationPreferencesForm
# Group metadata-only autosave copies with the matching page revision in history.
PageHistoryView.get_queryset = get_collapsed_page_history_queryset
PageHistoryView.columns = property(get_collapsed_page_history_columns)

HIDDEN_MAIN_MENU_ITEMS = {"help"}
HIDDEN_REPORT_MENU_ITEMS = {
    "locked-pages",
    "page-types-usage",
    "search-terms",
    "workflow-tasks",
    "workflows",
}
HIDDEN_SETTINGS_MENU_ITEMS = {
    "generic-settings",
    "locales",
    "promoted-search-results",
    "redirects",
    "sites",
    "styleguide",
    "workflow-tasks",
    "workflows",
}

"""
N.B. To see what icons are available for use in Wagtail menus and StreamField block types,
enable the styleguide in settings:

INSTALLED_APPS = (
   ...
   'wagtail.contrib.styleguide',
   ...
)

or see https://thegrouchy.dev/general/2015/12/06/wagtail-streamfield-icons.html

This demo project also includes the wagtail-font-awesome-svg package, allowing further icons to be
installed as detailed here: https://github.com/allcaps/wagtail-font-awesome-svg#usage
"""


@hooks.register("register_icons")
def register_icons(icons):
    return icons + [
        "wagtailfontawesomesvg/solid/suitcase.svg",
        "wagtailfontawesomesvg/solid/utensils.svg",
    ]


@hooks.register("insert_global_admin_css")
def hide_admin_search():
    return format_html(
        """
        <style nonce="{}" data-hide-admin-search>
            #wagtail-sidebar form[role="search"] {{ display: none; }}
        </style>
        """,
        current_nonce(),
    )


@hooks.register("construct_main_menu")
def hide_unused_main_menu_items(request, menu_items):
    menu_items[:] = [
        item for item in menu_items if item.name not in HIDDEN_MAIN_MENU_ITEMS
    ]


@hooks.register("construct_reports_menu")
def hide_unused_report_menu_items(request, menu_items):
    menu_items[:] = [
        item for item in menu_items if item.name not in HIDDEN_REPORT_MENU_ITEMS
    ]


@hooks.register("construct_settings_menu")
def hide_unused_settings_menu_items(request, menu_items):
    menu_items[:] = [
        item for item in menu_items if item.name not in HIDDEN_SETTINGS_MENU_ITEMS
    ]


@hooks.register("construct_page_action_menu")
def hide_submit_to_moderation(menu_items, request, context):
    menu_items[:] = [item for item in menu_items if item.name != "action-submit"]


class CustomAccessibilityItem(ContentCheckerItem):
    axe_run_only = None


@hooks.register("construct_wagtail_userbar")
def replace_userbar_accessibility_item(request, items, page):
    items[:] = [
        CustomAccessibilityItem() if isinstance(item, ContentCheckerItem) else item
        for item in items
    ]


class PersonFilterSet(RevisionFilterSetMixin, WagtailFilterSet):
    class Meta:
        model = Person
        fields = {
            "job_title": ["icontains"],
            "live": ["exact"],
            "locked": ["exact"],
        }


class PersonViewSet(SnippetViewSet):
    # Instead of decorating the Person model class definition in models.py with
    # @register_snippet - which has Wagtail automatically generate an admin interface for this model - we can also provide our own
    # SnippetViewSet class which allows us to customize the admin interface for this snippet.
    # See the documentation for SnippetViewSet for more details
    # https://docs.wagtail.org/en/stable/reference/viewsets.html#snippetviewset
    model = Person
    menu_label = "People"  # ditch this to use verbose_name_plural from model
    icon = "group"  # change as required
    list_display = ("first_name", "last_name", "job_title", "thumb_image")
    list_export = ("first_name", "last_name", "job_title")
    filterset_class = PersonFilterSet


class FooterTextFilterSet(RevisionFilterSetMixin, WagtailFilterSet):
    class Meta:
        model = FooterText
        fields = {
            "live": ["exact"],
        }


class FooterTextViewSet(SnippetViewSet):
    model = FooterText
    search_fields = ("body",)
    filterset_class = FooterTextFilterSet


class LocalizedSiteContentFilterSet(RevisionFilterSetMixin, WagtailFilterSet):
    class Meta:
        model = LocalizedSiteContent
        fields = {
            "site": ["exact"],
            "locale": ["exact"],
            "live": ["exact"],
        }


class LocalizedSiteContentViewSet(SnippetViewSet):
    model = LocalizedSiteContent
    menu_label = "多語系網站內容"
    icon = "globe"
    list_display = ("site_name", "site", "locale", "live")
    search_fields = ("site_name", "site_tagline", "contact_heading")
    filterset_class = LocalizedSiteContentFilterSet


class BilingualNewsViewSet(SnippetViewSet):
    model = BilingualNews
    menu_label = "最新消息"
    menu_name = "bilingual-news"
    icon = "doc-full"
    list_display = ("title_zh", "title_en", "date", "site", "publication_status")
    list_filter = ("site", "live")
    search_fields = ("title_zh", "title_en", "category_zh", "category_en")
    inspect_view_enabled = True


class SemiSiteContentViewSetGroup(SnippetViewSetGroup):
    menu_label = "SEMI E187 網站設定"
    menu_icon = "globe"
    menu_order = 200
    items = (LocalizedSiteContentViewSet, BilingualNewsViewSet)

    def get_submenu_items(self):
        # Keep editor URLs registered while hiding this sidebar shortcut.
        return [
            item
            for item in super().get_submenu_items()
            if item.name != "bilingual-news"
        ]


register_snippet(SemiSiteContentViewSetGroup)

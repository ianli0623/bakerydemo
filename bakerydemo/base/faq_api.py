"""Expand editor links for the Nuxt-facing FAQ API without global link changes."""

from django.utils.html import format_html
from wagtail.documents.rich_text import DocumentLinkHandler
from wagtail.rich_text import expand_db_html
from wagtail.rich_text.pages import PageLinkHandler
from wagtail.rich_text.rewriters import LinkRewriter


def render_faq_answer(value, context=None):
    request = (context or {}).get("request")

    def page_links(attrs_list):
        # Imported here because public_api imports the block definitions.
        from .public_api import localized_path

        links = []
        for page in PageLinkHandler.get_many(attrs_list):
            href = None
            if page and page.live:
                model = page._meta.model_name
                if model in ("homepage", "standardpage"):
                    href = localized_path(
                        page.locale.language_code,
                        "" if model == "homepage" else page.slug,
                    )
                elif page.url:
                    href = request.build_absolute_uri(page.url) if request else page.url
            links.append(str(format_html('<a href="{}">', href)) if href else "<a>")
        return links

    def document_links(attrs_list):
        links = []
        for document in DocumentLinkHandler.get_many(attrs_list):
            href = document.url if document else None
            if href and request:
                href = request.build_absolute_uri(href)
            links.append(str(format_html('<a href="{}">', href)) if href else "<a>")
        return links

    rewrite_links = LinkRewriter(
        bulk_rules={"page": page_links, "document": document_links}
    )
    return expand_db_html(rewrite_links(value.source))

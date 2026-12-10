"""Public news serialization and conservative reads of the retired homepage cards."""

import hashlib
import json
import re
from collections import Counter
from datetime import date
from urllib.parse import urlsplit

from wagtail.models import Page

from .i18n import translated_page
from .link_validation import HTTP_SCHEMES, validate_external_url


def page_belongs_to_site(page, site):
    return (
        Page.objects.descendant_of(site.root_page, inclusive=True)
        .filter(translation_key=page.translation_key)
        .exists()
    )


def public_page_link(page, site, locale, fragment=""):
    if (
        not page
        or not page.live
        or page.get_view_restrictions().exists()
        or not page_belongs_to_site(page, site)
    ):
        return None
    from .public_api import localized_path

    page = page.specific
    if page._meta.model_name in ("homepage", "standardpage"):
        href = localized_path(
            locale, "" if page._meta.model_name == "homepage" else page.slug
        )
    else:
        return None
    return f"{href}#{fragment}" if href and fragment else href


def legacy_news_entries(site, locale):
    home = translated_page(site.root_page.specific, locale)
    items = []
    for block, raw_block in zip(home.body, home.body.raw_data, strict=True):
        if (
            block.block_type != "card_grid"
            or block.value.get("display_mode") != "news_list"
        ):
            continue
        items.extend(_legacy_card_entries(home, block, raw_block, site, locale))
    return items


def _legacy_card_entries(home, block, raw_block, site, locale):
    items = []
    raw_cards = raw_block["value"]["cards"]
    fallback_occurrences = Counter()
    for index, card in enumerate(block.value["cards"]):
        raw = raw_cards[index]
        source_key = raw.get("id") if raw.get("type") == "item" else None
        if not source_key:
            digest = hashlib.sha256(
                json.dumps(raw, sort_keys=True, default=str).encode()
            ).hexdigest()
            fallback_occurrences[digest] += 1
            source_key = f"{digest}:{fallback_occurrences[digest]}"
        block_key = raw_block.get("id") or "legacy-news-grid"
        source_id = f"{home.pk}:{block_key}:{source_key}"
        title = card["title"].strip()
        prefix = re.match(r"^[\[【]([^\]】]+)[\]】]\s*", title)
        category = (card.get("eyebrow") or "").strip() or (prefix[1] if prefix else "")
        if prefix:
            title = title[prefix.end() :]
        raw_date = (card.get("number") or "").strip()
        try:
            item_date = date.fromisoformat(raw_date).isoformat()
        except ValueError:
            item_date = ""
        value = card.get("link") or {}
        page = value.get("internal_page")
        fragment = (value.get("fragment") or "").strip()
        url = (value.get("external_url") or "").strip()
        href = (
            public_page_link(page, site, locale.language_code, fragment)
            if page
            else None
        )
        if not page and url:
            try:
                href = validate_external_url(url)
                if urlsplit(href).scheme.lower() not in HTTP_SCHEMES:
                    href = None
            except ValueError:
                href = None
        kind = "internal" if page and href else "external" if href else "disabled"
        items.append(
            {
                "id": f"legacy-{home.pk}-{block_key}-{index}",
                "date": item_date,
                "title": title,
                "summary": (card.get("summary") or "").strip(),
                "category": category,
                "link": {
                    "label": title,
                    "kind": kind,
                    "href": href,
                    "new_tab": kind == "external",
                },
                "legacy": {
                    "source_id": source_id,
                    "page_id": page.pk if page else None,
                    "page_key": str(page.translation_key) if page else None,
                    "fragment": fragment,
                    "external_url": url,
                    "raw_date": raw_date,
                    "index": index,
                },
            }
        )
    return items


def serialize_news(news, locale):
    lang = "en" if locale == "en" else "zh"
    title = getattr(news, f"title_{lang}")
    page = getattr(news, f"internal_page_{lang}")
    href = None
    if page and news.page_is_public_for_language(page, locale):
        href = public_page_link(
            page, news.site, locale, getattr(news, f"fragment_{lang}").strip()
        )
    elif not page:
        try:
            url = validate_external_url(getattr(news, f"external_url_{lang}"))
            if urlsplit(url).scheme.lower() in HTTP_SCHEMES:
                href = url
        except ValueError:
            pass
    kind = "internal" if page and href else "external" if href else "disabled"
    return {
        "id": news.pk,
        "date": news.date.isoformat(),
        "title": title,
        "category": getattr(news, f"category_{lang}"),
        "link": {
            "label": title,
            "kind": kind,
            "href": href,
            "new_tab": kind == "external",
        },
    }

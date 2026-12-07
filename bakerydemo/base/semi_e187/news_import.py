"""Preview/import legacy news as drafts; never publish or change its source."""

import hashlib
import json
from collections import defaultdict
from datetime import date

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction

from bakerydemo.base.i18n import TranslationUnavailable, resolve_locale
from bakerydemo.base.models import BilingualNews
from bakerydemo.base.news_content import legacy_news_entries


def matching_key(item):
    legacy = item["legacy"]
    destination = (
        (legacy["page_key"], legacy["fragment"])
        if legacy["page_key"]
        else legacy["external_url"]
    )
    return (
        (item["date"], json.dumps(destination))
        if item["date"] and destination
        else None
    )


def build_news_import_preview(site):
    entries = {}
    for lang, locale in (("zh", "zh-hant"), ("en", "en")):
        try:
            entries[lang] = legacy_news_entries(site, resolve_locale(locale))
        except (ObjectDoesNotExist, TranslationUnavailable):
            entries[lang] = []
    groups = {lang: defaultdict(list) for lang in entries}
    for lang, items in entries.items():
        for item in items:
            groups[lang][matching_key(item)].append(item)
    pairs = []
    paired_ids = set()
    for key, zh in groups["zh"].items():
        en = groups["en"].get(key, [])
        if key and len(zh) == len(en) == 1:
            pairs.append({"zh": zh[0], "en": en[0]})
            paired_ids.update((zh[0]["id"], en[0]["id"]))
    for lang, items in entries.items():
        pairs.extend({lang: item} for item in items if item["id"] not in paired_ids)
    candidates = []
    for pair in pairs:
        values = {"date": next(iter(pair.values()))["date"]}
        missing = []
        for lang in ("zh", "en"):
            item = pair.get(lang)
            legacy = item["legacy"] if item else {}
            values.update(
                {
                    f"title_{lang}": item["title"] if item else "",
                    f"category_{lang}": item["category"] if item else "",
                    f"external_url_{lang}": legacy.get("external_url", ""),
                    f"internal_page_{lang}_id": legacy.get("page_id"),
                    f"fragment_{lang}": legacy.get("fragment", ""),
                }
            )
            if not item:
                missing.append(lang)
        source_ids = sorted(item["legacy"]["source_id"] for item in pair.values())
        identity = json.dumps({"site": site.pk, "sources": source_ids}, sort_keys=True)
        candidates.append(
            {
                "legacy_key": hashlib.sha256(identity.encode()).hexdigest(),
                "source_ids": source_ids,
                "paired": len(pair) == 2,
                "missing_languages": missing,
                "review_reason": "日期及唯一連結目的地相同，請核對雙語文字。"
                if len(pair) == 2
                else "找不到唯一對應消息，請補齊或核對翻譯；未以位置或日期強行配對。",
                "values": values,
            }
        )
    return {
        "site_id": site.pk,
        "candidate_count": len(candidates),
        "paired_count": sum(c["paired"] for c in candidates),
        "needs_review_count": sum(not c["paired"] for c in candidates),
        "candidates": candidates,
    }


@transaction.atomic
def import_news_drafts(site, preview):
    created = 0
    skipped = []
    seen_sources = {
        source
        for sources in BilingualNews.objects.filter(site=site).values_list(
            "legacy_sources", flat=True
        )
        for source in sources
    }
    for candidate in preview["candidates"]:
        if seen_sources.intersection(candidate["source_ids"]):
            skipped.append(
                {
                    "legacy_key": candidate["legacy_key"],
                    "reason": "此來源已建立草稿，保留既有編輯；新的配對或內容差異請人工核對。",
                }
            )
            continue
        values = candidate["values"].copy()
        if not values["date"]:
            skipped.append(
                {
                    "legacy_key": candidate["legacy_key"],
                    "reason": "消息日期無效，請人工建立草稿。",
                }
            )
            continue
        values["date"] = date.fromisoformat(values["date"])
        news, is_new = BilingualNews.objects.get_or_create(
            site=site,
            legacy_key=candidate["legacy_key"],
            defaults={**values, "legacy_sources": candidate["source_ids"]},
        )
        if is_new:
            news.save_revision()
            created += 1
            seen_sources.update(candidate["source_ids"])
    return {"created_drafts": created, "skipped": skipped}

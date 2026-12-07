"""Explicit, repeatable cleanup rules for the retired SEMI E187 content."""

import json
import re
from copy import deepcopy

HOME_TEXT_FIELDS = (
    "hero_badge",
    "hero_text",
    "hero_cta",
    "secondary_hero_cta",
    "secondary_hero_cta_fragment",
    "lead_title",
    "lead_text",
    "featured_section_1_title",
    "featured_section_2_title",
    "featured_section_3_title",
)
HOME_RELATION_FIELDS = (
    "image",
    "hero_cta_link",
    "secondary_hero_cta_link",
    "lead_image",
    "featured_section_1",
    "featured_section_2",
    "featured_section_3",
)
HOME_FIELDS = (*HOME_TEXT_FIELDS, *HOME_RELATION_FIELDS, "search_description")
RETIRED_GUIDE_HEADINGS = {
    "參與體系與指引指南",
    "Scheme Participation and Application Guide",
}


def _normalize_label(label):
    label = re.sub(r"\s*[→↓↑↗↘]+\s*$", "", label.strip())
    return " ".join(label.split()).lower()


RETIRED_LINKS = {
    _normalize_label(label)
    for label in (
        "資安輔導顧問資源",
        "SEMI E187 合規檢核表下載",
        "核心文件下載",
        "申請注意事項",
        "檢測申請表下載",
        "驗證申請表下載",
        "驗證申請書下載",
        "標章可應用方式",
        "標章可使用方式",
        "Cybersecurity Consulting Resources",
        "Download the SEMI E187 Compliance Checklist",
        "Download Core Documents",
        "Application Notes",
        "Download the Testing Application Form",
        "Download the Certification Application Form",
        "Permitted Uses of the Certification Mark",
    )
}


def _body(page):
    value = page.get("body", [])
    return json.loads(value) if isinstance(value, str) else value


def _save_body(page, blocks):
    # Do not reserialize unchanged pages or normalize their block/list IDs.
    if _body(page) != blocks:
        page["body"] = (
            json.dumps(blocks, ensure_ascii=False)
            if isinstance(page.get("body"), str)
            else blocks
        )


def _value(item):
    return item["value"] if item.get("type") == "item" else item


def _clean_process(process):
    process = deepcopy(process)
    for item in process["value"]["steps"]:
        step = _value(item)
        step["resource_links"] = [
            link
            for link in step.get("resource_links", [])
            if _normalize_label(_value(link).get("label", "")) not in RETIRED_LINKS
        ]
    return process


def _semantic(value):
    if isinstance(value, list):
        return [_semantic(item) for item in value]
    if isinstance(value, dict):
        return {
            key: _semantic(item)
            for key, item in value.items()
            if not (key == "id" and "type" in value and "value" in value)
        }
    return value


def _retarget_process_links(value, source_id, target_id):
    if isinstance(value, list):
        for item in value:
            _retarget_process_links(item, source_id, target_id)
    elif isinstance(value, dict):
        if (
            value.get("internal_page") == source_id
            and value.get("fragment") == "vendor-process"
        ):
            value["internal_page"] = target_id
        for item in value.values():
            _retarget_process_links(item, source_id, target_id)


def plan_site_cleanup(original):
    """Return a copy of one language root's pages; never save or mutate input."""
    result = deepcopy(original)
    resources = result["resources"]
    certification = result["certification"]
    resource_body = deepcopy(_body(resources))
    certification_body = deepcopy(_body(certification))
    grid = resource_body[0] if resource_body else {}
    if (
        grid.get("type") != "card_grid"
        or grid["value"].get("layout") != "three"
        or len(grid["value"].get("cards", [])) != 3
    ):
        raise ValueError("導入資源頁簽設定不明確，未清理任何內容。")

    certification_grid = next(
        (b for b in certification_body if b["type"] == "card_grid"), {}
    )
    if (
        certification_grid.get("type") != "card_grid"
        or certification_grid["value"].get("layout") != "three"
        or len(certification_grid["value"].get("cards", [])) != 3
        or certification_grid["value"].get("heading") in RETIRED_GUIDE_HEADINGS
    ):
        raise ValueError("驗證與合規頁簽設定不明確，未清理任何內容。")
    # The vendor panel now embeds the registry and never displays this old CTA.
    _value(certification_grid["value"]["cards"][2])["link"] = {
        "label": "",
        "internal_page": None,
        "external_url": "",
        "fragment": "",
    }

    source = [b for b in certification_body if b["type"] == "process_steps"]
    destination = [b for b in resource_body if b["type"] == "process_steps"]
    if len(source) > 1 or len(destination) > 1:
        raise ValueError("送驗流程不唯一，請先確認後台內容。")
    if source and destination:
        if _semantic(_clean_process(source[0])) != _semantic(
            _clean_process(destination[0])
        ):
            raise ValueError("兩頁的送驗流程不同，未覆寫或刪除任何內容。")
    if source and not destination:
        # Keep document/FAQ order, placing the process before FAQ if present.
        index = next(
            (i for i, b in enumerate(resource_body) if b["type"] == "faq_groups"),
            len(resource_body),
        )
        resource_body.insert(index, _clean_process(source[0]))
    elif destination:
        resource_body = [
            _clean_process(b) if b["type"] == "process_steps" else b
            for b in resource_body
        ]
    if source or destination:
        certification_body = [
            b
            for b in certification_body
            if b["type"] != "process_steps"
            and not (
                b["type"] == "card_grid"
                and b["value"].get("heading") in RETIRED_GUIDE_HEADINGS
            )
        ]

    has_faq = any(b["type"] == "faq_groups" for b in resource_body)
    for index, item in enumerate(grid["value"]["cards"]):
        card = _value(item)
        if card.get("number"):
            card["number"] = ""
        if index == 1 or (index == 2 and has_faq):
            card["link"] = {
                "label": "",
                "internal_page": None,
                "external_url": "",
                "fragment": "",
            }
    _save_body(resources, resource_body)
    _save_body(certification, certification_body)

    source_id = certification.get("pk")
    target_id = resources.get("pk")
    if source_id and target_id and (source or destination):
        for page in result.values():
            body = deepcopy(_body(page))
            _retarget_process_links(body, source_id, target_id)
            _save_body(page, body)

    home = result["home"]
    if not home.get("search_description") and home.get("hero_text"):
        home["search_description"] = home["hero_text"]
    for field in HOME_TEXT_FIELDS:
        if home.get(field):
            home[field] = ""
    for field in HOME_RELATION_FIELDS:
        if home.get(field) is not None:
            home[field] = None
    return result

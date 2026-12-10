"""One-time explicit homepage display settings; never classify content at render time."""

import json
from copy import deepcopy
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from wagtail.models import Site

from bakerydemo.base.models import HomePage, SiteSettings

NEWS_HEADINGS = {"最新消息", "latest news"}
MESSAGE_HEADINGS = NEWS_HEADINGS | {
    "公告資訊",
    "announcements",
    "announcement information",
}


class Command(BaseCommand):
    help = "預覽指定網站首頁的消息列表設定；--apply --backup 路徑 才會備份並套用。"

    def add_arguments(self, parser):
        parser.add_argument("--site-id", type=int, required=True)
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--backup")

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            site = Site.objects.select_related("root_page").get(pk=options["site_id"])
        except Site.DoesNotExist as error:
            raise CommandError("指定網站不存在。") from error
        unified = SiteSettings.objects.filter(
            site=site, unified_news_enabled=True
        ).exists()
        changes = []
        pages = (
            HomePage.objects.select_for_update()
            .filter(translation_key=site.root_page.translation_key)
            .order_by("pk")
        )
        for page in pages:
            original = deepcopy(list(page.body.raw_data))
            updated = deepcopy(original)
            for block in updated:
                if block["type"] != "card_grid":
                    continue
                value = block["value"]
                heading = value.get("heading", "").strip().casefold()
                if "display_mode" in value or heading not in MESSAGE_HEADINGS:
                    continue
                value["display_mode"] = "news_list"
                value["content_source"] = (
                    "site_news" if unified and heading in NEWS_HEADINGS else "local"
                )
            if updated != original:
                if page.has_unpublished_changes:
                    raise CommandError(
                        f"頁面 {page.pk} 有未發布的編輯，未修改任何內容。"
                    )
                changes.append((page, original, updated))
        self.stdout.write(
            f"{'套用' if options['apply'] else '預覽'}：{len(changes)} 個首頁需要設定消息列表。"
        )
        for page, _, updated in changes:
            headings = [
                block["value"]["heading"]
                for block in updated
                if block["type"] == "card_grid"
                and block["value"].get("display_mode") == "news_list"
            ]
            self.stdout.write(
                f"{page.pk} ({page.locale.language_code})：{'、'.join(headings)}"
            )
        if not options["apply"] or not changes:
            return
        if not options["backup"]:
            raise CommandError("套用時必須指定 --backup，先備份原始內容。")
        backup = Path(options["backup"])
        payload = {
            "site_id": site.pk,
            "pages": [
                {
                    "id": page.pk,
                    "body": original,
                    "live_revision_id": page.live_revision_id,
                    "latest_revision_id": page.latest_revision_id,
                }
                for page, original, _ in changes
            ],
        }
        try:
            backup.parent.mkdir(parents=True, exist_ok=True)
            with backup.open("x", encoding="utf-8") as stream:
                json.dump(payload, stream, ensure_ascii=False, indent=2)
        except OSError as error:
            raise CommandError(f"無法建立備份，未修改內容：{error}") from error
        for page, _, updated in changes:
            page.body = updated
            revision = page.save_revision()
            if page.live:
                revision.publish()
        self.stdout.write(
            self.style.SUCCESS("已備份並設定消息列表；原有項目、順序及連結均保留。")
        )

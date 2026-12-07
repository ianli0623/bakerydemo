import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from wagtail.models import Site

from bakerydemo.base.semi_e187.news_import import (
    build_news_import_preview,
    import_news_drafts,
)


class Command(BaseCommand):
    help = "預覽舊首頁消息的雙語對應；--apply 僅建立草稿，不發布、不刪除舊內容、不切換來源。"

    def add_arguments(self, parser):
        parser.add_argument("--site-id", type=int, required=True)
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--output", type=Path)

    def handle(self, *args, **options):
        try:
            site = Site.objects.select_related("root_page").get(pk=options["site_id"])
        except Site.DoesNotExist as error:
            raise CommandError("找不到指定網站。") from error
        preview = build_news_import_preview(site)
        preview["mode"] = "drafts-created" if options["apply"] else "preview-only"
        if options["apply"]:
            preview.update(import_news_drafts(site, preview))
        output = json.dumps(preview, ensure_ascii=False, indent=2)
        if options["output"]:
            options["output"].parent.mkdir(parents=True, exist_ok=True)
            options["output"].write_text(output + "\n", encoding="utf-8")
        self.stdout.write(output)

import json
from copy import deepcopy
from datetime import date
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from bakerydemo.base.models import StandardPage
from bakerydemo.base.semi_e187.resource_guides import GUIDES, guide_value


class Command(BaseCommand):
    help = (
        "預覽導入資源參與指引；--apply --backup 路徑 會備份並發布新增卡片，不覆寫編輯。"
    )

    def add_arguments(self, parser):
        parser.add_argument("--page-id", type=int, action="append", required=True)
        parser.add_argument(
            "--date", help="新增卡片的日期（YYYY-MM-DD）；不會自動填入今天的日期。"
        )
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--backup")

    @transaction.atomic
    def handle(self, *args, **options):
        card_date = None
        if options["date"] is not None:
            try:
                card_date = date.fromisoformat(options["date"])
                if card_date.isoformat() != options["date"]:
                    raise ValueError
            except ValueError as error:
                raise CommandError("--date 必須是有效的 YYYY-MM-DD 日期。") from error
        changes = []
        for page_id in sorted(set(options["page_id"])):
            try:
                page = StandardPage.objects.select_for_update().get(pk=page_id)
            except StandardPage.DoesNotExist as error:
                raise CommandError("指定的 StandardPage 不存在。") from error
            language = page.locale.language_code
            if page.slug != "resources" or language not in GUIDES:
                raise CommandError("僅能指定繁體中文或英文的 resources 頁面。")
            if page.has_unpublished_changes:
                raise CommandError(f"頁面 {page.pk} 有未發布的編輯，未修改任何內容。")
            if page.locked or not page.live or page.get_view_restrictions().exists():
                raise CommandError(f"頁面 {page.pk} 尚未公開或已鎖定，未修改任何內容。")
            original = deepcopy(list(page.body.raw_data))
            block_id = str(
                uuid5(
                    NAMESPACE_URL, f"semi-e187/resources/{page.pk}/participation-guides"
                )
            )
            if any(block.get("id") == block_id for block in original):
                self.stdout.write(f"保留 {language} 既有參與指引：{page.pk}")
                continue
            if card_date is None:
                raise CommandError("新增指引卡片必須指定 --date（YYYY-MM-DD）。")
            value = guide_value(language, page.pk, card_date)
            grid = page.body.stream_block.child_blocks["card_grid"]
            grid.clean(grid.to_python(value))
            updated = deepcopy(original)
            process_index = next(
                (
                    index
                    for index, block in enumerate(updated)
                    if block["type"] == "process_steps"
                ),
                len(updated),
            )
            updated.insert(
                process_index, {"id": block_id, "type": "card_grid", "value": value}
            )
            changes.append((page, original, updated))
            self.stdout.write(
                f"將新增 {language} 參與指引：{page.pk}，3 張卡片，置於送驗流程之前。"
            )

        if not options["apply"] or not changes:
            self.stdout.write(
                f"{'套用' if options['apply'] else '預覽，不寫入'}：{len(changes)} 頁需要新增。"
            )
            return
        if not options["backup"]:
            raise CommandError("套用時必須指定 --backup，先備份原始內容。")
        for page, _, updated in changes:
            page.body = updated
            page.full_clean()
        payload = {
            "pages": [
                {
                    "id": page.pk,
                    "locale": page.locale.language_code,
                    "body": original,
                    "live_revision_id": page.live_revision_id,
                    "latest_revision_id": page.latest_revision_id,
                }
                for page, original, _ in changes
            ]
        }
        backup = Path(options["backup"])
        try:
            backup.parent.mkdir(parents=True, exist_ok=True)
            with backup.open("x", encoding="utf-8") as stream:
                json.dump(payload, stream, ensure_ascii=False, indent=2)
        except OSError as error:
            raise CommandError(f"無法建立備份，未修改內容：{error}") from error
        for page, _, _ in changes:
            page.save_revision().publish()
        self.stdout.write(
            self.style.SUCCESS("已備份並發布參與指引；原內容與歷史修訂保留。")
        )

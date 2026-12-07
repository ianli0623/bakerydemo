from copy import deepcopy

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from bakerydemo.base.models import StandardPage
from bakerydemo.base.semi_e187.resource_faq import FAQ_CONTENT


class Command(BaseCommand):
    help = "為指定導入資源頁新增圖片提供的問答；保留原內容、既有問答及未發布草稿。"

    def add_arguments(self, parser):
        parser.add_argument("--page-id", type=int, required=True)
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--dry-run", action="store_true")
        mode.add_argument("--publish", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            page = StandardPage.objects.select_for_update().get(pk=options["page_id"])
        except StandardPage.DoesNotExist as error:
            raise CommandError("指定的 StandardPage 不存在。") from error
        code = page.locale.language_code
        if page.slug != "resources" or code not in FAQ_CONTENT:
            raise CommandError("僅能指定繁體中文或英文的 resources 頁面。")
        if any(block.block_type == "faq_groups" for block in page.body):
            self.stdout.write(f"保留 {code} 既有問答：{page.pk}")
            return
        if page.has_unpublished_changes:
            raise CommandError("頁面有未發布的編輯，請先在後台確認；未修改任何內容。")
        if not page.live or page.get_view_restrictions().exists():
            raise CommandError("頁面尚未公開，請先確認頁面設定。")
        if options["dry_run"]:
            categories = FAQ_CONTENT[code]["categories"]
            question_count = sum(len(category["items"]) for category in categories)
            self.stdout.write(
                f"將新增 {code} 問答：{page.pk}，{len(categories)} 個分類、"
                f"{question_count} 題，保留既有內容。"
            )
            return
        page.body.append(("faq_groups", deepcopy(FAQ_CONTENT[code])))
        page.save_revision().publish()
        self.stdout.write(self.style.SUCCESS(f"已新增並發布 {code} 問答：{page.pk}"))

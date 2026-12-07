from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from bakerydemo.base.models import StandardPage
from bakerydemo.base.semi_e187.certification_tables import certification_tables


class Command(BaseCommand):
    help = "為指定驗證與合規頁新增機構及實驗室名單表格，保留既有資料與編輯。"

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
        if page.slug != "certification" or code not in ("zh-hant", "en"):
            raise CommandError("僅能指定繁體中文或英文的 certification 頁面。")
        existing = [
            block.value["kind"]
            for block in page.body
            if block.block_type == "organization_table"
        ]
        if len(existing) != len(set(existing)):
            raise CommandError("已有重複類型的表格，請先在後台確認。")
        missing = [
            table
            for table in certification_tables(code)
            if table["kind"] not in existing
        ]
        if not missing:
            self.stdout.write(f"保留 {code} 既有表格：{page.pk}")
            return
        if page.has_unpublished_changes:
            raise CommandError("頁面有未發布編輯，未修改任何內容。")
        if not page.live or page.get_view_restrictions().exists():
            raise CommandError("頁面尚未公開，請先確認頁面設定。")
        if options["dry_run"]:
            self.stdout.write(
                f"將為 {code} 頁面 {page.pk} 新增 {len(missing)} 個表格，保留所有既有內容。"
            )
            return
        for table in missing:
            page.body.append(("organization_table", table))
        page.save_revision().publish()
        self.stdout.write(self.style.SUCCESS(f"已新增並發布 {code} 表格：{page.pk}"))

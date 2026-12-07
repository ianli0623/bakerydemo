from uuid import uuid4

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from wagtail.models import Page

from bakerydemo.base.models import HomePage, StandardPage
from bakerydemo.base.semi_e187.certification_scheme import (
    SCHEME_CONTENT,
    SCHEME_SLUG,
    scheme_body,
)


class Command(BaseCommand):
    help = "新增中英文驗證制度說明頁；保留已存在的頁面與編輯內容。"

    def add_arguments(self, parser):
        parser.add_argument("--home-id", type=int, required=True)
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--dry-run", action="store_true")
        mode.add_argument("--publish", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            home = HomePage.objects.get(pk=options["home_id"])
        except HomePage.DoesNotExist as error:
            raise CommandError("指定的首頁不存在，請確認 --home-id。") from error

        homes = {
            page.locale.language_code: page
            for page in HomePage.objects.filter(
                translation_key=home.translation_key,
                locale__language_code__in=SCHEME_CONTENT,
            ).select_related("locale")
        }
        if set(homes) != set(SCHEME_CONTENT):
            raise CommandError("請先建立繁體中文與英文首頁，才能新增制度說明頁。")

        targets = []
        existing_keys = set()
        for code in SCHEME_CONTENT:
            parent = homes[code]
            if not parent.live or parent.get_view_restrictions().exists():
                raise CommandError(f"{code} 首頁尚未公開，請先確認首頁設定。")
            # get_children() trusts numchild and returns an empty queryset when
            # a legacy import left the counter at zero despite existing pages.
            actual_children = Page.objects.filter(
                path__startswith=parent.path, depth=parent.depth + 1
            ).count()
            if parent.numchild != actual_children:
                raise CommandError(
                    f"{code} 首頁的頁面樹計數異常，請先檢查並修復後再新增。"
                )
            existing = Page.objects.child_of(parent).filter(slug=SCHEME_SLUG).first()
            if existing:
                if not isinstance(existing.specific, StandardPage):
                    raise CommandError(
                        f"{code} 的網址 {SCHEME_SLUG} 已被其他頁面類型使用。"
                    )
                existing_keys.add(existing.translation_key)
            targets.append((code, parent, existing))
        if len(existing_keys) > 1:
            raise CommandError("既有中英文說明頁的翻譯關聯不同，請先在後台確認。")
        translation_key = next(iter(existing_keys), None) or uuid4()

        for code, parent, existing in targets:
            if existing:
                self.stdout.write(f"保留 {code} 既有頁面：{existing.pk}")
                continue
            if options["dry_run"]:
                self.stdout.write(f"將新增 {code}：{parent.pk}/{SCHEME_SLUG}")
                continue
            content = SCHEME_CONTENT[code]
            page = StandardPage(
                title=content["title"],
                slug=SCHEME_SLUG,
                locale=parent.locale,
                translation_key=translation_key,
                section_heading=content["heading"],
                body=[("paragraph_block", scheme_body(code))],
            )
            parent.add_child(instance=page)
            page.save_revision().publish()
            self.stdout.write(self.style.SUCCESS(f"已新增並發布 {code}：{page.pk}"))

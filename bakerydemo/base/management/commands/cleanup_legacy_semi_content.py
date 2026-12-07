import json

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import TextField
from django.db.models.functions import Cast
from wagtail.fields import StreamField
from wagtail.models import Page

from bakerydemo.base.models import HomePage, StandardPage
from bakerydemo.base.semi_e187.legacy_cleanup import HOME_FIELDS, plan_site_cleanup


def serialize_without_content_loss(page):
    # Reading through StreamField already discards unknown block types. Read the
    # stored JSON as text first, including nested fields and carousel content.
    raw_fields = {}
    for field in page._meta.get_fields():
        if isinstance(field, StreamField):
            raw = (
                type(page)
                .objects.filter(pk=page.pk)
                .annotate(cleanup_raw=Cast(field.name, TextField()))
                .values_list("cleanup_raw", flat=True)
                .get()
            )
            raw_fields[field.name] = json.loads(raw) if raw else []
    data = json.loads(page.to_json())
    for name, raw in raw_fields.items():
        serialized = data[name]
        if isinstance(serialized, str):
            serialized = json.loads(serialized)
        if serialized != raw:
            raise CommandError(
                f"頁面 {page.pk}.{name} 無法無損序列化，未修改任何內容。"
            )
    return data


class Command(BaseCommand):
    help = "預覽或清理指定中英文站點的已退役內容，保留目前內容與歷史修訂。"

    def add_arguments(self, parser):
        parser.add_argument("--home-id", type=int, action="append", required=True)
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--dry-run", action="store_true")
        mode.add_argument("--publish", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        changes = []
        for home_id in sorted(set(options["home_id"])):
            try:
                home = HomePage.objects.select_for_update().get(pk=home_id)
            except HomePage.DoesNotExist as error:
                raise CommandError("指定的首頁不存在。") from error
            code = home.locale.language_code
            if code not in {"zh-hant", "en"}:
                raise CommandError("僅支援繁體中文或英文首頁。")
            descendants = list(Page.objects.descendant_of(home).select_for_update())
            for page in [home, *descendants]:
                if not page.live or page.has_unpublished_changes:
                    raise CommandError(
                        f"頁面 {page.pk} 未發布或有草稿，未修改任何內容。"
                    )
            pages = {"home": home}
            for page in StandardPage.objects.filter(
                pk__in=[p.pk for p in descendants]
            ).select_for_update():
                if page.locale_id != home.locale_id or page.slug in pages:
                    raise CommandError("語言或頁面代稱重複，未修改任何內容。")
                pages[page.slug] = page
            if not {"resources", "certification"} <= pages.keys():
                raise CommandError("缺少導入資源或驗證與合規頁面，未修改任何內容。")
            original = {
                slug: serialize_without_content_loss(page)
                for slug, page in pages.items()
            }
            try:
                planned = plan_site_cleanup(original)
            except (KeyError, TypeError, ValueError) as error:
                raise CommandError(f"{code}: {error}") from error
            for slug, page in pages.items():
                fields = ["body", *(HOME_FIELDS if slug == "home" else ())]
                delta = {
                    field: planned[slug][field]
                    for field in fields
                    if original[slug].get(field) != planned[slug].get(field)
                }
                if delta:
                    changes.append((code, page, delta))

        # All roots are planned and checked before publishing the first revision.
        for code, page, delta in changes:
            self.stdout.write(f"{code} {page.pk} {page.slug}: {', '.join(delta)}")
            if options["publish"]:
                for field, value in delta.items():
                    model_field = page._meta.get_field(field)
                    if field == "body" and isinstance(value, str):
                        value = json.loads(value)
                    setattr(page, model_field.attname, value)
                page.full_clean()
                page.save_revision().publish()
        mode = "預覽，不寫入" if options["dry_run"] else "已發布並保留歷史修訂"
        self.stdout.write(self.style.SUCCESS(f"{mode}；需更新 {len(changes)} 頁。"))

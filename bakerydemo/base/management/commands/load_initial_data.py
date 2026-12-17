from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from wagtail.models import Locale, Page, Site

from bakerydemo.base.models import (
    HomePage,
    LocalizedSiteContent,
    SiteSettings,
    StandardPage,
)


class Command(BaseCommand):
    help = "建立空白的 SEMI E187 中英文頁面架構，不載入 Bakery 示範資料。"

    @transaction.atomic
    def handle(self, **options):
        if HomePage.objects.exists():
            self.stdout.write("已有網站首頁，未修改既有內容。")
            return
        root = Page.get_first_root_node()
        welcome = Page.objects.filter(
            title="Welcome to your new Wagtail site!", depth=2
        )
        if Page.objects.filter(depth__gt=1).exclude(pk__in=welcome).exists():
            raise CommandError("已有非預設網站內容，未執行初始化；請使用後台建立首頁。")
        zh, _ = Locale.objects.get_or_create(language_code="zh-hant")
        en, _ = Locale.objects.get_or_create(language_code="en")
        homes = []
        for locale, title, slug in (
            (zh, "SEMI E187 半導體設備資安標準與認驗證制度", "zh-hant"),
            (en, "SEMI E187 Certification Scheme", "en"),
        ):
            home = root.add_child(
                instance=HomePage(
                    title=title,
                    slug=slug,
                    locale=locale,
                    **({"translation_key": homes[0].translation_key} if homes else {}),
                )
            )
            home.save_revision().publish()
            homes.append(home)
        site = Site.objects.filter(is_default_site=True).first()
        if site is None:
            site = Site(hostname="localhost", is_default_site=True)
        site.root_page = homes[0]
        site.site_name = "SEMI E187"
        site.save()
        SiteSettings.objects.get_or_create(site=site)
        for slug, zh_title, en_title in (
            ("about", "認識標準", "About the Standard"),
            ("resources", "導入資源", "Implementation Resources"),
            ("certification", "驗證與合規", "Certification and Compliance"),
            ("ecosystem", "案例與生態", "Case Studies and Ecosystem"),
            ("contact", "聯絡我們", "Contact Us"),
        ):
            page = homes[0].add_child(
                instance=StandardPage(title=zh_title, slug=slug, locale=zh)
            )
            page.save_revision().publish()
            translated = homes[1].add_child(
                instance=StandardPage(
                    title=en_title,
                    slug=slug,
                    locale=en,
                    translation_key=page.translation_key,
                )
            )
            translated.save_revision().publish()
        localized_key = None
        for locale in (zh, en):
            content = LocalizedSiteContent.objects.create(
                site=site,
                locale=locale,
                brand_label="SEMI E187",
                site_name="SEMI E187",
                **({"translation_key": localized_key} if localized_key else {}),
            )
            content.save_revision().publish()
            localized_key = content.translation_key
        welcome.delete()
        self.stdout.write(
            self.style.SUCCESS("已建立中英文空白頁面；未建立範例帳號或載入示範媒體。")
        )

from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from wagtail.models import Locale, Page, Site

from bakerydemo.base.models import HomePage, StandardPage


class CertificationSchemePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        root = Page.get_first_root_node()
        zh, _ = Locale.objects.get_or_create(language_code="zh-hant")
        en, _ = Locale.objects.get_or_create(language_code="en")
        cls.home = HomePage(
            title="首頁", slug="scheme-zh", locale=zh, hero_text="介紹", hero_cta="前往"
        )
        root.add_child(instance=cls.home)
        cls.home.save_revision().publish()
        cls.english_home = HomePage(
            title="Home",
            slug="scheme-en",
            locale=en,
            translation_key=cls.home.translation_key,
            hero_text="Intro",
            hero_cta="Go",
        )
        root.add_child(instance=cls.english_home)
        cls.english_home.save_revision().publish()
        Site.objects.all().delete()
        Site.objects.create(
            hostname="testserver", root_page=cls.home, is_default_site=True
        )

    def run_command(self, mode="--publish"):
        call_command(
            "create_certification_scheme_page",
            "--home-id",
            str(self.home.pk),
            mode,
            stdout=StringIO(),
        )

    def test_dry_run_creates_no_pages_or_revisions(self):
        count = Page.objects.count()
        self.run_command("--dry-run")
        self.assertEqual(Page.objects.count(), count)

    def test_creates_translated_editable_live_pages_readable_from_api(self):
        self.run_command()
        zh = StandardPage.objects.child_of(self.home).get(slug="certification-scheme")
        en = StandardPage.objects.child_of(self.english_home).get(
            slug="certification-scheme"
        )
        self.assertTrue(zh.live)
        self.assertTrue(en.live)
        self.assertEqual(zh.translation_key, en.translation_key)
        self.assertEqual(zh.title, "驗證制度說明")
        self.assertEqual(en.title, "Certification Scheme")
        self.assertEqual(zh.section_heading, "SEMI E187 半導體設備資安標準認驗證制度")
        self.assertEqual(zh.section_kicker, "")
        html = str(zh.body[0].value)
        self.assertEqual(html.count("<p>"), 3)
        self.assertNotIn("<h2>", html)
        self.assertNotIn("資料來源", html)
        response = self.client.get(
            "/api/v2/pages/",
            {
                "type": "base.StandardPage",
                "child_of": self.home.pk,
                "slug": zh.slug,
                "locale": "zh-hant",
                "fields": "*",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["meta"]["total_count"], 1)
        self.assertIn("ISO/IEC 17025", response.json()["items"][0]["body"][0]["value"])

    def test_rerun_preserves_existing_edits_and_drafts(self):
        self.run_command()
        page = StandardPage.objects.child_of(self.home).get(slug="certification-scheme")
        page.title = "編輯者自行調整的標題"
        page.save_revision()
        revisions = page.revisions.count()
        count = Page.objects.count()
        self.run_command()
        self.assertEqual(Page.objects.count(), count)
        self.assertEqual(page.revisions.count(), revisions)
        self.assertEqual(
            page.get_latest_revision_as_object().title, "編輯者自行調整的標題"
        )

    def test_invalid_child_count_is_rejected_before_writing(self):
        existing = StandardPage(
            title="既有內容", slug="existing", locale=self.english_home.locale
        )
        self.english_home.add_child(instance=existing)
        Page.objects.filter(pk=self.english_home.pk).update(numchild=0)
        with self.assertRaisesRegex(CommandError, "頁面樹"):
            self.run_command()
        self.assertFalse(
            StandardPage.objects.filter(slug="certification-scheme").exists()
        )

    def test_wrong_home_id_is_rejected(self):
        with self.assertRaises(CommandError):
            call_command(
                "create_certification_scheme_page",
                "--home-id",
                str(Page.get_first_root_node().pk),
                "--publish",
                stdout=StringIO(),
            )

    def test_missing_english_home_is_rejected_without_partial_creation(self):
        self.english_home.delete()
        with self.assertRaises(CommandError):
            self.run_command()
        self.assertFalse(
            StandardPage.objects.filter(slug="certification-scheme").exists()
        )

    def test_slug_conflict_is_rejected_before_creating_either_language(self):
        conflict = HomePage(
            title="佔用網址",
            slug="certification-scheme",
            locale=self.english_home.locale,
            hero_text="Intro",
            hero_cta="Go",
        )
        self.english_home.add_child(instance=conflict)
        with self.assertRaises(CommandError):
            self.run_command()
        self.assertFalse(
            StandardPage.objects.child_of(self.home)
            .filter(slug="certification-scheme")
            .exists()
        )

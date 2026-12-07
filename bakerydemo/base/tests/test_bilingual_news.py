from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase
from wagtail.admin.panels import get_edit_handler
from wagtail.models import Locale, Page, Site

from bakerydemo.base.models import BilingualNews, HomePage, SiteSettings, StandardPage
from bakerydemo.blog.models import BlogIndexPage


class NewsFixtureMixin:
    @classmethod
    def setUpTestData(cls):
        cls.zh = Locale.objects.get_or_create(language_code="zh-hant")[0]
        cls.en = Locale.objects.get_or_create(language_code="en")[0]
        root = Page.get_first_root_node()
        cls.home = root.add_child(
            instance=HomePage(title="測試首頁", slug="news-home", locale=cls.zh)
        )
        cls.home.save_revision().publish()
        cls.en_home = root.add_child(
            instance=HomePage(
                title="News home",
                slug="news-home-en",
                locale=cls.en,
                translation_key=cls.home.translation_key,
            )
        )
        cls.en_home.save_revision().publish()
        cls.site = Site.objects.get(is_default_site=True)
        cls.site.root_page = cls.home
        cls.site.save()
        cls.news_settings, _ = SiteSettings.objects.get_or_create(site=cls.site)
        cls.other_home = root.add_child(
            instance=HomePage(title="另一站", slug="other-news-home", locale=cls.zh)
        )
        cls.other_home.save_revision().publish()
        cls.other_site = Site.objects.create(
            hostname="other.example.com", root_page=cls.other_home
        )

    def make_news(self, **kwargs):
        values = {
            "site": self.site,
            "date": date(2026, 12, 3),
            "title_zh": "半導體消息",
            "title_en": "Semiconductor news",
            "category_zh": "官方公告",
            "category_en": "Official announcement",
            "external_url_zh": "https://example.com/zh/news",
            "external_url_en": "https://example.com/en/news",
        }
        values.update(kwargs)
        return BilingualNews.objects.create(**values)


class BilingualNewsTests(NewsFixtureMixin, TestCase):
    def test_incomplete_news_can_be_saved_as_draft_but_not_published(self):
        news = self.make_news(title_en="", external_url_en="")
        revision = news.save_revision()
        self.assertFalse(news.live)
        with self.assertRaises(ValidationError) as error:
            revision.publish()
        self.assertIn("title_en", error.exception.message_dict)
        self.assertIn("external_url_en", error.exception.message_dict)
        news.refresh_from_db()
        self.assertFalse(news.live)

    def test_both_languages_publish_and_unpublish_together(self):
        news = self.make_news()
        news.save_revision().publish()
        news.refresh_from_db()
        self.assertTrue(news.live)
        self.assertIsNotNone(news.live_revision_id)
        news.unpublish()
        news.refresh_from_db()
        self.assertFalse(news.live)

    def test_draft_edits_do_not_overwrite_live_fields(self):
        news = self.make_news()
        news.save_revision().publish()
        news.refresh_from_db()
        news.title_zh = "尚未發布的修改"
        news.title_en = ""
        revision = news.save_revision()
        with self.assertRaises(ValidationError):
            revision.publish()
        news.refresh_from_db()
        self.assertEqual(news.title_zh, "半導體消息")
        self.assertEqual(news.title_en, "Semiconductor news")

    def test_publication_validates_the_revision_not_the_database_copy(self):
        news = self.make_news()
        news.save_revision().publish()
        news.refresh_from_db()
        news.category_en = ""
        revision = news.save_revision()
        news.refresh_from_db()
        with self.assertRaises(ValidationError):
            news.publish(revision)

    def test_unsafe_external_links_cannot_be_saved(self):
        news = self.make_news(external_url_en="javascript:alert(1)")
        with self.assertRaises(ValidationError) as error:
            news.full_clean()
        self.assertIn("external_url_en", error.exception.message_dict)

    def test_internal_and_external_destinations_are_mutually_exclusive(self):
        news = self.make_news(internal_page_zh=self.home)
        with self.assertRaises(ValidationError):
            news.full_clean()

    def test_internal_links_must_belong_to_the_site_and_locale(self):
        news = self.make_news(external_url_zh="", internal_page_zh=self.other_home)
        with self.assertRaises(ValidationError):
            news.validate_for_publication()
        news.internal_page_zh = self.en_home
        with self.assertRaises(ValidationError):
            news.validate_for_publication()

    def test_internal_links_cannot_publish_a_draft_or_private_page(self):
        page = self.home.add_child(
            instance=StandardPage(title="未公開", slug="private-news")
        )
        news = self.make_news(external_url_zh="", internal_page_zh=page)
        page.unpublish()
        with self.assertRaises(ValidationError):
            news.validate_for_publication()

    def test_admin_draft_form_accepts_missing_english_but_publish_shows_fields(self):
        form_class = get_edit_handler(BilingualNews).get_form_class()
        values = {
            "site": self.site.pk,
            "date": "2026-12-03",
            "title_zh": "公告",
            "category_zh": "新聞",
            "external_url_zh": "https://example.com/news",
        }
        draft = form_class(data=values)
        self.assertTrue(draft.is_valid(), draft.errors)
        publish = form_class(data={**values, "action-publish": ""})
        self.assertFalse(publish.is_valid())
        self.assertIn("title_en", publish.errors)
        self.assertIn("category_en", publish.errors)
        self.assertIn("external_url_en", publish.errors)

    def test_unified_source_is_an_explicit_site_setting(self):
        self.assertFalse(self.news_settings.unified_news_enabled)

    def test_publication_rejects_page_types_without_a_frontend_route(self):
        page = self.home.add_child(
            instance=BlogIndexPage(title="Blog", slug="legacy-blog", locale=self.zh)
        )
        page.save_revision().publish()
        news = self.make_news(external_url_zh="", internal_page_zh=page)
        with self.assertRaises(ValidationError) as error:
            news.validate_for_publication()
        self.assertIn("internal_page_zh", error.exception.message_dict)

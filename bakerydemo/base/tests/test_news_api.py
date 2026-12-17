from datetime import date

from django.test import TestCase
from wagtail.models import PageViewRestriction

from bakerydemo.base.models import StandardPage
from bakerydemo.base.tests.test_bilingual_news import NewsFixtureMixin


def legacy_block(cards):
    return [
        (
            "card_grid",
            {
                "heading": "最新消息",
                "display_mode": "news_list",
                "layout": "three",
                "cards": cards,
            },
        )
    ]


def legacy_card(title="舊消息", number="2026-12-01", url="https://example.com/old"):
    return {
        "number": number,
        "eyebrow": "新聞",
        "title": title,
        "summary": title,
        "link": {"label": title, "external_url": url},
    }


class NewsApiTests(NewsFixtureMixin, TestCase):
    def test_separate_card_date_is_used_instead_of_the_number(self):
        card = {**legacy_card(number="NEWS-001"), "date": "2026-12-14"}
        self.home.body = legacy_block([card])
        self.home.save_revision().publish()
        item = self.get_news().json()["items"][0]
        self.assertEqual(item["date"], "2026-12-14")

    def enable_unified(self):
        self.news_settings.unified_news_enabled = True
        self.news_settings.save()

    def get_news(self, locale="zh-hant", **query):
        return self.client.get("/api/v2/news/", {"locale": locale, **query})

    def test_legacy_source_preserves_content_with_one_title_and_category(self):
        card = legacy_card()
        card["summary"] = "說明制度發布內容，與標題不同。"
        self.home.body = legacy_block([card])
        self.home.save_revision().publish()
        response = self.get_news()
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["source"], "legacy")
        self.assertEqual(data["items"][0]["title"], "舊消息")
        self.assertEqual(data["items"][0]["summary"], "說明制度發布內容，與標題不同。")

    def test_legacy_summary_uses_the_requested_language(self):
        card = legacy_card(title="English news")
        card["summary"] = "English summary <em>as plain text</em>"
        self.en_home.body = legacy_block([card])
        self.en_home.save_revision().publish()

        item = self.get_news("en").json()["items"][0]

        self.assertEqual(item["summary"], "English summary <em>as plain text</em>")

    def test_blank_legacy_summary_stays_blank(self):
        card = legacy_card()
        card["summary"] = "   "
        self.home.body = legacy_block([card])
        self.home.save_revision().publish()

        self.assertEqual(self.get_news().json()["items"][0]["summary"], "")

    def test_unified_both_languages_have_same_ids_dates_and_order(self):
        self.enable_unified()
        for day in (1, 3, 3):
            self.make_news(date=date(2026, 12, day)).save_revision().publish()
        zh = self.get_news().json()
        en = self.get_news("en").json()
        self.assertEqual([x["id"] for x in zh["items"]], [x["id"] for x in en["items"]])
        self.assertEqual(
            [x["date"] for x in zh["items"]], [x["date"] for x in en["items"]]
        )
        self.assertEqual(en["items"][0]["title"], "Semiconductor news")
        self.assertEqual(zh["source"], "unified")

    def test_drafts_and_other_sites_are_excluded(self):
        self.enable_unified()
        live = self.make_news()
        live.save_revision().publish()
        self.make_news(title_en="")
        self.make_news(site=self.other_site).save_revision().publish()
        data = self.get_news().json()
        self.assertEqual(data["total_count"], 1)
        self.assertEqual(data["items"][0]["id"], live.pk)

    def test_live_revision_is_preserved_while_editing_a_draft(self):
        self.enable_unified()
        news = self.make_news()
        news.save_revision().publish()
        news.refresh_from_db()
        news.title_zh = "不應公開"
        news.save_revision()
        self.assertEqual(self.get_news().json()["items"][0]["title"], "半導體消息")

    def test_empty_unified_source_never_resurrects_legacy_items(self):
        self.home.body = legacy_block([legacy_card()])
        self.home.save_revision().publish()
        self.enable_unified()
        news = self.make_news()
        news.save_revision().publish()
        news.refresh_from_db()
        news.unpublish()
        self.assertEqual(self.get_news().json()["items"], [])
        self.assertEqual(self.get_news("en").json()["total_count"], 0)

    def test_pagination_uses_fifteen_and_clamps_out_of_range(self):
        self.enable_unified()
        for index in range(16):
            self.make_news(title_zh=f"消息{index}").save_revision().publish()
        first = self.get_news().json()
        last = self.get_news(page=999).json()
        self.assertEqual(
            (first["total_count"], first["page_size"], len(first["items"])),
            (16, 15, 15),
        )
        self.assertEqual(
            (last["page"], last["total_pages"], len(last["items"])), (2, 2, 1)
        )
        self.assertEqual(self.get_news(page="wrong").json()["page"], 1)

    def test_private_home_and_unsupported_locale_are_not_exposed(self):
        self.assertEqual(self.get_news("fr").status_code, 400)
        PageViewRestriction.objects.create(page=self.home, restriction_type="login")
        self.assertEqual(self.get_news().status_code, 404)

    def test_get_only(self):
        self.assertEqual(self.client.post("/api/v2/news/").status_code, 405)

    def test_withdrawn_internal_destination_is_not_exposed(self):
        self.enable_unified()
        zh_page = self.home.add_child(
            instance=StandardPage(title="公開頁面", slug="news-target", locale=self.zh)
        )
        zh_page.save_revision().publish()
        en_page = self.en_home.add_child(
            instance=StandardPage(
                title="Public page",
                slug="news-target",
                locale=self.en,
                translation_key=zh_page.translation_key,
            )
        )
        en_page.save_revision().publish()
        news = self.make_news(
            external_url_zh="",
            internal_page_zh=zh_page,
            external_url_en="",
            internal_page_en=en_page,
        )
        news.save_revision().publish()
        # A restriction added after publication must not expose that target URL.
        PageViewRestriction.objects.create(page=en_page, restriction_type="login")
        en_item = self.get_news("en").json()["items"][0]
        self.assertEqual(en_item["link"]["kind"], "disabled")
        self.assertIsNone(en_item["link"]["href"])
        self.assertEqual(self.get_news().json()["items"][0]["id"], en_item["id"])

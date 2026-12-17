import json
from io import StringIO

from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from bakerydemo.base.models import BilingualNews
from bakerydemo.base.tests.test_bilingual_news import NewsFixtureMixin
from bakerydemo.base.tests.test_news_api import legacy_block, legacy_card


class NewsImportTests(NewsFixtureMixin, TestCase):
    def setUp(self):
        self.home.body = legacy_block(
            [
                legacy_card("中文相同消息", url="https://example.com/shared"),
                legacy_card(
                    "中文活動", number="2026-03-23", url="https://example.com/event"
                ),
            ]
        )
        self.home.save_revision().publish()
        self.en_home.body = legacy_block(
            [
                legacy_card("Same news in English", url="https://example.com/shared"),
                legacy_card(
                    "Official announcement",
                    number="2026-03-23",
                    url="https://example.com/announcement",
                ),
            ]
        )
        self.en_home.save_revision().publish()

    def preview(self, *args):
        output = StringIO()
        call_command(
            "import_bilingual_news",
            "--site-id",
            str(self.site.pk),
            *args,
            stdout=output,
        )
        return json.loads(output.getvalue())

    def source_snapshot(self):
        # Compare the stored JSON, not lazy StreamField values that may contain
        # Python dates until the page is reloaded from the database.
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT page_ptr_id, body FROM base_homepage "
                "WHERE page_ptr_id IN (%s, %s) ORDER BY page_ptr_id",
                [self.home.pk, self.en_home.pk],
            )
            bodies = cursor.fetchall()
        revisions = {
            page.pk: list(page.revisions.order_by("pk").values_list("pk", "content"))
            for page in (self.home, self.en_home)
        }
        return bodies, revisions

    def test_preview_is_read_only_and_never_pairs_by_position_or_date_alone(self):
        original = self.source_snapshot()
        result = self.preview()
        self.assertEqual(result["candidate_count"], 3)
        self.assertEqual(result["paired_count"], 1)
        self.assertEqual(result["needs_review_count"], 2)
        self.assertFalse(BilingualNews.objects.exists())
        self.assertEqual(self.source_snapshot(), original)

    def test_apply_only_creates_drafts_and_is_idempotent(self):
        original = self.source_snapshot()
        self.preview("--apply")
        self.preview("--apply")
        self.assertEqual(BilingualNews.objects.count(), 3)
        self.assertFalse(BilingualNews.objects.filter(live=True).exists())
        self.assertEqual(self.source_snapshot(), original)
        self.news_settings.refresh_from_db()
        self.assertFalse(self.news_settings.unified_news_enabled)

    def test_import_reads_legacy_and_explicit_dates_without_rewriting_source(self):
        raw = [
            {
                "type": "card_grid",
                "id": "52b8e9f2-2b50-4ed7-b131-9959c2b5d573",
                "value": {
                    "heading": "最新消息",
                    "display_mode": "news_list",
                    "layout": "three",
                    "cards": [
                        legacy_card("舊格式日期", number="2026/03/23"),
                        {
                            **legacy_card("獨立日期", number="NEWS-002"),
                            "date": "2026-12-14",
                        },
                    ],
                },
            }
        ]
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE base_homepage SET body = %s WHERE page_ptr_id = %s",
                [json.dumps(raw), self.home.pk],
            )
        self.en_home.body = []
        self.en_home.save_revision().publish()
        original = self.source_snapshot()

        self.preview()
        result = self.preview("--apply")

        self.assertEqual(result["created_drafts"], 2)
        self.assertEqual(
            {
                str(value)
                for value in BilingualNews.objects.values_list("date", flat=True)
            },
            {"2026-03-23", "2026-12-14"},
        )
        self.assertEqual(self.source_snapshot(), original)

    def test_duplicate_destinations_are_not_merged_automatically(self):
        self.home.body = legacy_block([legacy_card("一"), legacy_card("二")])
        self.home.save_revision().publish()
        self.en_home.body = legacy_block([legacy_card("One")])
        self.en_home.save_revision().publish()
        result = self.preview()
        self.assertEqual(result["paired_count"], 0)
        self.assertEqual(result["candidate_count"], 3)

    def test_reordering_legacy_cards_does_not_duplicate_imported_drafts(self):
        self.preview("--apply")
        data = list(self.home.body.raw_data)
        data[0]["value"]["cards"].reverse()
        self.home.body = data
        self.home.save_revision().publish()
        self.preview("--apply")
        self.assertEqual(BilingualNews.objects.count(), 3)

    def test_identical_old_format_cards_remain_separate_drafts(self):
        # Write the pre-UUID format without having StreamField upgrade it on save.
        raw = [
            {
                "type": "card_grid",
                "id": "52b8e9f2-2b50-4ed7-b131-9959c2b5d573",
                "value": {
                    "heading": "最新消息",
                    "display_mode": "news_list",
                    "layout": "three",
                    "cards": [legacy_card(), legacy_card()],
                },
            }
        ]
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE base_homepage SET body = %s WHERE page_ptr_id = %s",
                [json.dumps(raw), self.home.pk],
            )
        self.en_home.body = []
        self.en_home.save_revision().publish()
        self.preview("--apply")
        self.assertEqual(BilingualNews.objects.count(), 2)

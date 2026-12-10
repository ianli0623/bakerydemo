import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import RequestFactory, SimpleTestCase, TestCase
from wagtail.models import PageViewRestriction

from bakerydemo.base.blocks import CardGridBlock, StandardPageCardGridBlock
from bakerydemo.base.models import StandardPage
from bakerydemo.base.tests.test_bilingual_news import NewsFixtureMixin
from bakerydemo.base.tests.test_news_api import legacy_block, legacy_card


class LocalMessageSourceTests(SimpleTestCase):
    def test_source_choice_is_hidden_and_defaults_to_local(self):
        for block in (CardGridBlock(), StandardPageCardGridBlock()):
            with self.subTest(block=type(block).__name__):
                source = block.child_blocks["content_source"]
                self.assertEqual(source.get_default(), "local")
                self.assertTrue(source.meta.form_attrs.get("hidden"))
                html = block.render_form_template()
                self.assertNotIn("消息列表內容來源", html)
                self.assertRegex(
                    html,
                    r'<div hidden>\s*<div data-structblock-child="content_source"></div>\s*</div>',
                )
                self.assertIn('data-structblock-child="cards"', html)
                self.assertIn("顯示方式", html)

    def test_existing_website_source_uses_local_cards_in_editor_and_api(self):
        for block in (CardGridBlock(), StandardPageCardGridBlock()):
            with self.subTest(block=type(block).__name__):
                value = block.to_python(
                    {
                        "heading": "最新消息",
                        "display_mode": "news_list",
                        "content_source": "site_news",
                        "cards": [legacy_card("本頁消息")],
                    }
                )
                self.assertEqual(
                    block.get_form_state(value)["content_source"], ["local"]
                )
                result = block.get_api_representation(value)
                self.assertEqual(result["content_source"], "local")
                self.assertEqual(result["cards"][0]["title"], "本頁消息")
                self.assertEqual(value["content_source"], "site_news")

    def test_save_uses_local_source_when_hidden_value_is_missing_or_outdated(self):
        block = CardGridBlock()
        for old_value in (None, "site_news"):
            with self.subTest(old_value=old_value):
                value = block.to_python({"heading": "消息", "cards": [legacy_card()]})
                value["content_source"] = old_value
                self.assertEqual(block.clean(value)["content_source"], "local")


class MessageDisplayTests(NewsFixtureMixin, TestCase):
    def test_local_lists_do_not_reactivate_private_or_unpublished_destinations(self):
        public = self.home.add_child(
            instance=StandardPage(title="公開", slug="public-message", locale=self.zh)
        )
        public.save_revision().publish()
        restricted = self.home.add_child(
            instance=StandardPage(title="受限", slug="private-message", locale=self.zh)
        )
        restricted.save_revision().publish()
        PageViewRestriction.objects.create(page=restricted, restriction_type="login")
        draft = self.home.add_child(
            instance=StandardPage(
                title="草稿", slug="draft-message", locale=self.zh, live=False
            )
        )
        outside = self.other_home.add_child(
            instance=StandardPage(title="另一站", slug="other-message", locale=self.zh)
        )
        outside.save_revision().publish()
        block = CardGridBlock()
        request = RequestFactory().get("/api/v2/pages/")
        for target, expected in (
            (draft, "disabled"),
            (restricted, "disabled"),
            (outside, "disabled"),
            (public, "internal"),
        ):
            with self.subTest(target=target.slug):
                value = block.to_python(
                    {
                        "heading": "消息",
                        "display_mode": "news_list",
                        "cards": [
                            {
                                **legacy_card(),
                                "link": {
                                    "label": "開啟",
                                    "internal_page": target.pk,
                                    "fragment": "details",
                                },
                            }
                        ],
                    }
                )
                link = block.get_api_representation(
                    value, context={"request": request}
                )["cards"][0]["link"]
                self.assertEqual(link["kind"], expected)
                if expected == "disabled":
                    self.assertIsNone(link["href"])
                else:
                    self.assertEqual(link["href"], "/zh-tw/public-message/#details")

    def test_editor_exposes_explicit_display_and_source_choices(self):
        block = CardGridBlock()
        self.assertIn("display_mode", block.child_blocks)
        self.assertEqual(block.child_blocks["display_mode"].get_default(), "cards")
        self.assertEqual(
            list(block.child_blocks["display_mode"].field.choices),
            [("cards", "卡片排列"), ("news_list", "消息列表")],
        )
        self.assertEqual(block.child_blocks["content_source"].get_default(), "local")

    def test_preview_and_apply_preserve_content_and_are_idempotent(self):
        body = legacy_block([legacy_card()])
        body[0][1].pop("display_mode", None)
        body += [("card_grid", {"heading": "公告資訊", "cards": [legacy_card("公告")]})]
        body += [
            ("card_grid", {"heading": "一般卡片", "cards": [legacy_card("一般內容")]})
        ]
        self.home.body = body
        self.home.save_revision().publish()
        self.home.refresh_from_db()
        original = list(self.home.body.raw_data)
        out = StringIO()
        call_command("configure_message_lists", site_id=self.site.pk, stdout=out)
        self.home.refresh_from_db()
        self.assertEqual(list(self.home.body.raw_data), original)
        self.assertIn("預覽", out.getvalue())
        with TemporaryDirectory() as directory:
            backup = Path(directory) / "before.json"
            call_command(
                "configure_message_lists",
                site_id=self.site.pk,
                apply=True,
                backup=str(backup),
                stdout=StringIO(),
            )
            self.home.refresh_from_db()
            migrated = list(self.home.body.raw_data)
            self.assertEqual(migrated[0]["value"]["display_mode"], "news_list")
            self.assertEqual(migrated[1]["value"]["display_mode"], "news_list")
            self.assertNotIn("display_mode", migrated[2]["value"])
            for before, after in zip(original, migrated, strict=True):
                self.assertEqual(before["id"], after["id"])
                self.assertEqual(before["value"]["cards"], after["value"]["cards"])
            saved = json.loads(backup.read_text(encoding="utf-8"))
            self.assertEqual(saved["pages"][0]["body"], original)
            revision = self.home.latest_revision_id
            call_command(
                "configure_message_lists",
                site_id=self.site.pk,
                apply=True,
                backup=str(backup),
                stdout=StringIO(),
            )
            self.home.refresh_from_db()
            self.assertEqual(self.home.latest_revision_id, revision)

    def test_apply_refuses_drafts_and_does_not_publish_or_overwrite_them(self):
        self.home.body = [
            ("card_grid", {"heading": "最新消息", "cards": [legacy_card()]})
        ]
        self.home.save_revision().publish()
        self.home.title = "尚未發布的編輯"
        revision = self.home.save_revision()
        with TemporaryDirectory() as directory:
            with self.assertRaisesMessage(CommandError, "未發布"):
                call_command(
                    "configure_message_lists",
                    site_id=self.site.pk,
                    apply=True,
                    backup=str(Path(directory) / "backup.json"),
                )
        self.home.refresh_from_db()
        self.assertEqual(self.home.latest_revision_id, revision.pk)
        self.assertNotEqual(self.home.title, "尚未發布的編輯")

    def test_explicit_cards_choice_and_other_sites_are_not_changed(self):
        self.home.body = [
            (
                "card_grid",
                {
                    "heading": "最新消息",
                    "display_mode": "cards",
                    "cards": [legacy_card()],
                },
            )
        ]
        self.home.save_revision().publish()
        self.other_home.body = [
            ("card_grid", {"heading": "最新消息", "cards": [legacy_card()]})
        ]
        self.other_home.save_revision().publish()
        call_command("configure_message_lists", site_id=self.site.pk, stdout=StringIO())
        self.home.refresh_from_db()
        self.other_home.refresh_from_db()
        self.assertEqual(self.home.body.raw_data[0]["value"]["display_mode"], "cards")
        self.assertNotIn("display_mode", self.other_home.body.raw_data[0]["value"])

    def test_legacy_api_reads_explicit_lists_without_promoting_the_first_card_grid(
        self,
    ):
        cards = [
            (
                "card_grid",
                {"heading": "一般卡片", "cards": [legacy_card("不應出現在消息")]},
            )
        ]
        messages = legacy_block([legacy_card("列表消息")])
        messages[0][1]["display_mode"] = "news_list"
        self.home.body = cards + messages
        self.home.save_revision().publish()
        items = self.client.get("/api/v2/news/").json()["items"]
        self.assertEqual([item["title"] for item in items], ["列表消息"])

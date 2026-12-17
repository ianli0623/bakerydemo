import json
from copy import deepcopy
from datetime import date
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from bakerydemo.base.blocks import BaseStreamBlock, StandardPageStreamBlock
from bakerydemo.base.models import StandardPage
from bakerydemo.base.tests.test_bilingual_news import NewsFixtureMixin


class ResourceGuidesTests(NewsFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.pages = []
        for home, locale in [(cls.home, cls.zh), (cls.en_home, cls.en)]:
            page = home.add_child(
                instance=StandardPage(
                    title="Resources",
                    slug="resources",
                    locale=locale,
                    body=[
                        ("paragraph_block", "<p>Preserve documents</p>"),
                        (
                            "process_steps",
                            {
                                "heading": "Existing process",
                                "introduction": "",
                                "steps": [
                                    {
                                        "number": "01",
                                        "title": "Prepare",
                                        "summary": "Existing summary",
                                        "checklist": ["Review"],
                                        "resource_links": [],
                                    }
                                ],
                            },
                        ),
                        ("paragraph_block", "<p>Preserve later content</p>"),
                    ],
                )
            )
            page.save_revision().publish()
            cls.pages.append(page)

    def seed(self, **kwargs):
        kwargs.setdefault("date", "2026-12-14")
        page_args = [arg for page in self.pages for arg in ("--page-id", str(page.pk))]
        call_command(
            "seed_resource_guides",
            *page_args,
            stdout=StringIO(),
            **kwargs,
        )

    def test_editor_location_is_explicit_and_standard_page_only(self):
        grid = StandardPageStreamBlock().child_blocks["card_grid"]
        self.assertIn("resource_section", grid.child_blocks)
        self.assertEqual(
            grid.child_blocks["resource_section"].get_default(), "documents"
        )
        self.assertEqual(
            list(grid.child_blocks["resource_section"].field.choices),
            [("documents", "制度文件"), ("technical", "驗證流程與技術指南")],
        )
        self.assertNotIn(
            "resource_section", BaseStreamBlock().child_blocks["card_grid"].child_blocks
        )

    def test_preview_does_not_write_content_or_revisions(self):
        before = [
            (deepcopy(p.body.get_prep_value()), p.revisions.count()) for p in self.pages
        ]
        self.seed()
        for page, (body, count) in zip(self.pages, before, strict=True):
            page.refresh_from_db()
            self.assertEqual(page.body.get_prep_value(), body)
            self.assertEqual(page.revisions.count(), count)

    def test_apply_adds_bilingual_guides_before_process_and_preserves_original_content(
        self,
    ):
        originals = {p.pk: deepcopy(p.body.get_prep_value()) for p in self.pages}
        with TemporaryDirectory() as directory:
            backup = Path(directory) / "before.json"
            self.seed(apply=True, backup=str(backup))
            saved = json.loads(backup.read_text(encoding="utf-8"))
            self.assertEqual(
                {item["id"]: item["body"] for item in saved["pages"]}, originals
            )
            for page, title in zip(
                self.pages,
                ["參與體系與指引指南", "Scheme Participation and Application Guide"],
                strict=True,
            ):
                page.refresh_from_db()
                updated = page.body.get_prep_value()
                self.assertEqual(
                    [b["type"] for b in updated],
                    [
                        "paragraph_block",
                        "card_grid",
                        "process_steps",
                        "paragraph_block",
                    ],
                )
                self.assertEqual([updated[0], *updated[2:]], originals[page.pk])
                guide = page.body[1]
                self.assertEqual(guide.value["heading"], title)
                self.assertEqual(guide.value["resource_section"], "technical")
                self.assertEqual(guide.value["layout"], "three")
                self.assertEqual(
                    [card["date"] for card in guide.value["cards"]],
                    [date(2026, 12, 14)] * 3,
                )
                self.assertEqual(
                    [card["date"] for card in updated[1]["value"]["cards"]],
                    ["2026-12-14"] * 3,
                )
                data = guide.block.get_api_representation(guide.value)
                self.assertEqual(
                    [card["link"] for card in data["cards"][:2]],
                    [None, None],
                )
                self.assertEqual(data["cards"][2]["link"]["kind"], "internal")
                self.assertEqual(
                    guide.value["cards"][2]["link"]["internal_page"].pk, page.pk
                )
                self.assertEqual(
                    guide.value["cards"][2]["link"]["fragment"], "vendor-process"
                )
                self.assertTrue(
                    data["cards"][2]["link"]["href"].endswith("#vendor-process")
                )

    def test_repeat_keeps_editor_changes_and_does_not_create_revisions(self):
        with TemporaryDirectory() as directory:
            self.seed(apply=True, backup=str(Path(directory) / "first.json"))
            page = self.pages[0]
            page.refresh_from_db()
            body = deepcopy(page.body.get_prep_value())
            body[1]["value"]["heading"] = "編輯者修改的指引標題"
            body[1]["value"]["cards"][0]["date"] = "2026-12-15"
            page.body = body
            page.save_revision().publish()
            before = [
                (p.pk, StandardPage.objects.get(pk=p.pk).latest_revision_id)
                for p in self.pages
            ]
            self.seed(
                apply=True, date=None, backup=str(Path(directory) / "not-needed.json")
            )
            page.refresh_from_db()
            self.assertEqual(page.body[1].value["heading"], "編輯者修改的指引標題")
            self.assertEqual(page.body[1].value["cards"][0]["date"], date(2026, 12, 15))
            for page_id, revision_id in before:
                self.assertEqual(
                    StandardPage.objects.get(pk=page_id).latest_revision_id, revision_id
                )
            self.assertFalse((Path(directory) / "not-needed.json").exists())

    def test_new_guides_require_an_explicit_date_without_writing(self):
        before = [
            (deepcopy(p.body.get_prep_value()), p.revisions.count()) for p in self.pages
        ]
        for apply in (False, True):
            with self.subTest(apply=apply), TemporaryDirectory() as directory:
                backup = Path(directory) / "before.json"
                with self.assertRaisesMessage(CommandError, "--date"):
                    self.seed(date=None, apply=apply, backup=str(backup))
                self.assertFalse(backup.exists())
        for page, (body, count) in zip(self.pages, before, strict=True):
            page.refresh_from_db()
            self.assertEqual(page.body.get_prep_value(), body)
            self.assertEqual(page.revisions.count(), count)

    def test_invalid_or_non_iso_date_does_not_write_a_backup_or_pages(self):
        before = [
            (deepcopy(p.body.get_prep_value()), p.revisions.count()) for p in self.pages
        ]
        for invalid_date in ("2026-02-30", "2026/12/14", "20261214", ""):
            with self.subTest(date=invalid_date), TemporaryDirectory() as directory:
                backup = Path(directory) / "before.json"
                with self.assertRaisesMessage(CommandError, "YYYY-MM-DD"):
                    self.seed(date=invalid_date, apply=True, backup=str(backup))
                self.assertFalse(backup.exists())
        for page, (body, count) in zip(self.pages, before, strict=True):
            page.refresh_from_db()
            self.assertEqual(page.body.get_prep_value(), body)
            self.assertEqual(page.revisions.count(), count)

    def test_one_draft_prevents_changes_to_both_languages(self):
        page = self.pages[1]
        page.title = "Unpublished edit"
        revision = page.save_revision()
        original_revision = self.pages[0].latest_revision_id
        with TemporaryDirectory() as directory:
            backup = Path(directory) / "before.json"
            with self.assertRaisesMessage(CommandError, "未發布"):
                self.seed(apply=True, backup=str(backup))
            self.assertFalse(backup.exists())
        self.pages[0].refresh_from_db()
        page.refresh_from_db()
        self.assertEqual(self.pages[0].latest_revision_id, original_revision)
        self.assertEqual(page.latest_revision_id, revision.pk)

    def test_apply_requires_backup_and_refuses_other_pages(self):
        with self.assertRaisesMessage(CommandError, "backup"):
            self.seed(apply=True)
        other = self.home.add_child(
            instance=StandardPage(title="Other", slug="other", locale=self.zh)
        )
        other.save_revision().publish()
        with self.assertRaisesMessage(CommandError, "resources"):
            call_command("seed_resource_guides", page_id=[other.pk], stdout=StringIO())

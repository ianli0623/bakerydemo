from io import StringIO
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import RequestFactory, TestCase, override_settings
from django.utils import translation
from wagtail.blocks import StructBlockValidationError
from wagtail.documents import get_document_model
from wagtail.models import Locale, Page, Site

from bakerydemo.base import blocks
from bakerydemo.base.models import HomePage, StandardPage


class ResourceFaqTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        locale, _ = Locale.objects.get_or_create(language_code="zh-hant")
        home = Page.get_first_root_node().add_child(
            instance=HomePage(
                title="首頁",
                slug="faq-home",
                locale=locale,
                hero_text="介紹",
                hero_cta="前往",
            )
        )
        home.save_revision().publish()
        Site.objects.all().delete()
        Site.objects.create(hostname="testserver", root_page=home, is_default_site=True)
        cls.page = home.add_child(
            instance=StandardPage(
                title="導入資源",
                slug="resources",
                locale=locale,
                body=[("paragraph_block", "<p>保留原文件及內容</p>")],
            )
        )
        cls.page.save_revision().publish()

    def seed(self, mode="--publish", page_id=None):
        call_command(
            "seed_resource_faq",
            "--page-id",
            str(page_id or self.page.pk),
            mode,
            stdout=StringIO(),
        )

    def test_faq_block_is_editable_required_and_serialized(self):
        block = blocks.FaqGroupsBlock()
        raw = {
            "heading": "常見問題",
            "categories": [
                {
                    "title": "綜合問題",
                    "items": [
                        {
                            "question": "適用之設備",
                            "answer": "<ul><li>作業系統與網路</li></ul>",
                            "source": "查核規範 §2.1",
                        }
                    ],
                }
            ],
        }
        value = block.clean(block.to_python(raw))
        data = block.get_api_representation(value)
        self.assertEqual(data["categories"][0]["items"][0]["source"], "查核規範 §2.1")
        self.assertIn(
            "<li>作業系統與網路</li>", data["categories"][0]["items"][0]["answer"]
        )
        self.assertIn("<details", block.render(value))
        raw["categories"][0]["items"][0]["question"] = ""
        with self.assertRaises(StructBlockValidationError):
            block.clean(block.to_python(raw))
        self.assertNotIn("faq_groups", blocks.BaseStreamBlock().child_blocks)
        self.assertIn("faq_groups", self.page.body.stream_block.child_blocks)

    def test_dry_run_leaves_content_and_revision_count_unchanged(self):
        before = self.page.body.get_prep_value()
        revisions = self.page.revisions.count()
        self.seed("--dry-run")
        self.page.refresh_from_db()
        self.assertEqual(self.page.body.get_prep_value(), before)
        self.assertEqual(self.page.revisions.count(), revisions)

    def test_editor_page_links_are_clickable_in_public_api_answers(self):
        block = blocks.FaqItemBlock()
        value = block.to_python(
            {
                "question": "連結測試",
                "source": "",
                "answer": f'<p><a linktype="page" id="{self.page.pk}">前往資源頁</a></p>',
            }
        )
        with translation.override("en"):
            data = block.get_api_representation(value)
        self.assertIn('href="/zh-tw/resources/"', data["answer"])
        self.assertNotIn("linktype", data["answer"])

    def test_document_links_use_the_cms_origin_and_missing_links_keep_the_text(self):
        with (
            TemporaryDirectory() as media_root,
            override_settings(MEDIA_ROOT=media_root),
        ):
            document = get_document_model().objects.create(
                title="說明文件", file=SimpleUploadedFile("faq.txt", b"FAQ")
            )
            block = blocks.FaqItemBlock()
            value = block.to_python(
                {
                    "question": "文件連結",
                    "source": "",
                    "answer": f'<p><a linktype="document" id="{document.pk}">下載</a> '
                    '<a linktype="page" id="999999">已刪除頁面</a> '
                    '<a href="https://example.org/faq">外部連結</a></p>',
                }
            )
            request = RequestFactory().get("/api/v2/pages/", HTTP_HOST="testserver")
            data = block.get_api_representation(value, {"request": request})
            self.assertIn(f'href="http://testserver{document.url}"', data["answer"])
            self.assertIn("<a>已刪除頁面</a>", data["answer"])
            self.assertIn('href="https://example.org/faq"', data["answer"])

    def test_english_target_link_keeps_the_english_frontend_route(self):
        locale, _ = Locale.objects.get_or_create(language_code="en")
        self.page.locale = locale
        self.page.save_revision().publish()
        block = blocks.FaqItemBlock()
        value = block.to_python(
            {
                "question": "Link",
                "source": "",
                "answer": f'<p><a linktype="page" id="{self.page.pk}">Resources</a></p>',
            }
        )
        data = block.get_api_representation(value)
        self.assertIn('href="/en/resources/"', data["answer"])

    def test_seed_publishes_six_questions_with_sources_and_preserves_content(self):
        self.seed()
        self.page.refresh_from_db()
        self.assertEqual(str(self.page.body[0].value), "<p>保留原文件及內容</p>")
        faq = self.page.body[1]
        self.assertEqual(faq.block_type, "faq_groups")
        groups = faq.value["categories"]
        self.assertEqual(
            [g["title"] for g in groups], ["綜合問題", "驗證時程", "制度參與"]
        )
        self.assertEqual([len(g["items"]) for g in groups], [3, 1, 2])
        self.assertEqual(
            [item["question"] for item in groups[2]["items"]],
            ["如何成為驗證機構", "如何成為實驗室"],
        )
        self.assertIn("ISO/IEC 17065", str(groups[2]["items"][0]["answer"]))
        self.assertIn("ISO/IEC 17025", str(groups[2]["items"][1]["answer"]))
        self.assertIn("§1.4.5", groups[0]["items"][2]["source"])
        self.assertIn("Free Demo", groups[1]["items"][0]["question"])
        self.assertTrue(self.page.live)
        response = self.client.get(f"/api/v2/pages/{self.page.pk}/", {"fields": "*"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["body"][1]["value"]["categories"][0]["items"][0][
                "question"
            ],
            "適用之設備",
        )

    def test_rerun_preserves_editor_changes(self):
        self.seed()
        self.page.refresh_from_db()
        self.page.body[1].value["categories"][0]["title"] = "已由編輯者更新"
        self.page.save_revision().publish()
        revisions = self.page.revisions.count()
        self.seed()
        self.page.refresh_from_db()
        self.assertEqual(
            self.page.body[1].value["categories"][0]["title"], "已由編輯者更新"
        )
        self.assertEqual(self.page.revisions.count(), revisions)

    def test_unpublished_edits_are_not_overwritten(self):
        self.page.title = "草稿內容"
        self.page.save_revision()
        revisions = self.page.revisions.count()
        with self.assertRaisesMessage(CommandError, "未發布"):
            self.seed()
        self.assertEqual(self.page.revisions.count(), revisions)
        self.assertEqual(self.page.get_latest_revision_as_object().title, "草稿內容")

    def test_english_uses_corresponding_content(self):
        locale, _ = Locale.objects.get_or_create(language_code="en")
        self.page.locale = locale
        self.page.save_revision().publish()
        self.seed()
        self.page.refresh_from_db()
        groups = self.page.body[-1].value["categories"]
        self.assertEqual(groups[0]["title"], "General Questions")
        self.assertEqual(len(groups[0]["items"]), 3)
        self.assertIn("§2.2", groups[0]["items"][1]["source"])
        self.assertEqual(groups[2]["title"], "Scheme Participation")
        self.assertEqual(len(groups[2]["items"]), 2)

    def test_wrong_target_page_is_rejected(self):
        self.page.slug = "other-page"
        self.page.save()
        with self.assertRaises(CommandError):
            self.seed()

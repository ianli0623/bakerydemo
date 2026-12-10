from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import translation
from django.utils.translation.trans_real import DjangoTranslation
from wagtail.blocks import ListBlock, StructBlock
from wagtail.models import Revision

from bakerydemo.base.blocks import (
    BaseStreamBlock,
    HeroSlideBlock,
    StandardPageStreamBlock,
)

LABELS = {
    "heading_block": "標題區塊",
    "paragraph_block": "段落區塊",
    "image_block": "圖片區塊",
    "block_quote": "引用文字",
    "card_grid": "卡片列表",
    "document_table": "文件表格",
    "process_steps": "流程步驟",
    "case_study": "應用案例",
    "embed_block": "嵌入媒體",
    "faq_groups": "常見問答",
    "organization_table": "驗證機構／實驗室名單表格",
}


def picker_blocks():
    return [
        *StandardPageStreamBlock().child_blocks.items(),
        ("slide", HeroSlideBlock()),
    ]


def walk_fields(block):
    if isinstance(block, StructBlock):
        for child in block.child_blocks.values():
            yield child
            yield from walk_fields(child)
    elif isinstance(block, ListBlock):
        yield block.child_block
        yield from walk_fields(block.child_block)


class BlockPreviewDefinitionTests(SimpleTestCase):
    def test_picker_labels_descriptions_and_nested_fields_are_chinese(self):
        for name, block in StandardPageStreamBlock().child_blocks.items():
            with self.subTest(block=name):
                self.assertEqual(block.label, LABELS[name])
                self.assertRegex(str(block.get_description()), r"[\u4e00-\u9fff]")
                for field in walk_fields(block):
                    self.assertRegex(str(field.label), r"[\u4e00-\u9fff]", field.name)
        self.assertEqual(HeroSlideBlock().label, "輪播圖片")
        self.assertRegex(
            str(BaseStreamBlock().child_blocks["embed_block"].field.help_text),
            r"[\u4e00-\u9fff]",
        )
        self.assertEqual(
            set(BaseStreamBlock().child_blocks),
            set(LABELS) - {"faq_groups", "organization_table"},
        )

    def test_every_picker_block_has_a_local_chinese_preview_without_database_images(
        self,
    ):
        with patch(
            "wagtail.embeds.embeds.get_embed",
            side_effect=AssertionError("No external preview fetch"),
        ):
            for name, block in picker_blocks():
                with self.subTest(block=name):
                    self.assertTrue(block.is_previewable)
                    value = block.get_preview_value()
                    context = block.get_preview_context(
                        value, {"block_def": block, "bound_block": block.bind(value)}
                    )
                    html = render_to_string(
                        block.get_preview_template(value, context), context
                    )
                    self.assertIn('lang="zh-Hant"', html)
                    self.assertIn("block-editor-preview.css", html)
                    self.assertRegex(html, r"[\u4e00-\u9fff]")
                    self.assertNotRegex(html, r'(?:src|href)="https?://')
                    self.assertNotIn("<script", html)
                    self.assertNotIn("Healthy bread", html)

    def test_traditional_chinese_catalog_translates_picker_search(self):
        catalog = DjangoTranslation("zh-hant", domain="djangojs")
        self.assertEqual(catalog.gettext("Search options…"), "搜尋區塊…")
        self.assertEqual(catalog.gettext("Insert a block"), "插入區塊")


class NativeBlockPreviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username="preview-editor",
            email="preview@example.com",
            password="test-only-preview",
        )

    def test_anonymous_preview_still_requires_login(self):
        block = StandardPageStreamBlock().child_blocks["card_grid"]
        response = self.client.get(
            reverse("wagtailadmin_block_preview"), {"id": block.definition_prefix}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])

    def test_native_javascript_catalog_includes_project_picker_translations(self):
        from wagtail.admin.views.i18n import js_catalog

        request = RequestFactory().get("/admin/jsi18n/")
        with translation.override("zh-hant"):
            response = js_catalog(request)
        self.assertContains(response, "Search options")
        self.assertContains(response, r"\u641c\u5c0b\u5340\u584a")

    def test_native_preview_view_renders_every_component_without_creating_revisions(
        self,
    ):
        from wagtail.admin.views.generic.preview import StreamFieldBlockPreview

        before = Revision.objects.count()
        request_factory = RequestFactory()
        for name, block in picker_blocks():
            with self.subTest(block=name):
                request = request_factory.get(
                    reverse("wagtailadmin_block_preview"),
                    {"id": block.definition_prefix},
                )
                request.user = self.user
                with translation.override("zh-hant"):
                    response = StreamFieldBlockPreview.as_view()(request)
                    response.render()
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "block-editor-preview.css")
                self.assertRegex(response.content.decode(), r"<main\b")
        self.assertEqual(Revision.objects.count(), before)

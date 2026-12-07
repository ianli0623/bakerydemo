from io import BytesIO
from tempfile import TemporaryDirectory

from django.core.files.images import ImageFile
from django.test import SimpleTestCase, TestCase, override_settings
from PIL import Image as PILImage
from wagtail.blocks import StructBlockValidationError
from wagtail.images import get_image_model
from wagtail.models import Page, Site

from bakerydemo.base import blocks
from bakerydemo.base.models import HomePage


class HomeCarouselDefinitionTests(SimpleTestCase):
    def test_homepage_exposes_a_dedicated_ordered_carousel(self):
        self.assertIn("hero_slides", {field.name for field in HomePage._meta.fields})
        self.assertIn("hero_slides", {field.name for field in HomePage.api_fields})
        field = HomePage._meta.get_field("hero_slides")
        self.assertTrue(field.blank)
        self.assertEqual(list(field.stream_block.child_blocks), ["slide"])

    def test_each_slide_requires_an_image_and_alternative_text(self):
        slide_type = getattr(blocks, "HeroSlideBlock", None)
        self.assertIsNotNone(slide_type)
        block = slide_type()
        self.assertTrue(block.child_blocks["image"].required)
        self.assertTrue(block.child_blocks["alt_text"].required)


class HomeCarouselPublishingTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.media = TemporaryDirectory()
        cls.addClassCleanup(cls.media.cleanup)
        cls.media_override = override_settings(MEDIA_ROOT=cls.media.name)
        cls.media_override.enable()
        cls.addClassCleanup(cls.media_override.disable)

    def setUp(self):
        self.home = HomePage(
            title="Home", slug="carousel", hero_text="Intro", hero_cta="Explore"
        )
        Page.get_first_root_node().add_child(instance=self.home)
        Site.objects.all().delete()
        Site.objects.create(
            hostname="testserver", root_page=self.home, is_default_site=True
        )
        self.images = []
        for index in range(2):
            buffer = BytesIO()
            PILImage.new("RGB", (600, 200), "#1f323d").save(buffer, "PNG")
            self.images.append(
                get_image_model().objects.create(
                    title=f"Banner {index}",
                    file=ImageFile(
                        BytesIO(buffer.getvalue()), name=f"banner-{index}.png"
                    ),
                )
            )

    def publish(self, images):
        self.home.hero_slides = [
            ("slide", {"image": image, "alt_text": image.title}) for image in images
        ]
        self.home.save_revision().publish()

    def slides(self):
        response = self.client.get(
            f"/api/v2/pages/{self.home.pk}/", {"fields": "hero_slides"}
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["hero_slides"]

    def test_api_preserves_image_proportions_alternative_text_and_order(self):
        self.publish(self.images)
        slides = self.slides()
        self.assertEqual(
            [slide["value"]["alt_text"] for slide in slides], ["Banner 0", "Banner 1"]
        )
        self.assertEqual(
            [slide["value"]["image"]["id"] for slide in slides],
            [image.pk for image in self.images],
        )
        for slide in slides:
            rendition = slide["value"]["image"]["meta"]["rendition"]
            self.assertTrue(rendition["url"].startswith("/media/"))
            self.assertEqual(rendition["width"] / rendition["height"], 3)

    def test_reordering_and_replacement_are_visible_only_after_publication(self):
        self.publish(self.images)
        self.home.hero_slides = [
            ("slide", {"image": self.images[1], "alt_text": "Updated banner"})
        ]
        revision = self.home.save_revision()
        self.assertEqual(len(self.slides()), 2)
        revision.publish()
        self.assertEqual(
            [slide["value"]["alt_text"] for slide in self.slides()], ["Updated banner"]
        )
        self.publish(list(reversed(self.images)))
        self.assertEqual(
            [slide["value"]["image"]["id"] for slide in self.slides()],
            [image.pk for image in reversed(self.images)],
        )

    def test_carousel_renditions_fit_both_limits_without_enlarging_small_images(self):
        block = blocks.HeroSlideBlock()
        for index, (original, expected) in enumerate(
            [
                ((4200, 1498), (2100, 749)),
                ((2100, 1400), (1123, 749)),
                ((800, 1600), (374, 749)),
                ((600, 200), (600, 200)),
            ]
        ):
            with self.subTest(original=original):
                buffer = BytesIO()
                PILImage.new("RGB", original, "#1f323d").save(buffer, "PNG")
                image = get_image_model().objects.create(
                    title=f"Size {index}",
                    file=ImageFile(
                        BytesIO(buffer.getvalue()), name=f"size-{index}.png"
                    ),
                )
                original_name = image.file.name
                result = block.get_api_representation(
                    {"image": image, "alt_text": "完整圖片內容"}
                )
                rendition = result["image"]["meta"]["rendition"]
                self.assertEqual((rendition["width"], rendition["height"]), expected)
                self.assertEqual(result["alt_text"], "完整圖片內容")
                image.refresh_from_db()
                self.assertEqual((image.width, image.height), original)
                self.assertEqual(image.file.name, original_name)

    def test_missing_image_and_empty_list_do_not_break_the_api(self):
        self.publish(self.images[:1])
        self.images[0].delete()
        self.assertIsNone(self.slides()[0]["value"]["image"])
        self.publish([])
        self.assertEqual(self.slides(), [])

    def test_empty_alternative_text_is_rejected_by_the_editor(self):
        block = blocks.HeroSlideBlock()
        with self.assertRaises(StructBlockValidationError) as raised:
            block.clean({"image": self.images[0], "alt_text": "   "})
        self.assertIn("alt_text", raised.exception.block_errors)

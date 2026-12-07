from io import StringIO
from types import SimpleNamespace

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase
from wagtail.blocks import StructBlockValidationError
from wagtail.models import Locale, Page, Site

from bakerydemo.base import blocks
from bakerydemo.base.models import HomePage, StandardPage
from bakerydemo.base.semi_e187.certification_tables import certification_tables


class OrganizationTablePreviewTests(SimpleTestCase):
    def test_english_preview_has_matching_headers_empty_text_and_taf_links(self):
        block = blocks.OrganizationTableBlock()
        context = {"page": SimpleNamespace(locale=SimpleNamespace(language_code="en"))}
        bodies, labs = certification_tables("en")
        body_html = block.render(block.to_python(bodies), context=context)
        self.assertIn("Certification Body Name", body_html)
        self.assertIn("No entries have been announced yet.", body_html)
        lab_html = block.render(block.to_python(labs), context=context)
        self.assertIn("Laboratory Name", lab_html)
        self.assertIn('href="https://accreditation.taftw.org.tw/', lab_html)


class CertificationTableTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        locale, _ = Locale.objects.get_or_create(language_code="zh-hant")
        home = Page.get_first_root_node().add_child(
            instance=HomePage(
                title="首頁",
                slug="table-home",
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
                title="驗證與合規",
                slug="certification",
                locale=locale,
                body=[("paragraph_block", "<p>保留制度說明與流程</p>")],
            )
        )
        cls.page.save_revision().publish()

    def seed(self, mode="--publish"):
        call_command(
            "seed_certification_tables",
            "--page-id",
            str(self.page.pk),
            mode,
            stdout=StringIO(),
        )

    def test_empty_certification_body_table_is_valid_and_standard_page_only(self):
        block = blocks.OrganizationTableBlock()
        value = block.clean(
            block.to_python(
                {
                    "kind": "bodies",
                    "heading": "合格驗證機構",
                    "anchor_id": "qualified-bodies",
                    "rows": [],
                }
            )
        )
        self.assertEqual(len(value["rows"]), 0)
        self.assertIn("驗證機構名稱", block.render(value))
        self.assertNotIn("organization_table", blocks.BaseStreamBlock().child_blocks)
        self.assertIn("organization_table", self.page.body.stream_block.child_blocks)

    def test_invalid_period_or_non_http_accreditation_link_is_rejected(self):
        block = blocks.OrganizationRowBlock()
        raw = {
            "accreditation_number": "4413",
            "accreditation_url": "javascript:alert(1)",
            "organization": "機構",
            "unit_name": "實驗室",
            "valid_from": "2026-02-11",
            "valid_until": "2029-02-10",
            "contact": "聯絡人",
            "phones": ["03-5919146"],
            "email": "bensonchou@itri.org.tw",
        }
        with self.assertRaises(StructBlockValidationError):
            block.clean(block.to_python(raw))
        raw["accreditation_url"] = "https://example.org/4413"
        raw["valid_until"] = "2025-02-10"
        with self.assertRaises(StructBlockValidationError):
            block.clean(block.to_python(raw))

    def test_dry_run_does_not_change_data_or_revisions(self):
        before = self.page.body.get_prep_value()
        revisions = self.page.revisions.count()
        self.seed("--dry-run")
        self.page.refresh_from_db()
        self.assertEqual(self.page.body.get_prep_value(), before)
        self.assertEqual(self.page.revisions.count(), revisions)

    def test_seed_preserves_content_and_exposes_empty_bodies_and_two_labs_in_api(self):
        self.seed()
        self.page.refresh_from_db()
        self.assertEqual(str(self.page.body[0].value), "<p>保留制度說明與流程</p>")
        bodies, labs = self.page.body[1:]
        self.assertEqual(bodies.value["kind"], "bodies")
        self.assertEqual(len(bodies.value["rows"]), 0)
        self.assertEqual(
            [r["accreditation_number"] for r in labs.value["rows"]], ["4413", "3467"]
        )
        self.assertEqual(
            list(labs.value["rows"][1]["phones"]), ["02-6607-3297", "02-6607-3298"]
        )
        response = self.client.get(f"/api/v2/pages/{self.page.pk}/", {"fields": "*"})
        self.assertEqual(response.status_code, 200)
        data = response.json()["body"]
        self.assertEqual(data[1]["value"]["rows"], [])
        self.assertEqual(data[2]["value"]["rows"][0]["valid_from"], "2026-02-11")
        self.assertEqual(data[2]["value"]["rows"][0]["email"], "bensonchou@itri.org.tw")

    def test_rerun_preserves_existing_table_edits(self):
        self.seed()
        self.page.refresh_from_db()
        self.page.body[-1].value["rows"][0]["organization"] = "編輯者修改的機構"
        self.page.save_revision().publish()
        revisions = self.page.revisions.count()
        self.seed()
        self.page.refresh_from_db()
        self.assertEqual(self.page.revisions.count(), revisions)
        self.assertEqual(
            self.page.body[-1].value["rows"][0]["organization"], "編輯者修改的機構"
        )

    def test_draft_is_preserved(self):
        self.page.title = "未發布編輯"
        self.page.save_revision()
        with self.assertRaisesMessage(CommandError, "未發布"):
            self.seed()
        self.assertEqual(self.page.get_latest_revision_as_object().title, "未發布編輯")

    def test_english_uses_the_official_corresponding_names(self):
        locale, _ = Locale.objects.get_or_create(language_code="en")
        self.page.locale = locale
        self.page.save_revision().publish()
        self.seed()
        self.page.refresh_from_db()
        self.assertEqual(
            self.page.body[-1].value["heading"], "Approved Testing Laboratories"
        )
        self.assertEqual(self.page.body[-1].value["rows"][1]["contact"], "Alicia Lai")

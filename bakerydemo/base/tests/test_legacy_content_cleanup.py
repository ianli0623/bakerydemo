import json
from copy import deepcopy
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import SimpleTestCase, TestCase
from wagtail.admin.panels import ObjectList
from wagtail.models import Page, Revision

from bakerydemo.base.models import HomePage, StandardPage
from bakerydemo.base.semi_e187.legacy_cleanup import plan_site_cleanup


def link(label):
    return {"label": label, "internal_page": None, "external_url": "", "fragment": ""}


def grid(identity, heading="Lists"):
    return {
        "id": identity,
        "type": "card_grid",
        "value": {
            "heading": heading,
            "eyebrow": "",
            "introduction": "",
            "layout": "three",
            "cards": [
                {
                    "id": f"{identity}-{i}",
                    "type": "item",
                    "value": {
                        "title": f"Tab {i}",
                        "summary": "Keep summary",
                        "number": f"0{i + 1}",
                        "eyebrow": "",
                        "link": link(f"Link {i}"),
                    },
                }
                for i in range(3)
            ],
        },
    }


def site_data():
    process = {
        "id": "process",
        "type": "process_steps",
        "value": {
            "heading": "Vendor process",
            "introduction": "Keep process",
            "steps": [
                {
                    "id": "step",
                    "type": "item",
                    "value": {
                        "number": "01",
                        "title": "Keep step",
                        "summary": "Keep summary",
                        "checklist": [
                            {"id": "check", "type": "item", "value": "Keep check"}
                        ],
                        "resource_links": [
                            {
                                "id": "retired",
                                "type": "item",
                                "value": link("核心文件下載"),
                            },
                            {
                                "id": "keep",
                                "type": "item",
                                "value": link("實驗室聯絡資訊 →"),
                            },
                        ],
                    },
                },
            ],
        },
    }
    return {
        "home": {
            "hero_text": "Old introduction",
            "hero_cta": "Old CTA",
            "hero_badge": "Old badge",
            "search_description": "Edited SEO",
            "body": [],
        },
        "resources": {
            "body": [
                grid("resources"),
                {
                    "id": "faq",
                    "type": "faq_groups",
                    "value": {"heading": "FAQ", "categories": []},
                },
            ]
        },
        "certification": {
            "body": [
                grid("certification"),
                grid("retired", "Scheme Participation and Application Guide"),
                process,
            ]
        },
        "ecosystem": {
            "body": [
                {
                    "id": "current",
                    "type": "paragraph_block",
                    "value": "<p>Keep new content</p>",
                }
            ]
        },
    }


class LegacyCleanupRulesTests(SimpleTestCase):
    def test_moves_only_active_process_and_removes_retired_content_without_mutation(
        self,
    ):
        original = site_data()
        untouched = deepcopy(original)
        result = plan_site_cleanup(original)
        self.assertEqual(original, untouched)
        self.assertEqual(result["home"]["hero_text"], "")
        self.assertEqual(result["home"]["search_description"], "Edited SEO")
        self.assertEqual(result["ecosystem"], original["ecosystem"])
        self.assertEqual(
            result["certification"]["body"][0]["value"]["cards"][2]["value"]["link"][
                "label"
            ],
            "",
        )
        self.assertEqual(
            [b["id"] for b in result["certification"]["body"]], ["certification"]
        )
        process = next(
            b for b in result["resources"]["body"] if b["type"] == "process_steps"
        )
        self.assertEqual(process["id"], "process")
        self.assertEqual(
            process["value"]["steps"][0]["value"]["checklist"],
            untouched["certification"]["body"][-1]["value"]["steps"][0]["value"][
                "checklist"
            ],
        )
        self.assertEqual(
            [x["id"] for x in process["value"]["steps"][0]["value"]["resource_links"]],
            ["keep"],
        )
        cards = result["resources"]["body"][0]["value"]["cards"]
        self.assertEqual([c["value"]["number"] for c in cards], ["", "", ""])
        self.assertEqual(
            cards[0]["value"]["link"],
            original["resources"]["body"][0]["value"]["cards"][0]["value"]["link"],
        )
        self.assertEqual(cards[1]["value"]["link"]["label"], "")
        self.assertEqual(cards[2]["value"]["link"]["label"], "")

    def test_preserves_seo_fallback_unknown_blocks_and_is_idempotent(self):
        original = site_data()
        original["home"]["search_description"] = ""
        extra = {
            "id": "extra",
            "type": "paragraph_block",
            "value": "<p>New editorial content</p>",
        }
        original["certification"]["body"].append(extra)
        result = plan_site_cleanup(original)
        self.assertEqual(result["home"]["search_description"], "Old introduction")
        self.assertIn(extra, result["certification"]["body"])
        self.assertEqual(plan_site_cleanup(result), result)

    def test_conflicting_or_multiple_processes_fail_before_removing_anything(self):
        original = site_data()
        process = deepcopy(original["certification"]["body"][-1])
        process["value"]["heading"] = "A different current process"
        original["resources"]["body"].append(process)
        with self.assertRaisesRegex(ValueError, "流程"):
            plan_site_cleanup(original)
        original = site_data()
        original["certification"]["body"].append(
            deepcopy(original["certification"]["body"][-1])
        )
        with self.assertRaisesRegex(ValueError, "流程"):
            plan_site_cleanup(original)

    def test_home_editor_exposes_current_fields_and_allows_empty_retired_fields(self):
        def fields(panels):
            for panel in panels:
                if hasattr(panel, "field_name"):
                    yield panel.field_name
                yield from fields(getattr(panel, "children", []))

        self.assertEqual(
            list(
                fields(
                    ObjectList(HomePage.content_panels).bind_to_model(HomePage).children
                )
            ),
            ["title", "hero_slides", "body"],
        )
        self.assertTrue(HomePage._meta.get_field("hero_text").blank)
        self.assertTrue(HomePage._meta.get_field("hero_cta").blank)

    def test_json_storage_preserves_ids_links_and_unchanged_page_bytes(self):
        original = site_data()
        original["resources"]["pk"] = 92
        original["certification"]["pk"] = 93
        old_link = original["resources"]["body"][0]["value"]["cards"][0]["value"][
            "link"
        ]
        old_link.update(internal_page=93, fragment="vendor-process")
        for page in original.values():
            page["body"] = json.dumps(page["body"], indent=2)
        result = plan_site_cleanup(original)
        self.assertEqual(result["ecosystem"]["body"], original["ecosystem"]["body"])
        body = json.loads(result["resources"]["body"])
        self.assertEqual(
            body[0]["value"]["cards"][0]["value"]["link"]["internal_page"], 92
        )
        self.assertEqual(
            next(b for b in body if b["type"] == "process_steps")["id"], "process"
        )
        self.assertEqual(plan_site_cleanup(result), result)

    def test_equivalent_destination_is_preserved_and_faq_fallback_link_stays(self):
        original = site_data()
        own = deepcopy(original["certification"]["body"][-1])
        own["id"] = "destination-process"
        original["resources"]["body"] = [original["resources"]["body"][0], own]
        result = plan_site_cleanup(original)
        body = result["resources"]["body"]
        self.assertEqual(body[1]["id"], "destination-process")
        self.assertEqual(
            body[0]["value"]["cards"][2]["value"]["link"]["label"], "Link 2"
        )


class LegacyCleanupCommandTests(TestCase):
    def setUp(self):
        data = site_data()
        self.home = HomePage(
            title="Cleanup home",
            slug="cleanup-home",
            hero_text="Old intro",
            hero_cta="Old CTA",
            search_description="Keep SEO",
        )
        Page.get_first_root_node().add_child(instance=self.home)
        self.home.save_revision().publish()
        self.resources = StandardPage(
            title="Resources", slug="resources", body=data["resources"]["body"][:1]
        )
        self.certification = StandardPage(
            title="Certification",
            slug="certification",
            body=data["certification"]["body"],
        )
        for page in [self.resources, self.certification]:
            self.home.add_child(instance=page)
            page.save_revision().publish()

    def run_cleanup(self, mode):
        call_command(
            "cleanup_legacy_semi_content",
            home_id=[self.home.pk],
            **{mode: True},
            stdout=StringIO(),
        )

    def test_dry_run_does_not_write_and_publish_is_repeatable_with_history(self):
        before = Revision.objects.count()
        self.run_cleanup("dry_run")
        self.assertEqual(Revision.objects.count(), before)
        self.run_cleanup("publish")
        self.home.refresh_from_db()
        self.home.full_clean()
        self.assertEqual(self.home.hero_text, "")
        self.assertEqual(self.home.search_description, "Keep SEO")
        self.resources.refresh_from_db()
        self.certification.refresh_from_db()
        self.assertEqual(
            sum(b.block_type == "process_steps" for b in self.resources.body), 1
        )
        self.assertFalse(
            any(b.block_type == "process_steps" for b in self.certification.body)
        )
        published = Revision.objects.count()
        self.assertGreater(published, before)
        self.run_cleanup("publish")
        self.assertEqual(Revision.objects.count(), published)

    def test_unpublished_draft_aborts_the_whole_cleanup(self):
        self.certification.introduction = "Unpublished editorial work"
        self.certification.save_revision()
        before = Revision.objects.count()
        with self.assertRaises(CommandError):
            self.run_cleanup("publish")
        self.home.refresh_from_db()
        self.assertEqual(self.home.hero_text, "Old intro")
        self.assertEqual(Revision.objects.count(), before)

    def test_unknown_stored_block_aborts_before_wagtail_can_discard_it(self):
        unknown = {
            "id": "future-id",
            "type": "future_editorial_block",
            "value": {"text": "Keep me"},
        }
        raw = [*site_data()["resources"]["body"][:1], unknown]
        # Bypass StreamField normalization to represent content from a newer schema.
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE base_standardpage SET body=%s WHERE page_ptr_id=%s",
                [json.dumps(raw), self.resources.pk],
            )
        before = Revision.objects.count()
        with self.assertRaisesRegex(CommandError, "無損"):
            self.run_cleanup("publish")
        self.home.refresh_from_db()
        self.assertEqual(self.home.hero_text, "Old intro")
        self.assertEqual(Revision.objects.count(), before)
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT body FROM base_standardpage WHERE page_ptr_id=%s",
                [self.resources.pk],
            )
            self.assertEqual(json.loads(cursor.fetchone()[0]), raw)

from io import StringIO

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command, get_commands
from django.db import connection
from django.test import TestCase
from wagtail.models import Page, PageViewRestriction, Site

from bakerydemo.base.models import HomePage, StandardPage


class DemoRetirementTests(TestCase):
    def test_no_demo_models_or_tables_are_registered(self):
        retired_apps = {"blog", "breads", "locations", "people", "recipes"}
        self.assertFalse(
            any(model._meta.app_label in retired_apps for model in apps.get_models())
        )
        tables = connection.introspection.table_names()
        self.assertFalse(any(name.split("_", 1)[0] in retired_apps for name in tables))
        for name in (
            "base_person",
            "base_formpage",
            "base_formfield",
            "base_gallerypage",
            "base_userapprovaltask",
            "base_userapprovaltaskstate",
        ):
            self.assertNotIn(name, tables)
        self.assertFalse(
            ContentType.objects.filter(app_label__in=retired_apps).exists()
        )

    def test_retired_api_and_reset_commands_are_absent(self):
        self.assertEqual(self.client.get("/api/v2/persons/").status_code, 404)
        commands = get_commands()
        self.assertNotIn("create_random_data", commands)
        self.assertNotIn("reset_demo", commands)

    def test_initial_data_creates_only_the_semi_structure_and_is_idempotent(self):
        user_count = get_user_model().objects.count()
        call_command("load_initial_data", stdout=StringIO())
        self.assertEqual(HomePage.objects.count(), 2)
        self.assertEqual(StandardPage.objects.count(), 10)
        self.assertEqual(get_user_model().objects.count(), user_count)
        ids = list(Page.objects.order_by("pk").values_list("pk", flat=True))
        call_command("load_initial_data", stdout=StringIO())
        self.assertEqual(
            ids, list(Page.objects.order_by("pk").values_list("pk", flat=True))
        )
        for page in HomePage.objects.all():
            self.assertEqual(page.get_children().count(), 5)

    def test_search_finds_current_pages_and_excludes_private_or_draft_pages(self):
        root = Page.get_first_root_node()
        home = root.add_child(
            instance=HomePage(title="SEMI security home", slug="semi-home")
        )
        home.save_revision().publish()
        public = home.add_child(
            instance=StandardPage(title="SEMI security guide", slug="public-guide")
        )
        public.save_revision().publish()
        private = home.add_child(
            instance=StandardPage(title="SEMI security private", slug="private-guide")
        )
        private.save_revision().publish()
        PageViewRestriction.objects.create(page=private, restriction_type="login")
        draft = home.add_child(
            instance=StandardPage(
                title="SEMI security draft", slug="draft-guide", live=False
            )
        )
        draft.save_revision()
        site = Site.objects.get(is_default_site=True)
        site.root_page = home
        site.save()
        call_command("update_index", stdout=StringIO())
        response = self.client.get("/search/", {"q": "security"})
        self.assertEqual(response.status_code, 200)
        result_ids = {page.pk for page in response.context["search_results"]}
        self.assertIn(public.pk, result_ids)
        self.assertIn(home.pk, result_ids)
        self.assertNotIn(private.pk, result_ids)
        self.assertNotIn(draft.pk, result_ids)

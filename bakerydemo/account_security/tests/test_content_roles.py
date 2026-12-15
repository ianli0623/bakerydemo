from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase, override_settings
from django.urls import reverse
from wagtail.models import Collection, Locale, Page, Site

from bakerydemo.account_security.services import sync_password_change
from bakerydemo.base.models import StandardPage


class SupervisorAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Locale.objects.get_or_create(language_code="zh-hant")
        root = Page.get_first_root_node() or Page.add_root(title="Root", slug="root")
        cls.group = Group.objects.create(name="Supervisor")
        cls.group.permissions.add(Permission.objects.get(codename="access_admin"))
        cls.user = get_user_model().objects.create_user(
            username="supervisor",
            email="supervisor@example.com",
            password="Supervisor-test-123!",
            is_staff=True,
        )
        cls.user.groups.add(cls.group)
        sync_password_change(cls.user, must_change_password=False)
        cls.page = root.add_child(
            instance=StandardPage(title="Published example", slug="review-example")
        )
        Site.objects.update_or_create(
            hostname="localhost",
            defaults={"root_page": cls.page, "is_default_site": True},
        )
        cls.page.save_revision().publish()
        cls.page.title = "Draft example"
        cls.page.save_revision()

    def setUp(self):
        self.client.force_login(self.user)

    def test_supervisor_can_list_all_pages_without_edit_permission(self):
        response = self.client.get("/admin/content-review/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Published example")
        self.assertContains(response, f"/admin/content-review/{self.page.pk}/")

    def test_admin_home_redirects_to_readonly_catalogue(self):
        self.assertRedirects(
            self.client.get(reverse("wagtailadmin_home")),
            "/admin/content-review/",
        )

    def test_direct_edit_get_is_forbidden_even_with_superuser_grant(self):
        self.user.is_superuser = True
        self.user.save(update_fields=["is_superuser"])
        response = self.client.get(
            reverse("wagtailadmin_pages:edit", args=[self.page.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_edit_post_is_blocked_without_changing_content_or_revisions(self):
        self.user.is_superuser = True
        self.user.save(update_fields=["is_superuser"])
        before = self.page.revisions.count()
        response = self.client.post(
            reverse("wagtailadmin_pages:edit", args=[self.page.pk]),
            {
                "title": "Unauthorized",
                "slug": self.page.slug,
                "body-count": "0",
                "action-publish": "1",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.page.refresh_from_db()
        self.assertEqual(self.page.title, "Published example")
        self.assertEqual(self.page.revisions.count(), before)

    def test_draft_and_live_previews_use_the_selected_revision(self):
        before = self.page.revisions.count()
        for version, expected, absent in (
            ("draft", "Draft example", "Published example"),
            ("live", "Published example", "Draft example"),
        ):
            with self.subTest(version=version):
                response = self.client.get(
                    f"/admin/content-review/{self.page.pk}/preview/{version}/"
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, expected)
                self.assertNotContains(response, absent)
                self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(self.page.revisions.count(), before)

    def test_detail_is_readonly_and_distinguishes_versions(self):
        response = self.client.get(f"/admin/content-review/{self.page.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Draft example")
        self.assertContains(response, "最新草稿")
        self.assertNotContains(response, 'name="title"')
        self.assertNotContains(
            response, reverse("wagtailadmin_pages:edit", args=[self.page.pk])
        )

    def test_unrelated_and_anonymous_users_cannot_read_drafts(self):
        self.client.logout()
        url = f"/admin/content-review/{self.page.pk}/preview/draft/"
        self.assertNotEqual(self.client.get(url).status_code, 200)
        ordinary = get_user_model().objects.create_user(
            username="ordinary", is_staff=True, password="Ordinary-123!"
        )
        ordinary.user_permissions.add(Permission.objects.get(codename="access_admin"))
        sync_password_change(ordinary, must_change_password=False)
        self.client.force_login(ordinary)
        self.assertEqual(
            self.client.get(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest").status_code,
            403,
        )

    def test_other_admin_features_are_blocked_including_get_mutations(self):
        self.user.is_superuser = True
        self.user.save(update_fields=["is_superuser"])
        for url in (
            "/admin/images/",
            "/admin/documents/",
            "/admin/settings/",
            "/admin/users/",
            "/django-admin/",
            "/admin/pages/",
            f"/admin/pages/{self.page.pk}/delete/",
            f"/admin/pages/{self.page.pk}/unpublish/",
            reverse("wagtailimages_chooser:choose"),
            reverse("wagtaildocs_chooser:choose"),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_readonly_routes_reject_post_and_invalid_versions(self):
        for url in (
            "/admin/content-review/",
            f"/admin/content-review/{self.page.pk}/",
            f"/admin/content-review/{self.page.pk}/preview/draft/",
        ):
            with self.subTest(url=url):
                self.assertIn(
                    self.client.post(url, {"title": "Injected"}).status_code, (403, 405)
                )
        self.assertEqual(
            self.client.get(
                f"/admin/content-review/{self.page.pk}/preview/other/"
            ).status_code,
            404,
        )

    def test_supervisor_restriction_wins_over_developer_membership(self):
        developer = Group.objects.create(name="Developer")
        self.user.groups.add(developer)
        self.user.is_superuser = True
        self.user.save(update_fields=["is_superuser"])
        self.assertEqual(
            self.client.post(
                reverse("wagtailadmin_pages:edit", args=[self.page.pk]),
                {"title": "Injected", "body-count": "0"},
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get("/admin/content-review/").status_code, 200)

    def test_unpublished_page_has_no_live_preview(self):
        self.page.unpublish()
        self.assertEqual(
            self.client.get(
                f"/admin/content-review/{self.page.pk}/preview/live/"
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                f"/admin/content-review/{self.page.pk}/preview/draft/"
            ).status_code,
            200,
        )

    def test_preview_ignores_submitted_content_and_rejects_unknown_modes(self):
        url = f"/admin/content-review/{self.page.pk}/preview/draft/"
        response = self.client.get(url, {"title": "Injected preview"})
        self.assertContains(response, "Draft example")
        self.assertNotContains(response, "Injected preview")
        self.assertEqual(self.client.get(url, {"mode": "missing"}).status_code, 404)

    def test_preview_of_nonpreviewable_page_is_not_found(self):
        from unittest.mock import patch

        with patch.object(StandardPage, "preview_modes", []):
            self.assertEqual(
                self.client.get(
                    f"/admin/content-review/{self.page.pk}/preview/draft/"
                ).status_code,
                404,
            )

    def test_password_change_and_logout_remain_available(self):
        response = self.client.get(reverse("account_security:password_change"))
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(
            self.client.post(reverse("wagtailadmin_logout")).status_code, 403
        )

    def test_inactive_reviewer_cannot_access_saved_content(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        for url in (
            "/admin/content-review/",
            f"/admin/content-review/{self.page.pk}/",
            f"/admin/content-review/{self.page.pk}/preview/draft/",
        ):
            with self.subTest(url=url):
                self.assertNotEqual(self.client.get(url).status_code, 200)

    def test_private_catalogue_and_detail_cannot_be_cached(self):
        for url in (
            "/admin/content-review/",
            f"/admin/content-review/{self.page.pk}/",
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn("private", response.headers["Cache-Control"])
                self.assertIn("no-store", response.headers["Cache-Control"])

    def test_direct_settings_and_mutation_methods_do_not_bypass_readonly(self):
        self.user.is_superuser = True
        self.user.save(update_fields=["is_superuser"])
        before = self.page.revisions.count()
        for method in ("get", "post", "put", "patch", "delete"):
            for url in (
                reverse("wagtailadmin_pages:edit", args=[self.page.pk]),
                reverse("wagtailusers_groups:index"),
                reverse("wagtailusers_users:index"),
            ):
                with self.subTest(method=method, url=url):
                    self.assertEqual(getattr(self.client, method)(url).status_code, 403)
        self.page.refresh_from_db()
        self.assertEqual(self.page.title, "Published example")
        self.assertEqual(self.page.revisions.count(), before)


class ContentRoleConfigurationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Locale.objects.get_or_create(language_code="zh-hant")
        if not Page.get_first_root_node():
            Page.add_root(title="Root", slug="root")
        if not Collection.get_first_root_node():
            Collection.add_root(name="Root")
        cls.developer = Group.objects.create(name="Developer")
        cls.supervisor = Group.objects.create(name="Supervisor")
        cls.user = get_user_model().objects.create_user(
            username="role-editor",
            email="role-editor@example.com",
            password="Role-editor-123!",
            is_staff=True,
        )
        sync_password_change(cls.user, must_change_password=False)

    def test_setup_is_idempotent_and_grants_edit_without_publish(self):
        from django.core.management import call_command
        from wagtail.models import GroupPagePermission

        call_command("configure_content_roles", apply=True, verbosity=0)
        call_command("configure_content_roles", apply=True, verbosity=0)
        self.user.groups.add(self.developer)
        root = Page.get_first_root_node()
        self.assertEqual(
            GroupPagePermission.objects.filter(
                group=self.developer,
                page=root,
                permission__codename="change_page",
            ).count(),
            1,
        )
        page = root.add_child(
            instance=StandardPage(title="A new page", slug="new-role-page")
        )
        self.assertTrue(page.permissions_for_user(self.user).can_edit())
        self.assertFalse(page.permissions_for_user(self.user).can_publish())
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.get(
                reverse("wagtailadmin_pages:edit", args=[page.pk])
            ).status_code,
            200,
        )
        response = self.client.post(
            reverse("wagtailadmin_pages:edit", args=[page.pk]),
            {
                "title": "Edited by Developer",
                "slug": page.slug,
                "body-count": "0",
            },
        )
        self.assertEqual(response.status_code, 302)
        page.refresh_from_db()
        self.assertEqual(
            page.get_latest_revision_as_object().title, "Edited by Developer"
        )

    def test_role_field_uses_one_choice_instead_of_multiple_checkboxes(self):
        from bakerydemo.account_security.forms import SecureUserEditForm

        self.user.groups.add(self.developer)
        form = SecureUserEditForm(instance=self.user)
        self.assertIn("<select", str(form["groups"]))
        self.assertNotIn("multiple", str(form["groups"]))
        self.assertIn(f'value="{self.developer.pk}" selected', str(form["groups"]))
        self.assertIn(f'value="{self.supervisor.pk}"', str(form["groups"]))

    def test_developer_can_choose_existing_media_without_new_upload_grants(self):
        from tempfile import TemporaryDirectory

        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.core.management import call_command
        from wagtail.documents import get_document_model
        from wagtail.documents.permissions import permission_policy as document_policy
        from wagtail.images import get_image_model
        from wagtail.images.permissions import permission_policy as image_policy
        from wagtail.images.tests.utils import get_test_image_file

        media_dir = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=media_dir))
        root = Collection.get_first_root_node()
        child = root.add_child(name="Nested media")
        for collection, suffix in ((root, "root"), (child, "nested")):
            get_image_model().objects.create(
                title=f"Existing {suffix} image",
                file=get_test_image_file(),
                collection=collection,
            )
            get_document_model().objects.create(
                title=f"Existing {suffix} document",
                file=SimpleUploadedFile(f"{suffix}.txt", b"An existing document"),
                collection=collection,
            )
        call_command("configure_content_roles", apply=True, verbosity=0)
        call_command("configure_content_roles", apply=True, verbosity=0)
        self.user.groups.add(self.developer)
        self.client.force_login(self.user)
        for route, kind in (
            ("wagtailimages_chooser:choose", "image"),
            ("wagtaildocs_chooser:choose", "document"),
        ):
            response = self.client.get(reverse(route))
            for suffix in ("root", "nested"):
                self.assertContains(response, f"Existing {suffix} {kind}")
        for policy in (image_policy, document_policy):
            for action in ("add", "change", "delete"):
                self.assertFalse(policy.user_has_permission(self.user, action))

    def test_administrator_can_submit_the_blank_role_option(self):
        from bakerydemo.account_security.forms import SecureUserEditForm

        self.user.is_superuser = True
        self.user.save(update_fields=["is_superuser"])
        form = SecureUserEditForm(
            data={
                "username": self.user.username,
                "email": self.user.email,
                "is_active": True,
                "is_superuser": True,
                "groups": "",
            },
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.assertFalse(self.user.groups.exists())

    def test_editing_a_nonadministrator_requires_a_role(self):
        from bakerydemo.account_security.forms import SecureUserEditForm

        self.user.groups.add(self.developer)
        form = SecureUserEditForm(
            data={
                "username": self.user.username,
                "email": self.user.email,
                "is_active": True,
                "groups": "",
            },
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors.as_data()["groups"][0].code, "required_role")
        self.assertTrue(self.user.groups.filter(pk=self.developer.pk).exists())

    def test_setup_clears_supervisor_grants_and_preserves_other_groups(self):
        from django.core.management import call_command
        from wagtail.models import GroupPagePermission

        permission = Permission.objects.get(
            content_type__app_label="base", codename="change_sitesettings"
        )
        self.supervisor.permissions.add(permission)
        self.developer.permissions.add(permission)
        GroupPagePermission.objects.create(
            group=self.supervisor,
            page=Page.get_first_root_node(),
            permission=Permission.objects.get(
                content_type__app_label="wagtailcore", codename="publish_page"
            ),
        )
        call_command("configure_content_roles", apply=True, verbosity=0)
        self.assertEqual(
            list(self.supervisor.permissions.values_list("codename", flat=True)),
            ["access_admin"],
        )
        self.assertFalse(
            GroupPagePermission.objects.filter(group=self.supervisor).exists()
        )
        self.assertTrue(self.developer.permissions.filter(pk=permission.pk).exists())

    def test_edit_form_rejects_both_content_roles(self):
        from bakerydemo.account_security.forms import SecureUserEditForm

        form = SecureUserEditForm(
            data={
                "username": self.user.username,
                "email": self.user.email,
                "is_active": True,
                "groups": [self.developer.pk, self.supervisor.pk],
            },
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("groups", form.errors)

    def test_create_form_rejects_both_content_roles(self):
        from bakerydemo.account_security.forms import TemporaryPasswordUserCreationForm

        admin = get_user_model().objects.create_superuser(
            username="role-admin", email="role-admin@example.com"
        )
        form = TemporaryPasswordUserCreationForm(
            data={
                "username": "new-role-user",
                "email": "new-role-user@example.com",
                "authentication_method": "windows_hello",
                "groups": [self.developer.pk, self.supervisor.pk],
            },
            for_user=admin,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("groups", form.errors)

    def test_supervisor_cannot_be_assigned_with_administrator_flag(self):
        from bakerydemo.account_security.forms import SecureUserEditForm

        form = SecureUserEditForm(
            data={
                "username": self.user.username,
                "email": self.user.email,
                "is_active": True,
                "is_superuser": True,
                "groups": [self.supervisor.pk],
            },
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("groups", form.errors)

    def test_managed_group_is_summary_only_and_cannot_be_renamed_or_deleted(self):
        admin = get_user_model().objects.create_superuser(
            username="role-summary-admin",
            email="role-summary-admin@example.com",
            password="Role-summary-123!",
        )
        sync_password_change(admin, must_change_password=False)
        self.client.force_login(admin)
        url = reverse("wagtailusers_groups:edit", args=[self.supervisor.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "唯讀預覽")
        self.assertNotContains(response, 'name="permissions"')
        self.assertNotContains(response, 'name="name"')
        self.assertEqual(
            self.client.post(
                url,
                {"name": "Renamed", "permissions": []},
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("wagtailusers_groups:delete", args=[self.supervisor.pk]),
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            ).status_code,
            403,
        )
        self.supervisor.refresh_from_db()
        self.assertEqual(self.supervisor.name, "Supervisor")

from bs4 import BeautifulSoup
from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse
from django.utils.module_loading import import_string
from wagtail.models import GroupSitePermission, Site
from wagtail.users.models import UserProfile

from bakerydemo.account_security.services import sync_password_change


class GroupPermissionAdminTests(TestCase):
    zh_hant_permission_labels = {
        "User": "使用者",
        "Localized site content": "多語系網站內容",
        "Custom permissions": "自訂權限",
        "Can publish": "可發佈",
        "Collection management permissions": "集合管理權限",
        "Add a collection permission": "新增集合權限",
        "Toggle all": "全選／取消全選",
        "Toggle all add permissions": "全選／取消全部新增權限",
        "Toggle all change permissions": "全選／取消全部變更權限",
        "Toggle all delete permissions": "全選／取消全部刪除權限",
        "Toggle all custom permissions": "全選／取消全部自訂權限",
    }
    translated_object_labels = {
        "User": "使用者",
        "Localized site content": "多語系網站內容",
    }
    visible_permission_keys = (
        ("auth", "change_group"),
        ("auth", "change_user"),
        ("base", "change_localizedsitecontent"),
        ("base", "change_sitesettings"),
    )
    hidden_permission_keys = (
        ("wagtailadmin", "access_admin"),
        ("simple_translation", "submit_translation"),
        ("base", "change_genericsettings"),
        ("wagtailcore", "change_locale"),
        ("wagtailcore", "change_site"),
        ("wagtailcore", "add_task"),
        ("wagtailcore", "add_workflow"),
        ("wagtailredirects", "add_redirect"),
        ("wagtailsearchpromotions", "add_searchpromotion"),
    )

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username="group-permission-admin",
            email="group-permission-admin@example.com",
            password="Group-Permission-Admin-1!",
        )
        sync_password_change(cls.user, must_change_password=False)
        cls.visible_permissions = [
            Permission.objects.get(
                content_type__app_label=app_label,
                codename=codename,
            )
            for app_label, codename in cls.visible_permission_keys
        ]
        cls.hidden_permissions = [
            Permission.objects.get(
                content_type__app_label=app_label,
                codename=codename,
            )
            for app_label, codename in cls.hidden_permission_keys
        ]
        cls.site = Site.objects.get(is_default_site=True)
        cls.other_site = Site.objects.create(
            hostname="other-group.example.com", root_page=cls.site.root_page
        )
        cls.navigation_permission = Permission.objects.get(
            content_type__app_label="base", codename="change_sitesettings"
        )
        cls.admin_permission = Permission.objects.get(
            content_type__app_label="wagtailadmin", codename="access_admin"
        )

    def setUp(self):
        self.client.force_login(self.user)

    def group_post_data(self, *, name):
        data = {
            "name": name,
            "permissions": [str(self.navigation_permission.pk)],
        }
        for prefix in (
            "page_permissions",
            "document_permissions",
            "image_permissions",
            "collection_permissions",
        ):
            data.update(
                {
                    f"{prefix}-TOTAL_FORMS": "0",
                    f"{prefix}-INITIAL_FORMS": "0",
                    f"{prefix}-MAX_NUM_FORMS": "1000",
                }
            )
        return data

    def assert_group_permissions_layout(self, response):
        soup = BeautifulSoup(response.content, "html.parser")
        object_permissions = soup.select_one("#object-permissions-section")
        self.assertIsNotNone(object_permissions)
        self.assertEqual(
            [
                heading.get_text(strip=True)
                for heading in object_permissions.select("td.title h3")
            ],
            [
                "使用者",
                "群組",
                "多語系網站內容",
                "SEMI E187 導覽設定",
                "報表：密碼到期提醒",
                "報表：Windows Hello 管理",
                "報表：網站歷史",
                "報表：久未更新頁面",
            ],
        )
        self.assertIsNone(soup.select_one("#other-permissions-section"))
        self.assertNotContains(response, "可存取 Wagtail 後台")
        self.assertIsNone(soup.select_one("#base-sitesettings-permissions-section"))
        self.assertNotContains(response, "SEMI E187 導覽設定權限")
        self.assertIsNone(
            soup.select_one('input[name="base_sitesettings_site_permissions-sites"]')
        )
        for prefix in (
            "page_permissions",
            "document_permissions",
            "image_permissions",
            "collection_permissions",
        ):
            self.assertIsNotNone(soup.select_one(f"#id_{prefix}-TOTAL_FORMS"))

    def test_group_form_shows_permissions_for_active_admin_features(self):
        response = self.client.get(reverse("wagtailusers_groups:add"))

        self.assertEqual(response.status_code, 200)
        soup = BeautifulSoup(response.content, "html.parser")
        for permission in self.visible_permissions:
            with self.subTest(permission=permission.codename):
                self.assertIsNotNone(
                    soup.select_one(
                        f'input[name="permissions"][value="{permission.pk}"]'
                    )
                )

    def test_group_form_hides_permissions_for_disabled_admin_features(self):
        response = self.client.get(reverse("wagtailusers_groups:add"))

        self.assertEqual(response.status_code, 200)
        soup = BeautifulSoup(response.content, "html.parser")
        for permission in self.hidden_permissions:
            with self.subTest(permission=permission.codename):
                self.assertIsNone(
                    soup.select_one(
                        f'input[name="permissions"][value="{permission.pk}"]'
                    )
                )
        self.assertNotContains(response, "簡易翻譯")
        self.assertNotContains(response, "可提交翻譯")

    def test_group_form_uses_zh_hant_permission_labels(self):
        response = self.client.get(reverse("wagtailusers_groups:add"))

        self.assertEqual(response.status_code, 200)
        for english, zh_hant in self.zh_hant_permission_labels.items():
            with self.subTest(label=english):
                self.assertContains(response, zh_hant)
                if english in self.translated_object_labels:
                    self.assertNotContains(
                        response,
                        f"<h3>{english}</h3>",
                        html=True,
                    )
                else:
                    self.assertNotContains(response, english)
        self.assertNotContains(response, "用戶")

    def test_group_add_form_orders_users_first_and_hides_site_permissions(self):
        response = self.client.get(reverse("wagtailusers_groups:add"))

        self.assertEqual(response.status_code, 200)
        self.assert_group_permissions_layout(response)

    def test_group_edit_form_uses_the_same_chinese_labels_and_hidden_features(self):
        group = Group.objects.create(name="Group labels test")

        response = self.client.get(reverse("wagtailusers_groups:edit", args=[group.pk]))

        self.assertEqual(response.status_code, 200)
        for label in self.zh_hant_permission_labels.values():
            with self.subTest(label=label):
                self.assertContains(response, label)
        self.assertNotContains(response, "用戶")
        self.assertNotContains(response, "簡易翻譯")
        self.assertNotContains(response, "Collection management permissions")
        self.assertNotContains(response, "Add a collection permission")
        self.assert_group_permissions_layout(response)

    def test_group_form_preserves_english_labels_for_english_users(self):
        profile = UserProfile.get_for_user(self.user)
        profile.preferred_language = "en"
        profile.save(update_fields=["preferred_language"])

        response = self.client.get(reverse("wagtailusers_groups:add"))

        self.assertEqual(response.status_code, 200)
        for english, zh_hant in self.zh_hant_permission_labels.items():
            with self.subTest(label=english):
                self.assertContains(response, english)
                self.assertNotContains(response, zh_hant)

    def test_saving_group_preserves_hidden_existing_permissions(self):
        app_config = apps.get_app_config("wagtailusers")
        group_viewset_class = import_string(app_config.group_viewset)
        form_class = group_viewset_class().get_form_class(for_update=True)

        for permission in self.hidden_permissions:
            with self.subTest(permission=permission.codename):
                group = Group.objects.create(
                    name=f"Permission preservation test {permission.pk}"
                )
                group.permissions.add(permission)
                form = form_class(
                    data={"name": group.name, "permissions": []},
                    instance=group,
                )

                self.assertTrue(form.is_valid(), form.errors)
                form.save()

                self.assertTrue(group.permissions.filter(pk=permission.pk).exists())

    def test_creating_group_does_not_grant_hidden_site_or_admin_permissions(self):
        response = self.client.post(
            reverse("wagtailusers_groups:add"),
            self.group_post_data(name="Navigation editors"),
        )

        self.assertRedirects(response, reverse("wagtailusers_groups:index"))
        group = Group.objects.get(name="Navigation editors")
        self.assertQuerySetEqual(
            group.permissions.all(), [self.navigation_permission], ordered=False
        )
        self.assertFalse(GroupSitePermission.objects.filter(group=group).exists())

    def test_editing_group_preserves_hidden_sites_and_admin_access(self):
        group = Group.objects.create(name="Navigation editors")
        group.permissions.add(self.admin_permission, self.navigation_permission)
        GroupSitePermission.objects.create(
            group=group, site=self.site, permission=self.navigation_permission
        )
        GroupSitePermission.objects.create(
            group=group, site=self.other_site, permission=self.navigation_permission
        )

        response = self.client.post(
            reverse("wagtailusers_groups:edit", args=[group.pk]),
            self.group_post_data(name=group.name),
        )

        self.assertRedirects(response, reverse("wagtailusers_groups:index"))
        self.assertQuerySetEqual(
            group.permissions.all(),
            [self.admin_permission, self.navigation_permission],
            ordered=False,
        )
        self.assertQuerySetEqual(
            GroupSitePermission.objects.filter(group=group).values_list(
                "site_id", flat=True
            ),
            [self.site.pk, self.other_site.pk],
            ordered=False,
        )

        response = self.client.get(reverse("wagtailusers_groups:edit", args=[group.pk]))
        self.assert_group_permissions_layout(response)

    def test_posted_hidden_site_choices_cannot_replace_existing_permissions(self):
        group = Group.objects.create(name="Navigation editors")
        group.permissions.add(self.admin_permission)
        GroupSitePermission.objects.create(
            group=group, site=self.site, permission=self.navigation_permission
        )
        data = self.group_post_data(name=group.name)
        data["permissions"] = []
        data["base_sitesettings_site_permissions-sites"] = [str(self.other_site.pk)]

        response = self.client.post(
            reverse("wagtailusers_groups:edit", args=[group.pk]), data
        )

        self.assertRedirects(response, reverse("wagtailusers_groups:index"))
        self.assertQuerySetEqual(group.permissions.all(), [self.admin_permission])
        self.assertQuerySetEqual(
            GroupSitePermission.objects.filter(group=group).values_list(
                "site_id", flat=True
            ),
            [self.site.pk],
        )

    def test_creating_group_ignores_posted_hidden_site_choices(self):
        data = self.group_post_data(name="Navigation editors")
        data["base_sitesettings_site_permissions-sites"] = [str(self.site.pk)]

        response = self.client.post(reverse("wagtailusers_groups:add"), data)

        self.assertRedirects(response, reverse("wagtailusers_groups:index"))
        group = Group.objects.get(name="Navigation editors")
        self.assertFalse(GroupSitePermission.objects.filter(group=group).exists())

import json
from datetime import timedelta

from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from wagtail.models import GroupPagePermission, Page, PageLogEntry, Revision
from wagtail.users.models import UserProfile

from bakerydemo.account_security.models import PasskeyCredential, PasskeyEnrolment
from bakerydemo.account_security.passkeys import create_enrolment
from bakerydemo.account_security.services import sync_password_change
from bakerydemo.base.models import StandardPage

REPORTS = (
    (
        "view_password_expiry_report",
        "account_security_password_expiry_report",
        "password-expiry-reminders",
        "報表：密碼到期提醒",
    ),
    (
        "view_windows_hello_report",
        "account_security_passkey_management",
        "windows-hello-management",
        "報表：Windows Hello 管理",
    ),
    (
        "view_site_history_report",
        "wagtailadmin_reports:site_history",
        "site-history",
        "報表：網站歷史",
    ),
    (
        "view_aging_pages_report",
        "wagtailadmin_reports:aging_pages",
        "aging-pages",
        "報表：久未更新頁面",
    ),
)


class ReportPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            "report-admin", "report-admin@example.com", "Report-Admin-1!"
        )
        cls.reader = get_user_model().objects.create_user(
            "report-reader",
            "report-reader@example.com",
            "Report-Reader-1!",
            is_staff=True,
        )
        for user in (cls.admin, cls.reader):
            sync_password_change(user, must_change_password=False)
        cls.group = Group.objects.create(name="報表查閱人員")
        cls.reader.groups.add(cls.group)
        cls.access = Permission.objects.get(
            content_type__app_label="wagtailadmin", codename="access_admin"
        )
        cls.group.permissions.add(cls.access)
        content_type, _ = ContentType.objects.get_or_create(
            app_label="account_security", model="reportaccess"
        )
        cls.permissions = {
            code: Permission.objects.get_or_create(
                content_type=content_type,
                codename=code,
                defaults={"name": "Can view " + code},
            )[0]
            for code, *_ in REPORTS
        }
        cls.page = Page.get_first_root_node().add_child(
            instance=StandardPage(title="報表中的頁面", slug="report-page")
        )
        cls.page.last_published_at = timezone.now() - timedelta(days=100)
        cls.page.save(update_fields=["last_published_at"])
        PageLogEntry.objects.log_action(cls.page, "wagtail.publish", user=cls.admin)
        cls.credential = PasskeyCredential.objects.create(
            user=cls.reader,
            credential_id="report-test-credential",
            credential_public_key=b"public-key",
            user_handle=b"report-reader",
            label="報表測試憑證",
        )
        cls.enrolment, _ = create_enrolment(
            cls.reader, cls.admin, disable_password_on_success=False
        )

    def setUp(self):
        self.client.defaults["HTTP_X_REQUESTED_WITH"] = "XMLHttpRequest"
        self.client.force_login(self.reader)

    def sidebar_names(self):
        response = self.client.get(reverse("wagtailadmin_home"))
        soup = BeautifulSoup(response.content, "html.parser")
        data = json.loads(soup.select_one("#wagtail-sidebar-props").get_text())

        def names(value):
            if isinstance(value, dict):
                return ([value["name"]] if "name" in value else []) + sum(
                    (names(v) for v in value.values()), []
                )
            if isinstance(value, list):
                return sum((names(v) for v in value), [])
            return []

        return names(data)

    def test_group_form_has_four_independent_browse_only_report_rows(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("wagtailusers_groups:add"))
        soup = BeautifulSoup(response.content, "html.parser")
        rows = soup.select("#object-permissions-section tbody tr")
        by_label = {row.select_one("h3").get_text(strip=True): row for row in rows}
        for code, _, _, label in REPORTS:
            with self.subTest(label=label):
                self.assertIn(label, list(by_label))
                fields = by_label[label].select("input[name=permissions]")
                self.assertEqual(len(fields), 1)
                self.assertEqual(fields[0]["value"], str(self.permissions[code].pk))
                self.assertEqual(fields[0]["data-w-bulk-group-param"], "view")
                self.assertIsNotNone(
                    by_label[label].select("td")[1].select_one("input")
                )

    def test_group_can_save_report_only_permissions_and_get_admin_access(self):
        self.client.force_login(self.admin)
        data = {
            "name": "只有報表權限",
            "permissions": [str(self.permissions[REPORTS[0][0]].pk)],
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
        response = self.client.post(reverse("wagtailusers_groups:add"), data)
        self.assertEqual(response.status_code, 302)
        group = Group.objects.filter(name=data["name"]).first()
        self.assertIsNotNone(group)
        self.assertSetEqual(
            set(group.permissions.values_list("codename", flat=True)),
            {"access_admin", "view_password_expiry_report"},
        )
        self.assertFalse(group.page_permissions.exists())
        data["permissions"] = [str(self.permissions[REPORTS[2][0]].pk)]
        response = self.client.post(
            reverse("wagtailusers_groups:edit", args=[group.pk]), data
        )
        self.assertEqual(response.status_code, 302)
        self.assertSetEqual(
            set(group.permissions.values_list("codename", flat=True)),
            {"access_admin", "view_site_history_report"},
        )

    def test_page_editing_does_not_grant_report_access_or_export(self):
        GroupPagePermission.objects.create(
            group=self.group,
            page=self.page,
            permission=Permission.objects.get(
                content_type__app_label="wagtailcore", codename="change_page"
            ),
        )
        self.assertFalse({item[2] for item in REPORTS} & set(self.sidebar_names()))
        routes = [item[1] for item in REPORTS] + [
            "wagtailadmin_reports:site_history_results",
            "wagtailadmin_reports:aging_pages_results",
        ]
        for route in routes:
            for query in ({}, {"export": "csv"}):
                with self.subTest(route=route, query=query):
                    self.assertEqual(
                        self.client.get(reverse(route), query).status_code, 403
                    )

    def test_each_report_grant_enables_only_its_menu_and_endpoint(self):
        for code, _route, menu, _ in REPORTS:
            self.group.permissions.set([self.access, self.permissions[code]])
            with self.subTest(report=code):
                names = self.sidebar_names()
                self.assertIn("reports", names)
                self.assertIn(menu, names)
                self.assertFalse(
                    {item[2] for item in REPORTS if item[0] != code} & set(names)
                )
                for other_code, other_route, _, _ in REPORTS:
                    self.assertEqual(
                        self.client.get(reverse(other_route)).status_code,
                        200 if other_code == code else 403,
                    )
                self.assertFalse(
                    get_user_model()
                    .objects.get(pk=self.reader.pk)
                    .has_perm("wagtailcore.change_page")
                )

    def test_report_permissions_combine_across_groups_and_revocation_takes_effect(self):
        self.group.permissions.add(self.permissions["view_password_expiry_report"])
        other = Group.objects.create(name="網站歷史查閱人員")
        other.permissions.add(self.permissions["view_site_history_report"])
        self.reader.groups.add(other)
        for route in (
            "account_security_password_expiry_report",
            "wagtailadmin_reports:site_history",
        ):
            self.assertEqual(self.client.get(reverse(route)).status_code, 200)
        self.reader.groups.remove(other)
        self.assertEqual(
            self.client.get(reverse("wagtailadmin_reports:site_history")).status_code,
            403,
        )
        self.assertNotIn("site-history", self.sidebar_names())

    def test_windows_hello_report_is_readonly_and_rejects_enrolment_and_revocation(
        self,
    ):
        self.group.permissions.add(self.permissions["view_windows_hello_report"])
        before = (PasskeyEnrolment.objects.count(), Revision.objects.count())
        response = self.client.get(reverse("account_security_passkey_management"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "報表測試憑證")
        soup = BeautifulSoup(response.content, "html.parser")
        self.assertIsNone(soup.select_one("form[method=post],form[method=POST]"))
        self.assertNotContains(response, self.enrolment.code_digest)
        for route, pk in (
            ("account_security_passkey_generate_enrolment", self.reader.pk),
            ("account_security_passkey_revoke", self.credential.pk),
        ):
            self.assertEqual(
                self.client.post(reverse(route, args=[pk])).status_code, 403
            )
        self.credential.refresh_from_db()
        self.enrolment.refresh_from_db()
        self.assertIsNone(self.credential.revoked_at)
        self.assertIsNone(self.enrolment.revoked_at)
        self.assertEqual(
            (PasskeyEnrolment.objects.count(), Revision.objects.count()), before
        )

    def test_granted_page_reports_show_report_data_and_support_filters_and_exports(
        self,
    ):
        self.group.permissions.add(
            self.permissions["view_site_history_report"],
            self.permissions["view_aging_pages_report"],
        )
        for route in (
            "wagtailadmin_reports:site_history",
            "wagtailadmin_reports:site_history_results",
            "wagtailadmin_reports:aging_pages",
            "wagtailadmin_reports:aging_pages_results",
        ):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, self.page.title)
        for route in (
            "wagtailadmin_reports:site_history",
            "wagtailadmin_reports:aging_pages",
        ):
            response = self.client.get(reverse(route), {"export": "csv"})
            self.assertEqual(response.status_code, 200)
            self.assertIn("text/csv", response["Content-Type"])
        response = self.client.get(
            reverse("wagtailadmin_reports:site_history"), {"label": "不存在的頁面"}
        )
        self.assertNotContains(response, self.page.title)
        self.assertNotEqual(
            self.client.get(
                reverse("wagtailadmin_pages:edit", args=[self.page.pk])
            ).status_code,
            200,
        )

    @override_settings(WAGTAIL_AGING_PAGES_ENABLED=False)
    def test_disabled_aging_report_stays_unavailable_even_with_permission(self):
        self.group.permissions.add(self.permissions["view_aging_pages_report"])
        self.assertNotIn("aging-pages", self.sidebar_names())
        self.assertEqual(
            self.client.get(reverse("wagtailadmin_reports:aging_pages")).status_code,
            403,
        )

    def test_superuser_keeps_all_report_and_windows_hello_management_actions(self):
        self.client.force_login(self.admin)
        names = self.sidebar_names()
        self.assertTrue({item[2] for item in REPORTS}.issubset(names))
        response = self.client.get(reverse("account_security_passkey_management"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(
            BeautifulSoup(response.content, "html.parser").select_one(
                "form[method=post]"
            )
        )

    def test_report_grant_without_admin_access_cannot_bypass_admin_authentication(self):
        self.group.permissions.set([self.permissions["view_site_history_report"]])
        response = self.client.get(reverse("wagtailadmin_reports:site_history"))
        self.assertEqual(response.status_code, 403)

    def test_native_reports_honor_admin_language_and_disable_caching(self):
        self.group.permissions.add(self.permissions["view_aging_pages_report"])
        profile = UserProfile.get_for_user(self.reader)
        profile.preferred_language = "en"
        profile.save(update_fields=["preferred_language"])
        response = self.client.get(reverse("wagtailadmin_reports:aging_pages"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aging pages")
        self.assertNotContains(response, "久未更新頁面")
        self.assertIn("no-store", response["Cache-Control"])

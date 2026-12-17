import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from bakerydemo.account_security.services import set_user_password


class SecurityPasswordChangeViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="Current-Password-1!",
        )
        self.url = reverse("account_security:password_change")

    def test_anonymous_user_is_sent_to_wagtail_login(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            f"{reverse('wagtailadmin_login')}?next={self.url}",
        )

    def test_wrong_current_password_does_not_change_password(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {
                "old_password": "Wrong-Password-1!",
                "new_password1": "Replacement-Password-2!",
                "new_password2": "Replacement-Password-2!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Current-Password-1!"))

    def test_recent_password_is_rejected(self):
        set_user_password(
            self.user,
            "Temporary-Password-2!",
            must_change_password=True,
        )
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {
                "old_password": "Temporary-Password-2!",
                "new_password1": "Current-Password-1!",
                "new_password2": "Current-Password-1!",
            },
        )

        form_errors = response.context["form"].errors.as_data()
        self.assertEqual(
            form_errors["new_password1"][0].code,
            "password_used_recently",
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Temporary-Password-2!"))

    def test_success_updates_session_and_returns_to_original_admin(self):
        set_user_password(
            self.user,
            "Temporary-Password-2!",
            must_change_password=True,
        )
        self.client.force_login(self.user)
        session = self.client.session
        session["account_security_return_to"] = reverse("admin:index")
        session.save()

        response = self.client.post(
            self.url,
            {
                "old_password": "Temporary-Password-2!",
                "new_password1": "Replacement-Password-3!",
                "new_password2": "Replacement-Password-3!",
            },
        )

        self.assertRedirects(response, reverse("admin:index"))
        self.assertIn("_auth_user_id", self.client.session)
        self.user.refresh_from_db()
        self.assertFalse(self.user.account_security_state.must_change_password)

    def test_wagtail_assets_do_not_replace_admin_return_after_password_change(self):
        set_user_password(
            self.user,
            "Temporary-Password-2!",
            must_change_password=True,
        )
        self.client.force_login(self.user)
        admin_url = reverse("wagtailadmin_home")

        self.client.get(admin_url)
        asset_responses = [
            self.client.get(reverse("wagtailadmin_javascript_catalog")),
            self.client.get(reverse("wagtailadmin_sprite")),
        ]
        response = self.client.post(
            self.url,
            {
                "old_password": "Temporary-Password-2!",
                "new_password1": "Replacement-Password-3!",
                "new_password2": "Replacement-Password-3!",
            },
        )

        self.assertEqual(
            [asset_response.status_code for asset_response in asset_responses],
            [200, 200],
        )
        self.assertRedirects(response, admin_url)

    def test_external_return_url_is_not_used(self):
        self.client.force_login(self.user)
        session = self.client.session
        session["account_security_return_to"] = "https://attacker.example/"
        session.save()

        response = self.client.post(
            self.url,
            {
                "old_password": "Current-Password-1!",
                "new_password1": "Replacement-Password-2!",
                "new_password2": "Replacement-Password-2!",
            },
        )

        self.assertRedirects(response, reverse("wagtailadmin_home"))

    def test_twelve_character_password_without_symbols_can_sign_in_to_admin(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {
                "old_password": "Current-Password-1!",
                "new_password1": "FalconRiver7",
                "new_password2": "FalconRiver7",
            },
        )

        self.assertRedirects(response, reverse("wagtailadmin_home"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("FalconRiver7"))
        self.assertFalse(self.user.account_security_state.must_change_password)

        self.client.logout()
        response = self.client.post(
            reverse("wagtailadmin_login"),
            {"username": self.user.email, "password": "FalconRiver7"},
        )

        self.assertRedirects(response, reverse("wagtailadmin_home"))
        self.assertEqual(self.client.session["_auth_user_id"], str(self.user.pk))

    def test_password_inputs_do_not_render_values(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        content = response.content.decode()
        password_inputs = re.findall(
            r"<input\b[^>]*\btype=[\"']password[\"'][^>]*>",
            content,
            flags=re.IGNORECASE,
        )
        self.assertEqual(len(password_inputs), 3)
        for password_input in password_inputs:
            self.assertNotRegex(password_input, r"\bvalue\s*=")

    def test_password_change_page_lists_all_active_password_rules(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.url,
            HTTP_ACCEPT_LANGUAGE="zh-Hant",
        )

        expected_rules = [
            "你的密碼不能與其他個人資訊太相近。",
            "你的密碼必須包含至少 12 個字元。",
            "請使用至少 12 個字元，並包含英文大寫、英文小寫及數字。",
            "新密碼不能與最近使用的 3 組密碼相同。",
            "你不能使用常見的密碼。",
            "你的密碼不能全都是數字。",
        ]
        for rule in expected_rules:
            with self.subTest(rule=rule):
                self.assertContains(response, rule)
        self.assertNotContains(response, "特殊符號")

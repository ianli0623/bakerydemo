from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from bakerydemo.account_security.models import PasswordHistory, UserSecurityState
from bakerydemo.account_security.services import (
    get_password_expiry_status,
    password_is_expired,
    set_user_password,
)


@override_settings(ACCOUNT_SECURITY_PASSWORD_MAX_AGE_DAYS=90)
class PasswordServiceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="editor", password="Initial-Password-1!"
        )

    def test_external_password_save_records_history_and_requires_change(self):
        self.user.set_password("Temporary-Password-2!")
        self.user.save(update_fields=["password"])

        state = self.user.account_security_state
        self.assertTrue(state.must_change_password)
        self.assertTrue(
            self.user.password_history.filter(
                encoded_password=self.user.password
            ).exists()
        )

    def test_self_service_password_change_clears_flag_and_keeps_three_hashes(self):
        for password in (
            "Second-Password-2!",
            "Third-Password-3!",
            "Fourth-Password-4!",
        ):
            set_user_password(self.user, password, must_change_password=False)

        state_from_database = UserSecurityState.objects.get(user=self.user)
        self.assertFalse(state_from_database.must_change_password)
        self.assertFalse(self.user.account_security_state.must_change_password)
        self.assertEqual(self.user.password_history.count(), 3)

    def test_password_expires_at_the_90_day_boundary(self):
        state = self.user.account_security_state
        now = timezone.now()
        state.password_changed_at = now - timedelta(days=90)
        state.must_change_password = False
        state.save()

        self.assertTrue(password_is_expired(self.user, at=now))

    @override_settings(
        ACCOUNT_SECURITY_PASSWORD_MAX_AGE_BY_EMAIL={"admin@example.com": 365}
    )
    def test_account_override_extends_expiry_without_rewriting_password_history(self):
        self.user.email = "Admin@Example.com"
        changed_at = timezone.now() - timedelta(days=100)
        state = self.user.account_security_state
        state.password_changed_at = changed_at
        state.must_change_password = False
        state.save()
        original_hash = self.user.password
        original_history = list(self.user.password_history.values_list("pk", flat=True))
        original_updated_at = state.updated_at

        status = get_password_expiry_status(
            self.user, at=changed_at + timedelta(days=100)
        )

        self.assertEqual(status.expires_at, changed_at + timedelta(days=365))
        self.assertEqual(status.remaining_days, 265)
        self.assertFalse(
            password_is_expired(self.user, at=changed_at + timedelta(days=364))
        )
        self.assertTrue(
            password_is_expired(self.user, at=changed_at + timedelta(days=365))
        )
        self.user.refresh_from_db()
        state.refresh_from_db()
        self.assertEqual(self.user.password, original_hash)
        self.assertEqual(state.password_changed_at, changed_at)
        self.assertEqual(state.updated_at, original_updated_at)
        self.assertFalse(state.must_change_password)
        self.assertEqual(
            list(self.user.password_history.values_list("pk", flat=True)),
            original_history,
        )

    @override_settings(
        ACCOUNT_SECURITY_PASSWORD_MAX_AGE_BY_EMAIL={"admin@example.com": 365}
    )
    def test_account_override_does_not_extend_another_users_password(self):
        self.user.email = "editor@example.com"
        changed_at = self.user.account_security_state.password_changed_at
        status = get_password_expiry_status(self.user, at=changed_at)
        self.assertEqual(status.expires_at, changed_at + timedelta(days=90))

    def test_invalid_account_overrides_fall_back_to_the_system_policy(self):
        self.user.email = "admin@example.com"
        changed_at = self.user.account_security_state.password_changed_at
        for value in (None, 0, -1, True, "365"):
            with (
                self.subTest(value=value),
                override_settings(
                    ACCOUNT_SECURITY_PASSWORD_MAX_AGE_BY_EMAIL={
                        "admin@example.com": value
                    }
                ),
            ):
                status = get_password_expiry_status(self.user, at=changed_at)
                self.assertEqual(status.expires_at, changed_at + timedelta(days=90))

    def test_password_expiry_warning_starts_with_30_days_remaining(self):
        now = timezone.now()
        state = self.user.account_security_state
        state.password_changed_at = now - timedelta(days=60)
        state.must_change_password = False
        state.save()

        status = get_password_expiry_status(self.user, at=now)

        self.assertEqual(status.expires_at, now + timedelta(days=30))
        self.assertEqual(status.remaining_days, 30)
        self.assertEqual(status.warning_level, "warning")

    def test_password_expiry_warning_becomes_critical_with_7_days_remaining(self):
        now = timezone.now()
        state = self.user.account_security_state
        state.password_changed_at = now - timedelta(days=83)
        state.must_change_password = False
        state.save()

        status = get_password_expiry_status(self.user, at=now)

        self.assertEqual(status.remaining_days, 7)
        self.assertEqual(status.warning_level, "critical")

    def test_history_failure_rolls_back_password(self):
        original_hash = self.user.password
        with patch(
            "bakerydemo.account_security.services.PasswordHistory.objects.create",
            side_effect=RuntimeError("history unavailable"),
        ):
            with self.assertRaises(RuntimeError):
                set_user_password(
                    self.user,
                    "Replacement-Password-2!",
                    must_change_password=False,
                )

        self.user.refresh_from_db()
        self.assertEqual(self.user.password, original_hash)

    def test_unusable_password_is_not_added_to_history(self):
        self.user.set_unusable_password()
        self.user.save(update_fields=["password"])

        self.assertFalse(
            PasswordHistory.objects.filter(
                user=self.user, encoded_password=self.user.password
            ).exists()
        )

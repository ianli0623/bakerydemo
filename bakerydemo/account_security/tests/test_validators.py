from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AdminPasswordChangeForm, SetPasswordForm
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from bakerydemo.account_security.models import PasswordHistory
from bakerydemo.account_security.validators import (
    PasswordComplexityValidator,
    PasswordHistoryValidator,
)


class PasswordComplexityValidatorTests(TestCase):
    def test_requires_each_character_class(self):
        invalid_passwords = {
            "short": "Aa1!short",
            "uppercase": "lowercase-123!",
            "lowercase": "UPPERCASE-123!",
            "number": "NoNumbersHere!",
        }
        validator = PasswordComplexityValidator()

        for expected_code, password in invalid_passwords.items():
            with self.subTest(expected_code=expected_code):
                with self.assertRaises(ValidationError) as error:
                    validator.validate(password)
                self.assertIn(
                    expected_code,
                    {item.code for item in error.exception.error_list},
                )

    def test_accepts_a_valid_password(self):
        PasswordComplexityValidator().validate("Valid-Password-1!")

    def test_accepts_twelve_characters_without_symbols(self):
        PasswordComplexityValidator().validate("FalconRiver7")

    def test_rejects_eleven_characters_with_all_required_character_classes(self):
        with self.assertRaises(ValidationError) as error:
            PasswordComplexityValidator().validate("FalconRive7")

        self.assertEqual([item.code for item in error.exception.error_list], ["short"])


class PasswordResetComplexityTests(SimpleTestCase):
    form_fields = (
        (SetPasswordForm, "new_password1", "new_password2"),
        (AdminPasswordChangeForm, "password1", "password2"),
    )

    def test_password_reset_forms_accept_twelve_characters_without_symbols(self):
        user = get_user_model()(username="operator", email="operator@example.com")
        for form_class, first, second in self.form_fields:
            with self.subTest(form=form_class.__name__):
                form = form_class(user, {first: "FalconRiver7", second: "FalconRiver7"})

                self.assertTrue(form.is_valid(), form.errors)

    def test_password_reset_forms_enforce_length_and_required_character_classes(self):
        user = get_user_model()(username="operator", email="operator@example.com")
        invalid_passwords = {
            "short": "FalconRive7",
            "uppercase": "lowercase-123!",
            "lowercase": "UPPERCASE-123!",
            "number": "NoNumbersHere!",
        }
        for form_class, first, second in self.form_fields:
            for code, password in invalid_passwords.items():
                with self.subTest(form=form_class.__name__, rule=code):
                    form = form_class(user, {first: password, second: password})

                    self.assertFalse(form.is_valid())
                    self.assertIn(
                        code,
                        {
                            error.code
                            for errors in form.errors.as_data().values()
                            for error in errors
                        },
                    )


class PasswordHistoryValidatorTests(TestCase):
    def test_rejects_any_of_the_three_most_recent_passwords(self):
        user = get_user_model().objects.create_user(username="editor")
        for password in (
            "History-One-1!",
            "History-Two-2!",
            "History-Three-3!",
        ):
            PasswordHistory.objects.create(
                user=user, encoded_password=make_password(password)
            )

        with self.assertRaises(ValidationError) as error:
            PasswordHistoryValidator().validate("History-Two-2!", user)

        self.assertIn(
            "password_used_recently",
            {item.code for item in error.exception.error_list},
        )

    def test_ignores_a_fourth_older_password(self):
        user = get_user_model().objects.create_user(username="editor")
        PasswordHistory.objects.create(
            user=user, encoded_password=make_password("Old-Enough-Password-1!")
        )
        for password in (
            "Recent-One-1!",
            "Recent-Two-2!",
            "Recent-Three-3!",
        ):
            PasswordHistory.objects.create(
                user=user, encoded_password=make_password(password)
            )

        PasswordHistoryValidator().validate("Old-Enough-Password-1!", user)

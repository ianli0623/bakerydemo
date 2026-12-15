import secrets
import string

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import (
    password_validators_help_text_html,
    validate_password,
)
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from wagtail.admin.forms.auth import LoginForm as WagtailLoginForm
from wagtail.users.forms import UserCreationForm, UserEditForm

from .authentication import normalize_account_email
from .content_roles import CONTENT_ROLES, SUPERVISOR
from .services import set_user_password

GENERIC_LOGIN_ERROR = _(
    "The email address or password is incorrect, or this account is temporarily unavailable."
)

TEMPORARY_PASSWORD_LENGTH = 20
TEMPORARY_PASSWORD_SYMBOLS = "!@#$%^*-_=+"


class AccountAliasForm(forms.ModelForm):
    email = forms.EmailField(
        label=_("Email (account ID)"),
        required=False,
        disabled=True,
        help_text=_(
            "This field is for display only. Contact an administrator to change it."
        ),
    )

    class Meta:
        model = get_user_model()
        fields = ["username"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["email"] = self.instance.email
        self.fields["username"].label = _("Alias / display name")
        self.fields["username"].help_text = _(
            "Used only for display. Sign-in uses the email account ID."
        )


def generate_temporary_password(user):
    character_groups = (
        string.ascii_uppercase,
        string.ascii_lowercase,
        string.digits,
        TEMPORARY_PASSWORD_SYMBOLS,
    )
    alphabet = "".join(character_groups)
    random_source = secrets.SystemRandom()

    while True:
        characters = [secrets.choice(group) for group in character_groups]
        characters.extend(
            secrets.choice(alphabet)
            for _ in range(TEMPORARY_PASSWORD_LENGTH - len(character_groups))
        )
        random_source.shuffle(characters)
        password = "".join(characters)
        try:
            validate_password(password, user=user)
        except ValidationError:
            continue
        return password


class SingleRoleSelect(forms.Select):
    """A single-choice UI that retains forged repeated values for validation."""

    def value_from_datadict(self, data, files, name):
        if hasattr(data, "getlist"):
            values = data.getlist(name)
        else:
            value = data.get(name, [])
            values = value if isinstance(value, (list, tuple)) else [value]
        return [value for value in values if value not in ("", None)]


class AccountIdentityFormMixin:
    duplicate_email_message = _("A user with this email address already exists.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = _("Alias / display name")
        self.fields["username"].help_text = _(
            "Used only for display. Sign-in uses the email account ID."
        )
        self.fields["email"].label = _("Email (account ID)")
        self.fields["email"].widget = forms.EmailInput(
            attrs={"autocomplete": "username"}
        )
        self.fields.pop("first_name", None)
        self.fields.pop("last_name", None)
        self.fields["groups"].widget = SingleRoleSelect(
            choices=[("", "請選擇工作角色"), *self.fields["groups"].choices]
        )
        self.fields["groups"].label = "工作角色"
        self.fields[
            "groups"
        ].help_text = (
            "Developer：可編輯全部頁面；Supervisor：僅可查看及預覽。請擇一指派。"
        )

    def clean_email(self):
        email = normalize_account_email(self.cleaned_data["email"])
        users = self._meta.model._default_manager.filter(email__iexact=email)
        if self.instance.pk:
            users = users.exclude(pk=self.instance.pk)
        if users.exists():
            raise ValidationError(
                self.duplicate_email_message,
                code="duplicate_email",
            )
        return email

    def clean(self):
        cleaned_data = super().clean()
        groups = cleaned_data.get("groups")
        role_names = (
            set(groups.values_list("name", flat=True)) if groups is not None else set()
        )
        if len(role_names.intersection(CONTENT_ROLES)) > 1:
            self.add_error(
                "groups",
                ValidationError(
                    "Developer 與 Supervisor 只能擇一，請選擇此帳號的工作角色。",
                    code="conflicting_content_roles",
                ),
            )
        elif SUPERVISOR in role_names and cleaned_data.get(
            "is_superuser", self.instance.is_superuser
        ):
            self.add_error(
                "groups",
                ValidationError(
                    "Supervisor 為唯讀角色，不能同時啟用管理員權限。",
                    code="supervisor_administrator",
                ),
            )
        elif (
            groups is not None
            and not groups
            and not cleaned_data.get("is_superuser", self.instance.is_superuser)
        ):
            self.add_error(
                "groups",
                ValidationError(
                    _("Select at least one group or grant administrator access."),
                    code="required_role",
                ),
            )
        return cleaned_data


class TemporaryPasswordUserCreationForm(AccountIdentityFormMixin, UserCreationForm):
    AUTHENTICATION_METHOD_WINDOWS_HELLO = "windows_hello"
    AUTHENTICATION_METHOD_TEMPORARY_PASSWORD = "temporary_password"

    authentication_method = forms.ChoiceField(
        label=_("Authentication method"),
        choices=(
            (
                AUTHENTICATION_METHOD_WINDOWS_HELLO,
                _("Windows Hello (passwordless)"),
            ),
            (
                AUTHENTICATION_METHOD_TEMPORARY_PASSWORD,
                _("Temporary password"),
            ),
        ),
        initial=AUTHENTICATION_METHOD_WINDOWS_HELLO,
    )

    def __init__(self, *args, **kwargs):
        self.for_user = kwargs.pop("for_user", None)
        super().__init__(*args, **kwargs)
        del self.fields["password1"]
        del self.fields["password2"]
        if not self.for_user or not self.for_user.is_superuser:
            self.fields["authentication_method"].choices = (
                (
                    self.AUTHENTICATION_METHOD_TEMPORARY_PASSWORD,
                    _("Temporary password"),
                ),
            )
            self.fields[
                "authentication_method"
            ].initial = self.AUTHENTICATION_METHOD_TEMPORARY_PASSWORD

    def save(self, commit=True):
        user = forms.ModelForm.save(self, commit=False)
        user.is_staff = True
        authentication_method = self.cleaned_data["authentication_method"]
        self.temporary_password = None
        if authentication_method == self.AUTHENTICATION_METHOD_WINDOWS_HELLO:
            user.set_unusable_password()
        else:
            self.temporary_password = generate_temporary_password(user)
            user.set_password(self.temporary_password)

        if commit:
            user.save()
            self.save_m2m()
        return user


class SecureUserEditForm(AccountIdentityFormMixin, UserEditForm):
    pass


class EmailLoginFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = _("Email")
        self.fields["username"].widget = forms.EmailInput(
            attrs={
                "autocomplete": "username",
                "autofocus": "",
                "placeholder": _("Enter your email address"),
            }
        )


class SecurityAdminAuthenticationForm(EmailLoginFormMixin, AuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": GENERIC_LOGIN_ERROR,
        "inactive": GENERIC_LOGIN_ERROR,
    }


class SecurityWagtailLoginForm(EmailLoginFormMixin, WagtailLoginForm):
    error_messages = {
        **WagtailLoginForm.error_messages,
        "invalid_login": GENERIC_LOGIN_ERROR,
        "inactive": GENERIC_LOGIN_ERROR,
    }


class SecurityPasswordChangeForm(forms.Form):
    old_password = forms.CharField(
        label=_("Current password"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    new_password1 = forms.CharField(
        label=_("New password"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    new_password2 = forms.CharField(
        label=_("Confirm new password"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].help_text = password_validators_help_text_html()

    def clean_old_password(self):
        value = self.cleaned_data["old_password"]
        if not self.user.check_password(value):
            raise ValidationError(
                _("The current password is incorrect."),
                code="invalid",
            )
        return value

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("new_password1")
        password2 = cleaned_data.get("new_password2")
        if password1 and password2 and password1 != password2:
            self.add_error(
                "new_password2",
                _("The two password fields did not match."),
            )
        elif password1:
            try:
                validate_password(password1, user=self.user)
            except ValidationError as error:
                self.add_error("new_password1", error)
        return cleaned_data

    def save(self):
        return set_user_password(
            self.user,
            self.cleaned_data["new_password1"],
            must_change_password=False,
        )

from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    """Sign-up with email, public username and password."""

    class Meta:
        model = User
        fields = ("email", "username")
        help_texts = {
            "email": "You will sign in with this. It is never shown publicly.",
            "username": "Your public name, shown wherever you are credited.",
        }
        # Deleted accounts keep their username reserved; the message never says so.
        error_messages = {"username": {"unique": "This username is already in use."}}

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            self.add_error(
                "email",
                "This email address is already in use. "
                "If this is your account, contact an Archivist.",
            )
        return email


class AccountSettingsForm(forms.ModelForm):
    """Change the public username and the login email.

    A new email needs the current password, so someone using an unattended
    session cannot take the account over.
    """

    current_password = forms.CharField(
        label="Current password",
        required=False,
        strip=False,
        widget=forms.PasswordInput,
        help_text="Needed only when you change your email address.",
    )

    class Meta:
        model = User
        fields = ("username", "email")
        help_texts = SignUpForm.Meta.help_texts
        error_messages = SignUpForm.Meta.error_messages

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email address is already in use.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        if email and email != self.instance.email:
            password = cleaned_data.get("current_password")
            if not password:
                self.add_error(
                    "current_password", "Enter your current password to change your email."
                )
            elif not self.instance.check_password(password):
                self.add_error("current_password", "Your current password is incorrect.")
        return cleaned_data

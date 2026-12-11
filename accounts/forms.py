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

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            self.add_error(
                "email",
                "This email address is already in use. "
                "If this is your account, contact an Archivist.",
            )
        return email

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the initial superuser from deployment environment variables."

    def handle(self, *args, **options):
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
        if password is None:
            self.stderr.write(
                self.style.WARNING(
                    "DJANGO_SUPERUSER_PASSWORD is not set; skipping admin bootstrap."
                )
            )
            return
        if not password:
            raise CommandError("DJANGO_SUPERUSER_PASSWORD must not be empty.")

        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "admin").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        if not username:
            raise CommandError("DJANGO_SUPERUSER_USERNAME must not be empty.")

        user_model = get_user_model()
        username_field = user_model.USERNAME_FIELD
        existing_user = user_model._default_manager.filter(
            **{username_field: username}
        ).first()
        if existing_user:
            if not existing_user.is_superuser:
                raise CommandError(
                    "The configured admin username already belongs to a non-superuser."
                )
            self.stdout.write("Bootstrap superuser already exists; leaving it unchanged.")
            return

        candidate = user_model(**{username_field: username}, email=email)
        try:
            validate_password(password, candidate)
        except ValidationError as error:
            raise CommandError("; ".join(error.messages)) from error

        user_model._default_manager.create_superuser(
            username=username,
            email=email,
            password=password,
        )
        self.stdout.write(self.style.SUCCESS("Initial superuser created."))

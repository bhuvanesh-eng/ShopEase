import os

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = "Update or create the ShopEase admin account"

    def handle(self, *args, **kwargs):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        old_username = os.environ.get("DJANGO_SUPERUSER_OLD_USERNAME")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

        if not all([username, email, password]):
            self.stdout.write("Admin credentials missing. Skipping.")
            return

        User = get_user_model()

        # Prefer the requested username if it already exists.
        user = User.objects.filter(username=username).first()

        # Otherwise, find the old account to rename.
        if not user and old_username:
            user = User.objects.filter(username=old_username).first()

        if user:
            user.username = username
            user.email = email
            user.is_staff = True
            user.is_superuser = True
            user.set_password(password)
            user.save()

            self.stdout.write(
                self.style.SUCCESS("ShopEase admin account updated!")
            )
        else:
            User.objects.create_superuser(
                username=username,
                email=email,
                password=password,
            )

            self.stdout.write(
                self.style.SUCCESS("ShopEase admin account created!")
            )
import os

from django.core.management.base import BaseCommand, CommandError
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

        user = User.objects.filter(username=old_username).first() if old_username else None

        if not user:
            user = User.objects.filter(username=username).first()

        if user:
            if User.objects.filter(username=username).exclude(pk=user.pk).exists():
                raise CommandError("The new username is already taken.")

            user.username = username
            user.email = email
            user.is_staff = True
            user.is_superuser = True
            user.set_password(password)
            user.save()

            self.stdout.write(self.style.SUCCESS("Admin account updated!"))
        else:
            User.objects.create_superuser(
                username=username,
                email=email,
                password=password,
            )
            self.stdout.write(self.style.SUCCESS("Admin account created!"))
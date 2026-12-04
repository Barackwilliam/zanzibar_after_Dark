"""
Tengeneza akaunti ya admin wa portal kutoka env (ADMIN_EMAIL, ADMIN_PASSWORD), kwa host zisizo na shell
(Render free). Haibadilishi akaunti iliyopo, kwa hiyo password ikibadilishwa kwenye portal inabaki.
"""

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Tengeneza superuser kutoka ADMIN_EMAIL/ADMIN_PASSWORD kama hayupo."

    def handle(self, *args, **options):
        email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD", "")
        User = get_user_model()
        if not email:
            self.stdout.write("ADMIN_EMAIL haijawekwa: admin hajatengenezwa.")
            return
        if User.objects.filter(username=email).exists():
            self.stdout.write("Admin yupo tayari: hakuna kilichobadilishwa.")
            return
        if not password:
            raise CommandError("ADMIN_PASSWORD inahitajika ili kutengeneza admin wa kwanza.")
        validate_password(password)
        User.objects.create_superuser(username=email, email=email, password=password)
        self.stdout.write(self.style.SUCCESS(f"Admin {email} ametengenezwa."))

import io
import os

from django.test import TestCase


class HealthzTests(TestCase):
    def test_healthz_reports_database_ok(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": True})

    def test_healthz_rejects_post(self):
        self.assertEqual(self.client.post("/healthz").status_code, 405)


class DeployCommandsTests(TestCase):
    def test_ensure_admin_creates_once_and_never_resets_password(self):
        from unittest import mock

        from django.contrib.auth import get_user_model
        from django.core.management import call_command

        env = {"ADMIN_EMAIL": "Boss@Example.com", "ADMIN_PASSWORD": "Strong-Pass-123"}
        with mock.patch.dict(os.environ, env):
            call_command("ensure_admin", stdout=io.StringIO())
        user = get_user_model().objects.get(username="boss@example.com")
        self.assertTrue(user.is_staff and user.is_superuser)
        user.set_password("Changed-In-Portal-9")
        user.save()
        with mock.patch.dict(os.environ, {**env, "ADMIN_PASSWORD": "Other-Pass-456"}):
            call_command("ensure_admin", stdout=io.StringIO())
        user.refresh_from_db()
        self.assertTrue(user.check_password("Changed-In-Portal-9"))

    def test_seed_once_does_not_restore_edited_services(self):
        from django.core.management import call_command

        from apps.catalog.models import Category

        call_command("seed_demo", "--no-hotels", "--once", stdout=io.StringIO())
        # maelezo ya kurasa za huduma yanajazwa ili mteja ayakute kwenye portal
        # Safari Blue imehamishwa kwenye "Zanzibar Tours" (tours 9) lakini maelezo yake yamebaki
        safari_blue = Category.objects.get(slug="zanzibar-tours").experiences.get(slug="safari-blue-paradise")
        self.assertIn("Menai Bay", safari_blue.story)
        self.assertIn("Morning | ", safari_blue.itinerary)
        # packages 5 za safari, ngazi 3, bei 75 (5 x watu 5 x ngazi 3)
        from apps.catalog.models import Price

        safari = Category.objects.get(slug="safari")
        self.assertEqual(safari.experiences.count(), 6)  # packages 5 + Mikumi Safari (tour)
        self.assertEqual(Price.objects.count(), 75)
        self.assertIn("30% deposit", safari.faq)
        self.assertIn("no show: no refund", safari.faq)
        self.assertEqual(safari.experiences.exclude(route="").count(), 5)  # njia za live route
        from apps.catalog.models import PriceLevel
        self.assertEqual(list(PriceLevel.objects.values_list("name", flat=True)), ["Budget", "Middle", "Luxury"])
        count = Category.objects.count()
        Category.objects.order_by("sort_order").first().delete()
        call_command("seed_demo", "--no-hotels", "--once", stdout=io.StringIO())
        self.assertEqual(Category.objects.count(), count - 1)

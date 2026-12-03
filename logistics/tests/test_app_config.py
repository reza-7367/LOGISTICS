from django.apps import apps
from django.test import SimpleTestCase


class LogisticsAppRegistrationTests(SimpleTestCase):
    def test_logistics_app_is_registered_once(self):
        config = apps.get_app_config("logistics")

        self.assertEqual(config.name, "logistics")
        self.assertEqual(config.label, "logistics")
        self.assertEqual(config.default_auto_field, "django.db.models.BigAutoField")

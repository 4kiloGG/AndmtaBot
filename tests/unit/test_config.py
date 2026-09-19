from os import environ
from unittest import TestCase
from unittest.mock import patch

from app.config import Settings


class SettingsTests(TestCase):
    def test_settings_defaults_are_development_friendly(self) -> None:
        with patch.dict(environ, {}, clear=True):
            settings = Settings.from_env()

        self.assertEqual(settings.app_name, "AndmtaBot")
        self.assertEqual(settings.environment, "local")
        self.assertEqual(settings.api_v1_prefix, "/api/v1")

    def test_settings_read_prefixed_environment(self) -> None:
        env = {
            "ANDMTABOT_APP_NAME": "Test Bot",
            "ANDMTABOT_ENVIRONMENT": "test",
            "ANDMTABOT_DEBUG": "true",
        }
        with patch.dict(environ, env, clear=True):
            settings = Settings.from_env()

        self.assertEqual(settings.app_name, "Test Bot")
        self.assertEqual(settings.environment, "test")
        self.assertIs(settings.debug, True)

import os
import sys
import unittest


class BotEnvAuthTest(unittest.TestCase):
    def setUp(self):
        os.environ["BOT_USERNAME"] = "official"
        os.environ["BOT_PASSWORD"] = "env-secret"
        os.environ.pop("USERNAME", None)
        os.environ.pop("PASSWORD", None)
        sys.modules.pop("bot", None)

    def test_env_credentials_are_used_and_enforced(self):
        import bot

        self.assertEqual(bot.get_configured_credentials(), ("official", "env-secret"))
        self.assertTrue(bot.is_authorized_client_credentials("official", "env-secret"))
        self.assertFalse(bot.is_authorized_client_credentials("official", "wrong"))
        self.assertFalse(bot.is_authorized_client_credentials("someone-else", "env-secret"))

    def test_missing_env_credentials_are_rejected(self):
        os.environ.pop("BOT_USERNAME", None)
        os.environ.pop("BOT_PASSWORD", None)
        os.environ.pop("BOT_USER", None)
        os.environ.pop("BOT_PASS", None)
        os.environ.pop("username", None)
        os.environ.pop("password", None)
        os.environ.pop("USERNAME", None)
        os.environ.pop("PASSWORD", None)
        os.environ["username"] = ""
        os.environ["password"] = ""
        os.environ["USERNAME"] = ""
        os.environ["PASSWORD"] = ""
        sys.modules.pop("bot", None)
        import bot

        self.assertEqual(bot.get_configured_credentials(), ("", ""))
        self.assertFalse(bot.is_authorized_client_credentials("anything", "anything"))


if __name__ == "__main__":
    unittest.main()

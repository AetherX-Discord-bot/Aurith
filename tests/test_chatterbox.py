import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dependants.chatterbox import merge_profile_fields
from commands.chatterbox import _identity_from_row


class ChatterboxMergeTests(unittest.TestCase):
    def test_merge_profile_fields_prefers_chatterbox_values(self):
        current = {
            "bio": "Aurith bio",
            "display": "",
            "friend_code_3ds": None,
            "messages_sent": 5,
            "chatterbox_username": None,
        }
        chatterbox = {
            "bio": "Chatterbox bio",
            "display": "Chatterbox user",
            "friend_code_3ds": "123456789012",
            "messages_sent": 42,
            "chatterbox_username": "cb_user",
        }

        merged = merge_profile_fields(current, chatterbox, prefer_chatterbox=True)

        self.assertEqual(merged["bio"], "Chatterbox bio")
        self.assertEqual(merged["display"], "Chatterbox user")
        self.assertEqual(merged["friend_code_3ds"], "123456789012")
        self.assertEqual(merged["messages_sent"], 42)
        self.assertEqual(merged["chatterbox_username"], "cb_user")

    def test_identity_prefers_chatterbox_username(self):
        row = (1, "auc_user", "discord_user", "cb_user", "bio", "display", "123456789012", 7, 0, None, None)
        self.assertEqual(_identity_from_row(row), "cb_user")


if __name__ == "__main__":
    unittest.main()

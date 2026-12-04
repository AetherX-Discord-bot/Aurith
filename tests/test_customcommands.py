import asyncio
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from unittest.mock import AsyncMock, patch

from plugins import customcommands


class CustomCommandsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.db_path_patch = patch.object(
            customcommands, "DB_PATH", os.path.join(self.tempdir.name, "database.db")
        )
        self.db_path_patch.start()
        self.addCleanup(self.db_path_patch.stop)
        customcommands.start()

    def test_start_creates_table_and_is_idempotent(self):
        customcommands.start()
        with closing(sqlite3.connect(customcommands.DB_PATH)) as conn:
            columns = conn.execute("PRAGMA table_info(custom_commands)").fetchall()
        self.assertEqual(
            [column[1] for column in columns], ["name", "response", "created_by"]
        )

    async def test_add_and_invoke_custom_command(self):
        with (
            patch.object(customcommands, "check_user", return_value={"banned": False}),
            patch.object(customcommands, "reply", new_callable=AsyncMock) as mock_reply,
        ):
            customcommands.handle_message(
                "/custom add greeting Hello there!", {"username": "alice"}
            )
            await asyncio.sleep(0)
            mock_reply.assert_awaited_once_with("Custom command !greeting created.")

            mock_reply.reset_mock()
            customcommands.handle_message("!GREETING", {"username": "alice"})
            await asyncio.sleep(0)
            mock_reply.assert_awaited_once_with("Hello there!")

    async def test_only_creator_can_delete_custom_command(self):
        with (
            patch.object(customcommands, "check_user", return_value={"banned": False}),
            patch.object(customcommands, "reply", new_callable=AsyncMock) as mock_reply,
        ):
            customcommands.handle_message(
                "/custom add welcome Welcome!", {"username": "alice"}
            )
            await asyncio.sleep(0)

            mock_reply.reset_mock()
            customcommands.handle_message("/custom delete welcome", {"username": "bob"})
            await asyncio.sleep(0)
            mock_reply.assert_awaited_once_with(
                "That command does not exist or you did not create it."
            )

            with closing(sqlite3.connect(customcommands.DB_PATH)) as conn:
                exists = conn.execute(
                    "SELECT 1 FROM custom_commands WHERE name = ?", ("welcome",)
                ).fetchone()
            self.assertIsNotNone(exists)


if __name__ == "__main__":
    unittest.main()

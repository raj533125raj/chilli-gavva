"""V6-J-1: the door bell step saves the database a second time only when it wrote something new."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import deploy_worker
import guardrails


class OneSave(unittest.TestCase):
    def run_step(self, result, writes=None):
        def step(persist=None):
            with deploy_worker.connect() as conn:
                deploy_worker.put(conn, "status", result)
                if writes:
                    deploy_worker.put(conn, *writes)
            return result
        with mock.patch.object(deploy_worker, "persist_private_db") as saved, mock.patch.object(deploy_worker, "deploy", step), mock.patch("builtins.print"):
            self.assertEqual(deploy_worker.main(), 0)
        return saved.call_count

    def test_the_same_answer_is_not_saved_again(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(guardrails, "DB_PATH", str(Path(folder) / "robot.db")), \
                mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "DB_KEY": "made-up"}):
            self.assertEqual(self.run_step("permission_needed"), 1)          # new: saved
            self.assertEqual(self.run_step("permission_needed"), 0)          # the same half an hour later
            self.assertEqual(self.run_step("permission_needed", ("note", 7)), 1)
            self.assertEqual(self.run_step("updated"), 1)
            self.assertEqual(self.run_step("latest"), 0)


if __name__ == "__main__":
    unittest.main()

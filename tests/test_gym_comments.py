import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from todoist_automation import config
from todoist_automation.api.todoist_client import TodoistFunctions
from todoist_automation.daily_tasks import gym_comments


class FakeTodoist:
    def __init__(self, comments, completions):
        self.comments = comments
        self.completions = completions
        self.updated_comments = []

    def get_comments(self, task_id):
        return self.comments[task_id]

    def get_last_completion(self, task_id):
        return self.completions[task_id]

    def update_comment(self, comment_id, content):
        self.updated_comments.append((comment_id, content))


class GymCommentSyncTests(unittest.TestCase):
    def setUp(self):
        self.original_ids = (
            config.GYM_BACK_TASK_ID,
            config.GYM_CHEST_TASK_ID,
            config.GYM_LEGS_TASK_ID,
            config.GYM_SHOULDERS_TASK_ID,
        )
        config.GYM_BACK_TASK_ID = "back"
        config.GYM_CHEST_TASK_ID = "chest"
        config.GYM_LEGS_TASK_ID = "legs"
        config.GYM_SHOULDERS_TASK_ID = "shoulders"

    def tearDown(self):
        (
            config.GYM_BACK_TASK_ID,
            config.GYM_CHEST_TASK_ID,
            config.GYM_LEGS_TASK_ID,
            config.GYM_SHOULDERS_TASK_ID,
        ) = self.original_ids

    @staticmethod
    def comment(comment_id, content):
        return SimpleNamespace(id=comment_id, content=content)

    def test_updates_old_comment_in_place_from_newer_workout(self):
        tf = FakeTodoist(
            comments={
                "back": [self.comment("back-biceps", "## Bíceps\n\n- Curl: 10 kg")],
                "chest": [self.comment("chest-triceps", "## Tríceps\n\n- Pushdown: 15 kg")],
                "shoulders": [
                    self.comment("shoulder-biceps", "## Bíceps\n\n- Curl: 8 kg"),
                    self.comment("shoulder-triceps", "## Tríceps\n\n- Pushdown: 12 kg"),
                ],
            },
            completions={
                "back": "2026-12-20T10:00:00Z",
                "chest": "2026-12-22T10:00:00Z",
                "shoulders": "2026-12-21T10:00:00Z",
            },
        )

        messages = gym_comments.sync_gym_comments(tf)

        self.assertEqual(
            tf.updated_comments,
            [
                ("back-biceps", "## Bíceps\n\n- Curl: 8 kg"),
                ("shoulder-triceps", "## Tríceps\n\n- Pushdown: 15 kg"),
            ],
        )
        self.assertEqual(len(messages), 2)

    def test_skips_when_completion_dates_are_tied(self):
        tf = FakeTodoist(
            comments={
                "back": [self.comment("back-biceps", "## Bíceps\n\n- Curl: 10 kg")],
                "chest": [self.comment("chest-triceps", "## Tríceps\n\n- Pushdown: 15 kg")],
                "shoulders": [
                    self.comment("shoulder-biceps", "## Bíceps\n\n- Curl: 8 kg"),
                    self.comment("shoulder-triceps", "## Tríceps\n\n- Pushdown: 12 kg"),
                ],
            },
            completions={
                "back": datetime(2026, 12, 20, tzinfo=timezone.utc),
                "chest": "2026-12-20T00:00:00Z",
                "shoulders": "2026-12-20T00:00:00+00:00",
            },
        )

        messages = gym_comments.sync_gym_comments(tf)

        self.assertEqual(tf.updated_comments, [])
        self.assertEqual(len(messages), 2)
        self.assertTrue(all("tied" in message for message in messages))

    def test_reports_missing_or_ambiguous_muscle_comments(self):
        tf = FakeTodoist(
            comments={
                "back": [self.comment("back-biceps", "## Bíceps\n\n- Curl: 10 kg")],
                "chest": [self.comment("chest-triceps", "## Tríceps\n\n- Pushdown: 15 kg")],
                "shoulders": [
                    self.comment("shoulder-biceps", "## Bíceps\n\n- Curl: 8 kg"),
                    self.comment("shoulder-biceps-duplicate", "## Bíceps\n\n- Curl: 9 kg"),
                ],
            },
            completions={},
        )

        messages = gym_comments.sync_gym_comments(tf)

        self.assertEqual(tf.updated_comments, [])
        self.assertEqual(len(messages), 2)
        self.assertTrue(any("found 1 and 2" in message for message in messages))
        self.assertTrue(any("found 1 and 0" in message for message in messages))

    def test_requires_an_exact_markdown_heading(self):
        comments = [
            self.comment("other-title", "## Bíceps y tríceps\n\n- Curl: 10 kg"),
            self.comment("mention-only", "Entrenamiento Bíceps\n\n- Curl: 10 kg"),
            self.comment("exact-heading", "## Bíceps\n\n### Mancuernas\n\n- Curl: 10 kg"),
        ]

        matches = gym_comments._find_muscle_comment(comments, "Bíceps")

        self.assertEqual([comment.id for comment in matches], ["exact-heading"])


class TodoistCommentUpdateTests(unittest.TestCase):
    @patch("todoist_automation.api.todoist_client.requests.post")
    def test_updates_comment_through_todoist_api(self, post):
        response = Mock()
        response.json.return_value = {"id": "comment-id", "content": "Bíceps\ncurl 10 kg"}
        post.return_value = response
        client = TodoistFunctions.__new__(TodoistFunctions)
        client.api_token = ""

        updated_comment = client.update_comment("comment-id", "Bíceps\ncurl 10 kg")

        self.assertEqual(updated_comment, response.json.return_value)
        post.assert_called_once_with(
            "https://api.todoist.com/api/v1/comments/comment-id",
            headers={"Authorization": "Bearer "},
            json={"content": "Bíceps\ncurl 10 kg"},
            timeout=15,
        )
        response.raise_for_status.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()

from datetime import datetime, timezone
import re

from todoist_automation import config

_MARKDOWN_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")


def _parse_completion(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value


def _find_muscle_comment(comments, muscle):
    matches = [
        comment for comment in comments
        if any(
            (heading := _MARKDOWN_HEADING.fullmatch(line)) is not None
            and heading.group(1).strip().casefold() == muscle.casefold()
            for line in comment.content.splitlines()
        )
    ]
    return matches


def sync_gym_comments(tf):
    """Copy the most recently used biceps and triceps comments between workouts."""
    pairs = (
        ("Bíceps", config.GYM_BACK_TASK_ID, config.GYM_SHOULDERS_TASK_ID),
        ("Tríceps", config.GYM_CHEST_TASK_ID, config.GYM_SHOULDERS_TASK_ID),
    )
    messages = []
    comments_by_task = {}
    completions_by_task = {}

    def get_comments(task_id):
        if task_id not in comments_by_task:
            comments_by_task[task_id] = tf.get_comments(task_id=task_id)
        return comments_by_task[task_id]

    def get_completion(task_id):
        if task_id not in completions_by_task:
            completions_by_task[task_id] = _parse_completion(tf.get_last_completion(task_id))
        return completions_by_task[task_id]

    for muscle, first_task_id, second_task_id in pairs:
        if not first_task_id or not second_task_id:
            messages.append(f"- {muscle}: synchronization skipped; configure both task IDs in config.py.")
            continue

        first_matches = _find_muscle_comment(get_comments(first_task_id), muscle)
        second_matches = _find_muscle_comment(get_comments(second_task_id), muscle)
        if len(first_matches) != 1 or len(second_matches) != 1:
            messages.append(
                f'- {muscle}: synchronization skipped; expected exactly one "{muscle}" comment '
                f"on each task (found {len(first_matches)} and {len(second_matches)})."
            )
            continue

        first_comment, second_comment = first_matches[0], second_matches[0]
        if first_comment.content == second_comment.content:
            continue

        first_completed = get_completion(first_task_id)
        second_completed = get_completion(second_task_id)
        if first_completed is None and second_completed is None:
            messages.append(f"- {muscle}: synchronization skipped; neither task has a completion date.")
            continue
        if first_completed == second_completed:
            messages.append(f"- {muscle}: synchronization skipped; the latest completion dates are tied.")
            continue

        if first_completed is None or (
            second_completed is not None and second_completed > first_completed
        ):
            source_comment, target_comment = second_comment, first_comment
        else:
            source_comment, target_comment = first_comment, second_comment

        tf.update_comment(comment_id=target_comment.id, content=source_comment.content)
        messages.append(f"- {muscle}: comment updated from the more recently completed workout.")

    return messages

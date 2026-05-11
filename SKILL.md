---
name: codex-thread-duplicate
description: Duplicate or copy a Codex Desktop thread/conversation/session into another workspace/project/folder while preserving the original thread. Use when the user gives a Codex thread id and target folder, asks to migrate/copy/rehome a projectless chat, wants the old conversation to remain in the old workspace, or wants the copied thread to appear under a new Codex Desktop workspace after restart.
---

# Codex Thread Duplicate

Duplicate a Codex Desktop thread into a target workspace by copying the thread database row and rollout JSONL, then pointing only the new thread copy at the target folder. Preserve the source thread in its original workspace.

## Core Rule

Do not edit Codex Desktop state while Codex Desktop is running. The app keeps SQLite/WAL and global state in memory and may overwrite external edits. If operating from inside Codex Desktop, start the script in wait mode, tell the user to close Codex Desktop, then have them reopen after the script finishes.

## Script

Use the bundled script:

```text
scripts/duplicate_codex_thread_to_workspace.py
```

Inputs:

- `--thread-id`: source Codex thread id, such as `019e160c-6c0b-7970-ad33-9c26d7fac880`.
- `--target-workspace`: target local folder, such as `E:\project\desktop_ai_logo`.
- `--wait`: wait until Codex Desktop closes before writing state.
- `--dry-run`: inspect only.
- `--log-path`: write progress to a log file.
- `--force`: bypass running-process protection. Avoid unless the user knowingly accepts state overwrite risk.

## Workflow

1. Dry-run first:

```bash
python scripts/duplicate_codex_thread_to_workspace.py \
  --thread-id THREAD_ID \
  --target-workspace "E:\target\folder" \
  --dry-run \
  --force
```

2. If Codex Desktop is running, start wait mode from the skill directory or with an absolute script path:

```bash
python scripts/duplicate_codex_thread_to_workspace.py \
  --thread-id THREAD_ID \
  --target-workspace "E:\target\folder" \
  --wait \
  --log-path "C:\Users\YOUR_NAME\Documents\Codex\thread-duplicate.log"
```

3. Tell the user to close Codex Desktop completely. The script will:

- back up `.codex` state files;
- insert a new `threads` row with a new id;
- copy the source rollout JSONL and rewrite the copied thread id/workspace fields;
- register the target folder as a Codex Desktop workspace;
- keep the original thread in its old workspace.

4. Reopen Codex Desktop and verify that the copied conversation appears under the target workspace.

## Notes

- This duplicates the conversation/thread. It does not copy project files and does not move the original thread.
- Prefer Python or Git Bash for this workflow; avoid inline PowerShell JSON manipulation.
- If the copied thread does not appear in the sidebar, inspect the log, then query `.codex\state_5.sqlite` for rows with the target `cwd` and check `.codex\.codex-global-state.json` for the new `thread-workspace-root-hints` entry.

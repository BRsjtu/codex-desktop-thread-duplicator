# Codex Desktop Thread Duplicator

Copy a Codex Desktop conversation into a real workspace folder while keeping the original conversation where it was.

This is useful when you started with an exploratory/projectless Codex Desktop chat, later realized the conversation had become valuable, and want a duplicate of that thread to appear under a specific project workspace.

## What It Does

- Keeps the original Codex Desktop thread in its original workspace.
- Creates a new thread id for the duplicate conversation.
- Copies the rollout JSONL conversation file.
- Points the duplicate thread at a target workspace folder.
- Registers the target folder in Codex Desktop's local workspace state.
- Backs up the relevant `.codex` state files before changing anything.

## What It Does Not Do

- It does not move or copy your project files.
- It does not upload your chats anywhere.
- It does not modify the source thread.
- It should not be run while Codex Desktop is writing state, unless using `--wait`.

## Usage

Dry-run first:

```bash
python scripts/duplicate_codex_thread_to_workspace.py \
  --thread-id THREAD_ID \
  --target-workspace "E:\project\my-real-workspace" \
  --dry-run \
  --force
```

Recommended live run from inside a Codex Desktop session:

```bash
python scripts/duplicate_codex_thread_to_workspace.py \
  --thread-id THREAD_ID \
  --target-workspace "E:\project\my-real-workspace" \
  --wait \
  --log-path "C:\Users\YOUR_NAME\Documents\Codex\thread-duplicate.log"
```

Then close Codex Desktop completely. The script waits for the app to exit, duplicates the thread, and writes a log. Reopen Codex Desktop and check the target workspace.

## Install As A Codex Skill

Copy this repository folder into your Codex skills directory, or install it with your preferred Codex skill workflow:

```text
%USERPROFILE%\.codex\skills\codex-thread-duplicate
```

The root `SKILL.md` and bundled Python script are structured as a Codex skill.

## Tested Environment

- Windows 11
- Codex Desktop
- Python 3
- Git Bash or PowerShell can launch the script, but the core logic is pure Python.

## Warning

This edits Codex Desktop's local state files under `%USERPROFILE%\.codex`. The script creates backups, but it is still an unofficial workflow. Close Codex Desktop before writing state, or use `--wait`.

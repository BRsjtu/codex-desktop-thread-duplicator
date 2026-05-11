import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


def log(message: str, log_path: Path | None = None) -> None:
    line = f"[{datetime.now().astimezone().isoformat()}] {message}"
    print(line, flush=True)
    if log_path:
        with log_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


def codex_processes_running() -> bool:
    try:
        output = subprocess.check_output(
            [
                "wmic",
                "process",
                "where",
                "name='Codex.exe' or name='codex.exe'",
                "get",
                "ProcessId,ExecutablePath",
                "/format:csv",
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
    except Exception:
        return False
    for line in output.splitlines():
        if "OpenAI.Codex_" in line or line.strip().endswith(",Codex.exe"):
            return True
    return False


def read_thread(db_path: Path, thread_id: str) -> sqlite3.Row:
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    row = con.execute("select * from threads where id=?", (thread_id,)).fetchone()
    con.close()
    if row is None:
        raise RuntimeError(f"thread not found: {thread_id}")
    return row


def backup_state(codex_home: Path, db_path: Path, global_state_path: Path, config_path: Path, source_rollout: str, thread_id: str) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = codex_home / "migration-backups" / f"{stamp}-duplicate-{thread_id}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for src, name in [
        (global_state_path, ".codex-global-state.json"),
        (config_path, "config.toml"),
        (db_path, "state_5.sqlite"),
    ]:
        if src.exists():
            shutil.copy2(src, backup_dir / name)
    for suffix in ("-wal", "-shm"):
        src = Path(str(db_path) + suffix)
        if src.exists():
            shutil.copy2(src, backup_dir / ("state_5.sqlite" + suffix))
    if os.path.exists(source_rollout):
        shutil.copy2(source_rollout, backup_dir / Path(source_rollout).name)
    return backup_dir


def duplicate_thread(args: argparse.Namespace) -> str:
    codex_home = Path(args.codex_home).expanduser()
    db_path = codex_home / "state_5.sqlite"
    global_state_path = codex_home / ".codex-global-state.json"
    config_path = codex_home / "config.toml"
    session_index_path = codex_home / "session_index.jsonl"
    target = str(Path(args.target_workspace).resolve())
    target_db = "\\\\?\\" + target
    log_path = Path(args.log_path).resolve() if args.log_path else None

    if args.wait:
        log("waiting for Codex Desktop to close", log_path)
        while codex_processes_running():
            time.sleep(2)
        log("Codex Desktop is closed; duplicating thread", log_path)
    elif codex_processes_running() and not args.force:
        raise RuntimeError("Codex Desktop is running. Close it first, or pass --wait.")

    row = read_thread(db_path, args.thread_id)
    log(f"source title: {row['title']}", log_path)
    log(f"source cwd: {row['cwd']}", log_path)
    log(f"source rollout: {row['rollout_path']}", log_path)

    if args.dry_run:
        log("dry run complete; no changes written", log_path)
        return ""

    Path(target).mkdir(parents=True, exist_ok=True)
    backup_dir = backup_state(codex_home, db_path, global_state_path, config_path, row["rollout_path"], args.thread_id)
    log(f"backup: {backup_dir}", log_path)

    new_id = str(uuid.uuid4())
    now_ms = int(time.time() * 1000)
    now_s = now_ms // 1000
    now_dt = datetime.now().astimezone()
    session_dir = codex_home / "sessions" / now_dt.strftime("%Y") / now_dt.strftime("%m") / now_dt.strftime("%d")
    session_dir.mkdir(parents=True, exist_ok=True)
    new_rollout_path = session_dir / f"rollout-{now_dt.strftime('%Y-%m-%dT%H-%M-%S')}-{new_id}.jsonl"

    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    source_row = con.execute("select * from threads where id=?", (args.thread_id,)).fetchone()
    columns = [r[1] for r in con.execute("pragma table_info(threads)")]
    values = {col: source_row[col] for col in columns}
    values.update(
        {
            "id": new_id,
            "rollout_path": str(new_rollout_path),
            "cwd": target_db,
            "created_at": now_s,
            "updated_at": now_s,
            "created_at_ms": now_ms,
            "updated_at_ms": now_ms,
        }
    )
    con.execute(
        f"insert into threads ({','.join(columns)}) values ({','.join(['?'] * len(columns))})",
        [values[col] for col in columns],
    )
    con.commit()
    con.close()

    source_rollout = row["rollout_path"]
    if not os.path.exists(source_rollout):
        raise RuntimeError(f"source rollout missing: {source_rollout}")
    with open(source_rollout, "r", encoding="utf-8") as src, open(new_rollout_path, "w", encoding="utf-8", newline="\n") as dst:
        for line in src:
            try:
                obj = json.loads(line)
                if obj.get("type") == "session_meta":
                    obj.setdefault("payload", {})["id"] = new_id
                    obj.setdefault("payload", {})["cwd"] = target
                elif obj.get("type") == "turn_context":
                    obj.setdefault("payload", {})["cwd"] = target
                dst.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")
            except Exception:
                dst.write(line)

    with open(global_state_path, "r", encoding="utf-8-sig") as f:
        state = json.load(f)
    state.setdefault("electron-saved-workspace-roots", [])
    if target not in state["electron-saved-workspace-roots"]:
        state["electron-saved-workspace-roots"].append(target)
    state.setdefault("project-order", [])
    if target not in state["project-order"]:
        state["project-order"].append(target)
    state.setdefault("thread-workspace-root-hints", {})
    state["thread-workspace-root-hints"][new_id] = target
    with open(global_state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, separators=(",", ":"))

    config_raw = config_path.read_text(encoding="utf-8-sig") if config_path.exists() else ""
    entry = f"[projects.'{target.lower()}']"
    if entry not in config_raw:
        with open(config_path, "a", encoding="utf-8") as f:
            f.write(f"\n{entry}\ntrust_level = \"trusted\"\n")

    if session_index_path.exists():
        item = {
            "id": new_id,
            "thread_name": row["title"],
            "updated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        with open(session_index_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")

    log(f"new thread id: {new_id}", log_path)
    log(f"new rollout: {new_rollout_path}", log_path)
    return new_id


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--thread-id", required=True)
    parser.add_argument("--target-workspace", required=True)
    parser.add_argument("--codex-home", default=str(Path.home() / ".codex"))
    parser.add_argument("--log-path")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--wait", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    duplicate_thread(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

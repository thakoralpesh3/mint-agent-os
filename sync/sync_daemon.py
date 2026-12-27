#!/usr/bin/env python3
"""
Antigravity Conversation & Mint Agent OS GitHub Auto-Sync Daemon
Tracks conversation transcripts, artifacts, and codebase changes,
then automatically formats, commits, and pushes them to GitHub.
"""

import os
import sys
import time
import json
import shutil
import subprocess
import argparse
from datetime import datetime
from pathlib import Path

CONVERSATION_ID = "f6d7c7fb-c648-4f36-a8f0-31475c1d286c"
BRAIN_DIR = Path(f"/home/alpesh/.gemini/antigravity/brain/{CONVERSATION_ID}")
REPO_DIR = Path("/home/alpesh/mint-agent-os")
CONVERSATION_DIR = REPO_DIR / "conversation"
ARTIFACTS_DIR = REPO_DIR / "artifacts"


def parse_transcript_to_markdown(jsonl_path: Path) -> str:
    """Parses raw JSONL transcript into a structured, readable Markdown log."""
    if not jsonl_path.exists():
        return "# Conversation Log\n\n*No transcript available yet.*"

    md_lines = [
        f"# Antigravity Session Log",
        f"**Conversation ID**: `{CONVERSATION_ID}`  ",
        f"**Last Synced**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        "",
        "---",
        ""
    ]

    try:
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                step_type = entry.get("type", "")
                created_at = entry.get("created_at", "")
                content = entry.get("content", "")
                thinking = entry.get("thinking", "")
                tool_calls = entry.get("tool_calls", [])

                if step_type == "USER_INPUT":
                    md_lines.append(f"### 👤 User Input ({created_at})\n")
                    md_lines.append(f"{content.strip()}\n")
                    md_lines.append("\n---\n")

                elif step_type == "PLANNER_RESPONSE":
                    md_lines.append(f"### 🤖 Antigravity Agent ({created_at})\n")
                    if thinking:
                        md_lines.append(f"<details><summary>🧠 Agent Internal Reasoning</summary>\n\n```text\n{thinking.strip()}\n```\n</details>\n")
                    if tool_calls:
                        md_lines.append("**Tool Actions:**")
                        for tc in tool_calls:
                            func = tc.get("function", {})
                            name = func.get("name", "tool")
                            args = func.get("arguments", {})
                            summary = args.get("toolSummary", name) if isinstance(args, dict) else name
                            md_lines.append(f"- 🔧 `{name}`: {summary}")
                        md_lines.append("")
                    if content and content.strip():
                        md_lines.append(f"{content.strip()}\n")
                    md_lines.append("\n---\n")

                elif step_type == "TOOL_OUTPUT":
                    output = entry.get("output", "")
                    if output:
                        snippet = output[:300] + ("..." if len(output) > 300 else "")
                        md_lines.append(f"<details><summary>📄 Tool Output Snippet</summary>\n\n```text\n{snippet}\n```\n</details>\n")
    except Exception as e:
        md_lines.append(f"\n*Error formatting transcript: {e}*\n")

    return "\n".join(md_lines)


_LAST_SYNC_SIGS = {}


def _file_sig(path: Path):
    try:
        st = path.stat()
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def sync_cycle() -> bool:
    """Executes a single synchronization cycle. Returns True if changes were pushed."""
    CONVERSATION_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    changed = False

    # 1. Sync Transcripts (only when mtime_ns/size changed)
    logs_dir = BRAIN_DIR / ".system_generated" / "logs"
    transcript_src = logs_dir / "transcript.jsonl"
    transcript_full_src = logs_dir / "transcript_full.jsonl"

    sig = _file_sig(transcript_src)
    if sig and _LAST_SYNC_SIGS.get("transcript") != sig:
        shutil.copy2(transcript_src, CONVERSATION_DIR / "transcript.jsonl")
        formatted_md = parse_transcript_to_markdown(transcript_src)
        with open(CONVERSATION_DIR / "CONVERSATION.md", "w", encoding="utf-8") as f:
            f.write(formatted_md)
        _LAST_SYNC_SIGS["transcript"] = sig
        changed = True

    sig_full = _file_sig(transcript_full_src)
    if sig_full and _LAST_SYNC_SIGS.get("transcript_full") != sig_full:
        shutil.copy2(transcript_full_src, CONVERSATION_DIR / "transcript_full.jsonl")
        _LAST_SYNC_SIGS["transcript_full"] = sig_full
        changed = True

    # 2. Sync Artifacts (implementation_plan.md, walkthrough.md, etc.)
    if BRAIN_DIR.exists():
        for item in BRAIN_DIR.glob("*.md"):
            art_key = f"art:{item.name}"
            art_sig = _file_sig(item)
            if art_sig and _LAST_SYNC_SIGS.get(art_key) != art_sig:
                shutil.copy2(item, ARTIFACTS_DIR / item.name)
                _LAST_SYNC_SIGS[art_key] = art_sig
                changed = True

    # 3. Check Git Status (skip staging when nothing changed in repo or transcripts)
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=REPO_DIR, capture_output=True, text=True
    )
    if not status.stdout.strip() and not changed:
        return False

    subprocess.run(["git", "add", "."], cwd=REPO_DIR, capture_output=True)
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=REPO_DIR, capture_output=True, text=True
    )

    if not status.stdout.strip():
        return False

    # 4. Commit and Push
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    commit_msg = f"🤖 Auto-Sync: Antigravity Conversation & Mint Agent OS [{now_str}]"
    
    env = os.environ.copy()
    env["PATH"] = f"/home/alpesh/.local/bin:{env.get('PATH', '')}"
    env["GIT_TERMINAL_PROMPT"] = "0"

    subprocess.run(["git", "commit", "-m", commit_msg], cwd=REPO_DIR, capture_output=True, env=env)
    push_res = subprocess.run(["git", "push", "origin", "main"], cwd=REPO_DIR, capture_output=True, text=True, env=env)

    if push_res.returncode == 0:
        print(f"[{now_str}] Successfully synced and pushed to GitHub main!")
        return True
    else:
        print(f"[{now_str}] Push output: {push_res.stderr.strip() or push_res.stdout.strip()}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Antigravity to GitHub Auto-Sync")
    parser.add_argument("--once", action="store_true", help="Run sync once and exit")
    parser.add_argument("--interval", type=int, default=20, help="Sync interval in seconds (default: 20)")
    args = parser.parse_args()

    if args.once:
        synced = sync_cycle()
        print("One-shot sync complete." if synced else "No changes to sync.")
        return

    print(f"Starting Mint Agent OS continuous sync daemon (interval: {args.interval}s)...")
    while True:
        try:
            sync_cycle()
        except Exception as e:
            print(f"Sync error: {e}")
        time.sleep(args.interval)


if __name__ == "__main__":
    main()

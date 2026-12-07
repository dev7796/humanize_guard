#!/usr/bin/env python3
"""
Claude Code PostToolUse hook. Reads the tool event from stdin, and when the
written file is a document (.md .txt .docx .pdf) under a watched folder and
long enough to score, runs detector/detect.py and prints the verdict.

Exit 0 always (never block the write); the verdict goes back to Claude through
stdout. On an AI verdict the message instructs Claude to run humanize-guard.

Env:
  HG_HOME         repo root (default: the parent of this file's folder)
  HG_WATCH        colon-separated folder prefixes to score (default: $HOME/Desktop:$HOME/Documents:$HG_HOME/..)
  HG_PAIR         small|medium (default small)
  HG_SKIP_EXT     extra extensions to ignore
"""
import json, os, subprocess, sys

HG_HOME = os.environ.get("HG_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC_EXT = {".md", ".txt", ".docx", ".pdf"}
SKIP_NAMES = {"README.md", "PLAN.md", "CHANGELOG.md", "AGENTS.md", "CLAUDE.md", "SKILL.md"}
WATCH = [os.path.expanduser(p) for p in os.environ.get(
    "HG_WATCH", f"{os.path.expanduser('~')}/Desktop:{os.path.expanduser('~')}/Documents:{os.path.dirname(HG_HOME)}").split(":")]

def main():
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    path = (ev.get("tool_input") or {}).get("file_path") or (ev.get("tool_input") or {}).get("path")
    if not path:
        return
    path = os.path.abspath(path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in DOC_EXT or os.path.basename(path) in SKIP_NAMES:
        return
    if not any(path.startswith(w) for w in WATCH):
        return
    if "/humanize-guard/" in path and ext == ".md":
        return  # do not score this repo's own docs
    try:
        n = len(open(path, encoding="utf-8", errors="ignore").read().split()) if ext in (".md", ".txt") else 999
    except Exception:
        return
    if n < 150:
        return
    cmd = ["uv", "run", "--quiet", "--with", "torch", "--with", "transformers", "--with", "accelerate",
           "--with", "pymupdf", "python3", f"{HG_HOME}/detector/detect.py", path, "--pair", os.environ.get("HG_PAIR", "small")]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=280)
    print(r.stdout.strip())
    if r.returncode == 2:
        print("\n[humanize-guard] This document scores as AI-written. Load the humanize-guard skill "
              f"and run its procedure on {path} using {path}.detect.json before reporting it done.")
    elif r.returncode == 1:
        print("\n[humanize-guard] Uncertain. Read the red sentences above; consider one cut-only pass (skill rule 2).")

if __name__ == "__main__":
    main()

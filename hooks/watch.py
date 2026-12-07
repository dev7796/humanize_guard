#!/usr/bin/env python3
"""
Folder watcher for documents created outside an agent (Word, Pages, downloads).
Polls the watched folders every N seconds; when a new or changed .docx/.pdf/.md
appears, runs detect.py and appends one line to hooks/watch.log. Optional
macOS notification on an AI verdict.

  python3 hooks/watch.py ~/Desktop ~/Documents/Papers --interval 20 --notify

Run detached (tools/bg pattern): it writes watch.pid and never blocks a shell.
"""
import argparse, os, subprocess, sys, time

HG_HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = {".docx", ".pdf", ".md", ".txt"}

def scan(folders):
    seen = {}
    for f in folders:
        for root, _, files in os.walk(f):
            if "/." in root or "humanize-guard" in root:
                continue
            for n in files:
                if os.path.splitext(n)[1].lower() in EXT and not n.endswith(".detect.json"):
                    p = os.path.join(root, n)
                    try:
                        seen[p] = os.stat(p).st_mtime
                    except FileNotFoundError:
                        pass
    return seen

def detect(path, pair):
    cmd = ["uv", "run", "--quiet", "--with", "torch", "--with", "transformers", "--with", "accelerate",
           "--with", "pymupdf", "python3", f"{HG_HOME}/detector/detect.py", path, "--pair", pair]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    return r.returncode, r.stdout

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--interval", type=int, default=30)
    ap.add_argument("--pair", default=os.environ.get("HG_PAIR", "small"))
    ap.add_argument("--notify", action="store_true")
    a = ap.parse_args()
    folders = [os.path.expanduser(f) for f in a.folders]
    open(f"{HG_HOME}/hooks/watch.pid", "w").write(str(os.getpid()))
    log = open(f"{HG_HOME}/hooks/watch.log", "a")
    state = scan(folders)  # existing files are not re-scored on start
    while True:
        time.sleep(a.interval)
        now = scan(folders)
        for p, m in now.items():
            if state.get(p) != m:
                time.sleep(2)  # let the writer finish
                try:
                    code, out = detect(p, a.pair)
                except Exception as e:
                    code, out = 3, str(e)
                verdict = {0: "HUMAN", 1: "UNCERTAIN", 2: "AI", 3: "SKIP"}.get(code, "?")
                line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {verdict:<9} {p}\n"
                log.write(line); log.flush()
                if a.notify and code == 2 and sys.platform == "darwin":
                    subprocess.run(["osascript", "-e",
                        f'display notification "{os.path.basename(p)} scores AI. Run humanize-guard." with title "humanize-guard"'])
        state = now

if __name__ == "__main__":
    main()

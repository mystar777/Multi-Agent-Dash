"""Print Codex's remaining usage as JSON for the bridge "usage" field.

Asks the local Codex CLI (`codex app-server`, JSON-RPC over stdio) for the
account's rate limits. This does not run a model and costs nothing.

Output: {"percent_left": 73, "label": "Codex 주간", "resets_at": 1786435840}
or null when it can't be read.
"""

import json
import subprocess
import sys
import threading

CODEX = sys.argv[1] if len(sys.argv) > 1 else "codex"


def main():
    proc = subprocess.Popen(
        [CODEX, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
    )
    timer = threading.Timer(20, proc.kill)
    timer.start()
    send = lambda obj: (proc.stdin.write(json.dumps(obj) + "\n"), proc.stdin.flush())
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"clientInfo": {"name": "moa-bridge", "version": "1"}}})
    send({"jsonrpc": "2.0", "method": "initialized"})
    send({"jsonrpc": "2.0", "id": 2, "method": "account/rateLimits/read"})
    result = None
    for line in proc.stdout:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if msg.get("id") == 2:
            result = msg.get("result")
            break
    timer.cancel()
    proc.kill()
    limits = (result or {}).get("rateLimits") or result or {}
    windows = [w for w in (limits.get("primary"), limits.get("secondary")) if isinstance(w, dict)]
    if not windows:
        print("null")
        return
    worst = max(windows, key=lambda w: w.get("usedPercent", w.get("used_percent", 0)))
    used = worst.get("usedPercent", worst.get("used_percent", 0))
    minutes = worst.get("windowDurationMins") or worst.get("window_minutes") or 0
    label = "Codex 주간" if minutes >= 10000 else "Codex 5시간" if minutes else "Codex"
    print(json.dumps({
        "percent_left": max(0, round(100 - float(used))),
        "label": label,
        "resets_at": worst.get("resetsAt") or worst.get("resets_at"),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

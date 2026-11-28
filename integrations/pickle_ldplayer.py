"""Bridge adapter: talk to the Pickle app running inside an LDPlayer emulator.

Pickle (com.pickle.client) has no public API, so this drives the app's chat screen:
it types the question with LDPlayer's own input (Korean works), taps 보내기, and
reads the agent's new chat bubbles from the screen until they stop changing.

Prerequisite: ADB debugging ("로컬 연결 열기") on in that LDPlayer instance.

bridge.json entry (index = LDPlayer instance number from `ldconsole list2`):
  {"id": "pickle-1", "name": "피클 · 노예 1호", "type": "command", "input": "stdin",
   "command": ["py", "-3", "integrations/pickle_ldplayer.py", "--index", "1"],
   "cwd": "D:/DEV/Multi-Agent-Dash", "timeout": 420}

Usage:
  python pickle_ldplayer.py --index 1 --inspect      # list what is on screen
  echo 안녕 | python pickle_ldplayer.py --index 1
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

LDCONSOLE = os.environ.get("MOA_LDCONSOLE", r"D:\LDPlayer\LDPlayer14\ldconsole.exe")
ACTIVITY = "com.pickle.client/.app.MainActivity"
CHAT_RIGHT_EDGE = 960   # agent bubbles sit left of this x on a 1920-wide screen
BUSY = re.compile(r"진행 중|작업 중|생각 중|입력 중|처리 중")


def ld(index, *args, timeout=60):
    done = subprocess.run(
        [LDCONSOLE, *args[:1], "--index", str(index), *args[1:]],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        # ldconsole/adb are console programs: never flash a window.
        creationflags=0x08000000 if os.name == "nt" else 0,
    )
    return done.stdout


def shell(index, command):
    return ld(index, "adb", "--command", "shell " + command)


def screen(index, tag="ui"):
    # Pull the file instead of printing it: ldconsole re-encodes console output.
    # A dump taken while the app is still animating can fail, so retry briefly.
    local = os.path.join(tempfile.gettempdir(), f"moa-pickle-{index}-{tag}.xml")
    root = None
    for attempt in range(4):
        if os.path.exists(local):
            os.remove(local)
        shell(index, f"uiautomator dump /sdcard/moa-{tag}.xml")
        ld(index, "adb", "--command", f"pull /sdcard/moa-{tag}.xml {local}")
        try:
            with open(local, "rb") as handle:
                root = ET.fromstring(handle.read())
            break
        except (OSError, ET.ParseError):
            time.sleep(1.5)
    if root is None:
        raise RuntimeError("could not read the emulator screen (is ADB debugging on?)")
    nodes = []
    parents = {child: parent for parent in root.iter() for child in parent}
    for n in root.iter("node"):
        b = [int(v) for v in re.findall(r"\d+", n.get("bounds", ""))]
        if len(b) == 4:
            parent = parents.get(n)
            pb = [int(v) for v in re.findall(r"\d+", parent.get("bounds", ""))] if parent is not None else b
            nodes.append(
                {
                    "cls": n.get("class", ""),
                    "text": n.get("text", ""),
                    "desc": n.get("content-desc", ""),
                    "x1": b[0], "y1": b[1], "x2": b[2], "y2": b[3],
                    "x": (b[0] + b[2]) // 2, "y": (b[1] + b[3]) // 2,
                    "parent": id(parent),
                    "px1": pb[0] if len(pb) == 4 else b[0],
                }
            )
    return nodes


def instance_name(index):
    out = subprocess.run(
        [LDCONSOLE, "list2"], capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30, creationflags=0x08000000 if os.name == "nt" else 0,
    ).stdout
    for line in out.splitlines():
        parts = line.split(",")
        if len(parts) > 1 and parts[0].strip() == str(index):
            return parts[1].strip()
    return None


def type_text(index, text):
    """Type with LDPlayer's own input (Korean works).

    `action --index 0` is ignored by ldconsole, so address the instance by name
    and fall back to the index.
    """
    name = instance_name(index)
    if name:
        subprocess.run(
            [LDCONSOLE, "action", "--name", name, "--key", "call.input", "--value", text],
            capture_output=True, timeout=60,
            creationflags=0x08000000 if os.name == "nt" else 0,
        )
        time.sleep(0.8)
        box = editor(screen(index))
        if box and box["text"].strip():
            return
    ld(index, "action", "--key", "call.input", "--value", text)


def editor(nodes):
    return next((n for n in nodes if n["cls"].endswith("EditText")), None)


def agent_texts(nodes, box, below=-1):
    """Chat bubble texts on the agent's (left) side, top to bottom."""
    bottom = box["y1"] if box else 10**6
    return [
        n["text"].strip()
        for n in sorted(nodes, key=lambda n: n["y1"])
        if n["cls"].endswith("TextView")
        and n["text"].strip()
        and 150 < n["x1"] < CHAT_RIGHT_EDGE
        and n["y1"] > below
        and n["y2"] <= bottom
    ]


def my_bubble(nodes, prompt):
    """Bottom edge of our sent message, so only replies after it are read."""
    head = prompt.strip()[:20]
    mine = [
        n for n in nodes
        if n["cls"].endswith("TextView") and head and n["text"].strip().startswith(head)
    ]
    return max((n["y2"] for n in mine), default=None)


def open_chat(index):
    shell(index, "am start -n " + ACTIVITY)
    for _ in range(6):
        time.sleep(1.5)
        nodes = screen(index)
        box = editor(nodes)
        if box:
            return nodes, box
        chat = next((n for n in nodes if n["desc"] == "채팅"), None)
        if chat:
            shell(index, f"input tap {chat['x']} {chat['y']}")
    raise RuntimeError("Pickle chat input not found")


def busy_file(index):
    return os.path.join(tempfile.gettempdir(), f"moa-pickle-{index}.busy")


def ask(index, prompt, wait):
    with open(busy_file(index), "w"):
        pass
    try:
        return _ask(index, prompt, wait)
    finally:
        try:
            os.remove(busy_file(index))
        except OSError:
            pass


def usage(index):
    """Daily limit from the "나의 피클" tab, then back to the chat tab.

    Skipped (None) while an instruction is being typed or answered.
    """
    flag = busy_file(index)
    if os.path.exists(flag) and time.time() - os.path.getmtime(flag) < 900:
        return None
    nodes = screen(index, tag="sync")
    mine = next((n for n in nodes if n["desc"] == "나의 피클"), None)
    chat = next((n for n in nodes if n["desc"] == "채팅"), None)
    if not mine or not chat:
        return None
    shell(index, f"input tap {mine['x']} {mine['y']}")
    try:
        found = None
        for _ in range(3):
            time.sleep(1.5)
            for n in screen(index, tag="sync"):
                m = re.search(r"(\d+)%\s*사용", n["text"])
                if m:
                    found = int(m.group(1))
                    break
            if found is not None:
                break
    finally:
        shell(index, f"input tap {chat['x']} {chat['y']}")
    if found is None:
        return None
    now = time.time()
    reset = time.mktime(time.localtime(now)[:3] + (4, 0, 0, 0, 0, -1))
    if reset <= now:
        reset += 86400
    return {"percent_left": max(0, 100 - found), "label": "피클 일일", "resets_at": int(reset)}


def _ask(index, prompt, wait):
    nodes, box = open_chat(index)
    before = set(agent_texts(nodes, box))
    shell(index, f"input tap {box['x']} {box['y']}")
    time.sleep(0.5)
    type_text(index, prompt)
    time.sleep(0.8)
    nodes = screen(index)
    send = next((n for n in nodes if n["desc"] == "보내기"), None)
    if not send:
        raise RuntimeError("send button (보내기) not found after typing")
    # With multi-line text the visible send circle sits lower than its reported
    # bounds, so try the reported centre first and then lower points.
    for y in (send["y"], send["y2"] - 8, send["y2"] + 18):
        shell(index, f"input tap {send['x']} {y}")
        time.sleep(1.5)
        nodes = screen(index)
        box = editor(nodes)
        if not (box and box["text"].strip()):
            break
    if box and box["text"].strip():
        # Not sent (Pickle may be busy). Leave the input box as we found it.
        shell(index, f"input tap {box['x']} {box['y']}")
        shell(index, "input keycombination 113 29")
        shell(index, "input keyevent 67")
        raise RuntimeError("Pickle did not accept the message (it may be busy with another task)")
    deadline = time.time() + wait
    last, stable = [], 0
    while time.time() < deadline:
        time.sleep(3)
        nodes = screen(index)
        anchor = my_bubble(nodes, prompt)
        if anchor is not None:
            fresh = agent_texts(nodes, editor(nodes), below=anchor)
        else:
            fresh = [t for t in agent_texts(nodes, editor(nodes)) if t not in before]
        busy = any(
            BUSY.search(n["text"] + n["desc"])
            for n in nodes
            if anchor is None or n["y1"] > anchor
        )
        if fresh and fresh == last and not busy:
            stable += 1
            if stable >= 3:  # unchanged for ~9 s: Pickle finished answering
                return "\n\n".join(fresh)
        else:
            stable = 0
        last = fresh
    if last:
        return "\n\n".join(last)
    raise RuntimeError("no reply from Pickle within the time limit")


WORKLOG = re.compile(
    r"^(cd|python3?|bash|sh|curl|git|ls|cat|echo|sudo|npm|node|pip|grep|sed|awk|mkdir|cp|mv|rm)\s"
    r"|<<\s*['\"‘’]?(EOF|PY)|^(Taking a screenshot|Clicking|Typing|Scrolling|Opening|Navigating"
    r"|Reading|Searching|Waiting|Running|Editing|Writing|Pressing|Selecting|Uploading|Downloading)\b"
)


def transcript(index):
    """Messages visible in Pickle's chat right now, without touching the screen.

    Returns [] when Pickle's chat is not in front (nothing is switched for this).
    """
    nodes = screen(index, tag="sync")
    box = editor(nodes)
    if not box or not any(n["desc"] == "채팅" for n in nodes):
        return None
    items = []
    last_parent = None
    for n in sorted(nodes, key=lambda n: n["y1"]):
        text = n["text"].strip()
        if not text or not n["cls"].endswith("TextView") or n["y2"] > box["y1"]:
            continue
        if n["x1"] < 150 or n["y1"] < 40:
            continue
        width, centre = n["x2"] - n["x1"], (n["x1"] + n["x2"]) // 2
        if 800 <= centre <= 1120 and width < 420:
            continue  # date, time stamp, profile name
        if text == "초대":
            continue
        if WORKLOG.search(text):
            continue  # commands and tool steps shown inside Pickle's task cards
        role = "user" if n["x1"] >= 1000 else "agent"
        if 12 < n["x1"] - n["px1"] < 40:
            text = "• " + text  # bullet item inside a bubble
        items.append({"role": role, "text": text[:1000], "start": n["parent"] != last_parent})
        last_parent = n["parent"]
    return items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=int, required=True, help="LDPlayer instance index")
    parser.add_argument("--inspect", action="store_true", help="print on-screen elements")
    parser.add_argument("--wait", type=int, default=360)
    parser.add_argument("--transcript", action="store_true", help="print visible chat as JSON")
    parser.add_argument("--usage", action="store_true", help="print the daily limit left as JSON")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.usage:
        import json

        print(json.dumps(usage(args.index), ensure_ascii=False))
        return
    if args.transcript:
        import json

        print(json.dumps(transcript(args.index), ensure_ascii=False))
        return
    if args.inspect:
        for n in screen(args.index):
            if n["text"] or n["desc"]:
                print(n)
        return
    prompt = sys.stdin.read().strip()
    if not prompt:
        raise SystemExit("empty prompt")
    print(ask(args.index, prompt, args.wait))


if __name__ == "__main__":
    main()

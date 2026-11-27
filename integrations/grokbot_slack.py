"""Bridge adapter: ask a Grok Bot through a Slack channel it has joined.

Grok Bot has no official inbound API. Its supported channels include Slack
("Bring to your team's Slack"). This adapter posts the question in a Slack thread
that mentions the bot, then waits for the bot's reply in that thread.

Setup:
  1. Add your Grok Bot to a Slack channel (Grok Bot app → Bring to your team's Slack).
  2. Create a Slack app with a bot user, scopes chat:write, channels:history
     (groups:history for private channels), invite it to the same channel, and put
     its token in the MOA_SLACK_TOKEN environment variable on the bridge PC.
  3. Find the Grok Bot's Slack member ID (profile → ⋮ → Copy member ID).

bridge.json entry:
  {"id": "grokbot", "name": "GrokBot", "type": "command", "input": "stdin",
   "command": ["python", "integrations/grokbot_slack.py",
               "--channel", "C0123456789", "--bot", "U0123456789"],
   "timeout": 600}
"""

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = "https://slack.com/api/"


def call(method, token, params, post=False):
    if post:
        req = urllib.request.Request(
            API + method,
            json.dumps(params).encode("utf-8"),
            {"Content-Type": "application/json; charset=utf-8", "Authorization": "Bearer " + token},
        )
    else:
        req = urllib.request.Request(
            API + method + "?" + urllib.parse.urlencode(params),
            headers={"Authorization": "Bearer " + token},
        )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not data.get("ok"):
        raise RuntimeError("Slack " + method + ": " + str(data.get("error")))
    return data


def ask(token, channel, bot, prompt, wait):
    posted = call(
        "chat.postMessage",
        token,
        {"channel": channel, "text": f"<@{bot}> {prompt}"},
        post=True,
    )
    thread = posted["ts"]
    deadline = time.time() + wait
    last, stable = "", 0
    while time.time() < deadline:
        time.sleep(4)
        replies = call("conversations.replies", token, {"channel": channel, "ts": thread})
        answer = "\n\n".join(
            m.get("text", "")
            for m in replies.get("messages", [])[1:]
            if m.get("user") == bot or m.get("bot_profile")
        ).strip()
        if answer and answer == last:
            stable += 1
            if stable >= 2:  # unchanged for ~8 s: the bot finished writing
                return answer
        else:
            stable = 0
        last = answer
    if last:
        return last
    raise RuntimeError("no reply from the Grok Bot within the time limit")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", required=True)
    parser.add_argument("--bot", required=True, help="Grok Bot's Slack member ID")
    parser.add_argument("--wait", type=int, default=540)
    args = parser.parse_args()
    token = os.environ.get("MOA_SLACK_TOKEN", "")
    if not token:
        raise SystemExit("set MOA_SLACK_TOKEN")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    prompt = sys.stdin.read().strip()
    if not prompt:
        raise SystemExit("empty prompt")
    print(ask(token, args.channel, args.bot, prompt, args.wait))


if __name__ == "__main__":
    main()

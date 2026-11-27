"""Dashboard look: sidebar order and each agent's icon shape and colour.

Stored in prefs.json next to the account file so every browser and device shows
the same layout. Keys are "b:<bridge>~<agent>" for bridge agents and "p:<profile id>"
for AI model profiles.
"""

import json
import os
from pathlib import Path
import re
import threading

from engine import Problem

ICONS = (
    "blob", "circle", "square", "rounded", "triangle", "diamond", "pentagon",
    "hexagon", "star", "heart", "moon", "sun", "bolt", "drop", "leaf", "cloud",
    "flower", "shield", "ghost", "crown",
)
KEY = re.compile(r"[bp]:[A-Za-z0-9_~.-]{1,140}")
COLOR = re.compile(r"#[0-9a-fA-F]{6}")


class Prefs:
    def __init__(self, path=None):
        self.path = Path(path).expanduser() if path else None
        self.lock = threading.Lock()
        self.data = {"order": [], "look": {}, "hidden": []}
        self.generation = 0
        if self.path and self.path.exists():
            try:
                self.data = self._clean(json.loads(self.path.read_text(encoding="utf-8")))
            except (ValueError, Problem):
                pass

    @staticmethod
    def _clean(raw):
        if not isinstance(raw, dict):
            raise Problem("화면 설정 형식이 올바르지 않습니다.")
        order = raw.get("order", [])
        look = raw.get("look", {})
        hidden = raw.get("hidden", [])
        if (
            not isinstance(order, list)
            or not isinstance(look, dict)
            or not isinstance(hidden, list)
        ):
            raise Problem("화면 설정 형식이 올바르지 않습니다.")
        if len(order) > 300 or len(look) > 300 or len(hidden) > 300:
            raise Problem("화면 설정이 너무 큽니다.")
        clean_order = []
        for key in order:
            if isinstance(key, str) and KEY.fullmatch(key) and key not in clean_order:
                clean_order.append(key)
        clean_look = {}
        for key, value in look.items():
            if not (isinstance(key, str) and KEY.fullmatch(key) and isinstance(value, dict)):
                continue
            icon = value.get("icon")
            color = value.get("color")
            entry = {}
            if icon in ICONS:
                entry["icon"] = icon
            if isinstance(color, str) and COLOR.fullmatch(color):
                entry["color"] = color.lower()
            if entry:
                clean_look[key] = entry
        clean_hidden = sorted(
            {k for k in hidden if isinstance(k, str) and KEY.fullmatch(k)}
        )
        return {"order": clean_order, "look": clean_look, "hidden": clean_hidden}

    def get(self):
        with self.lock:
            return json.loads(json.dumps(self.data))

    def set(self, raw):
        data = self._clean(raw)
        with self.lock:
            self.data = data
            self.generation += 1
            if self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                temp = self.path.with_suffix(".tmp")
                fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(data, handle)
                os.replace(temp, self.path)
        return data

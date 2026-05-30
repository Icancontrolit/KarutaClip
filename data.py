"""
data.py — persistent storage for Karuta overlay app
Saves/loads a single data.json file next to this script.
"""

import json
import os
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data.json"

BIT_TYPES = [
    "bone", "clay", "copper", "essence", "flower",
    "ice", "iron", "leaf", "magma", "oil",
    "quartz", "salt", "stone", "sugar", "uranium",
    "wax", "wood", "wool", "zinc",
]

DEFAULT_DATA = {
    "settings": {
        "timeout_ms": 20000,   # 0 = never auto-dismiss
    },
    "favourites": [],   # {code, nickname, image_b64 (optional)}
    "tags":       [],   # {name, emoji}
    "dyes":       [],   # {code, name}
    "items":      [],   # {name, syntax}  e.g. "kuse {item} {code}"
}


def load() -> dict:
    if not DATA_FILE.exists():
        save(DEFAULT_DATA)
        return DEFAULT_DATA
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Merge missing keys from defaults
        for k, v in DEFAULT_DATA.items():
            data.setdefault(k, v)
        for k, v in DEFAULT_DATA["settings"].items():
            data["settings"].setdefault(k, v)
        return data
    except Exception as e:
        print(f"[data] Failed to load data.json: {e} — using defaults")
        return DEFAULT_DATA.copy()


def save(data: dict):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[data] Failed to save data.json: {e}")


def get_setting(key: str):
    return load()["settings"].get(key, DEFAULT_DATA["settings"].get(key))


def set_setting(key: str, value):
    data = load()
    data["settings"][key] = value
    save(data)

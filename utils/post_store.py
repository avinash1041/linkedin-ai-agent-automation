"""
utils/post_store.py
Simple JSON file-based store for pending posts.
"""

import json
import os
from datetime import datetime
from pathlib import Path

STORE_FILE = Path(__file__).parent.parent / "data" / "posts.json"


def _load() -> dict:
    STORE_FILE.parent.mkdir(exist_ok=True)
    if not STORE_FILE.exists():
        return {}
    try:
        return json.loads(STORE_FILE.read_text())
    except Exception:
        return {}


def _save(data: dict):
    STORE_FILE.parent.mkdir(exist_ok=True)
    STORE_FILE.write_text(json.dumps(data, indent=2))


def save_post(post_id: str, topic: str, post: str, hashtags: str):
    data = _load()
    data[post_id] = {
        "topic": topic,
        "post": post,
        "hashtags": hashtags,
        "status": "pending",
        "created_at": datetime.now().isoformat(),
    }
    _save(data)


def get_post(post_id: str) -> dict | None:
    return _load().get(post_id)


def update_status(post_id: str, status: str):
    data = _load()
    if post_id in data:
        data[post_id]["status"] = status
        data[post_id]["updated_at"] = datetime.now().isoformat()
        _save(data)


def list_posts() -> list:
    data = _load()
    return [{"id": k, **v} for k, v in data.items()]

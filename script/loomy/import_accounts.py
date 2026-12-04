#!/usr/bin/env python3
"""Import the signed-in account from the Loomy macOS client."""

import json
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _desktop_account_import import run_import


AUTH_PATH = Path.home() / "Library" / "Application Support" / "loomy" / "auth-session.json"


def read_account(path: Path) -> dict:
    auth = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(auth, dict):
        raise ValueError("登录态文件必须是 JSON 对象")
    session = auth.get("session")
    user_id = auth.get("userid")
    if not isinstance(session, str) or not session.strip():
        raise ValueError("登录态没有可用的 session，请在 Loomy 客户端重新登录")
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("登录态缺少 userid，请在 Loomy 客户端重新登录")
    return {"account_name": "Loomy", "user_id": user_id.strip(), "access_token": session.strip()}


if __name__ == "__main__":
    run_import("loomy", "Loomy", AUTH_PATH, read_account)

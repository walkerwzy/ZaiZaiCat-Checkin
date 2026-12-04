#!/usr/bin/env python3
"""Import the signed-in account from the LobsterAI macOS client."""

import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _desktop_account_import import run_import


DB_PATH = Path.home() / "Library" / "Application Support" / "LobsterAI" / "lobsterai.sqlite"


def read_account(path: Path) -> dict:
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            records = dict(db.execute("SELECT key, value FROM kv WHERE key IN ('auth_tokens', 'auth_user')"))
    except sqlite3.Error as exc:
        raise ValueError(f"无法读取客户端登录数据库（{exc}）") from exc

    tokens = json.loads(records.get("auth_tokens") or "{}")
    user = json.loads(records.get("auth_user") or "{}")
    access_token = tokens.get("accessToken") if isinstance(tokens, dict) else None
    if not isinstance(access_token, str) or not access_token.strip():
        raise ValueError("数据库没有可用的访问令牌，请在 LobsterAI 客户端重新登录")
    user_id = user.get("yid") if isinstance(user, dict) else None
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("数据库缺少账号 yid，请在 LobsterAI 客户端重新登录")
    nickname = user.get("nickname")
    return {
        "account_name": nickname.strip() if isinstance(nickname, str) and nickname.strip() else "LobsterAI",
        "user_id": user_id.strip(),
        "access_token": access_token.strip(),
    }


if __name__ == "__main__":
    run_import("lobsterai", "LobsterAI", DB_PATH, read_account)

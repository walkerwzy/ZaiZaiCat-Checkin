# -*- coding: utf-8 -*-
"""WorkBuddy 每日积分自动领取

通过 HTTP API 签到（读取本地登录态文件，无需打开客户端）。
- 只读登录态文件，不修改任何文件
- 不打印 token
- 结果写入同目录 checkin.log
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

# ---- 配置 ----
# WorkBuddy 签到 API（Desktop 网关）
API_BASE = "https://copilot.tencent.com/v2/billing/meter"

# 登录态文件目录：%LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth
AUTH_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "CodeBuddyExtension" / "Data" / "Public" / "auth"

BASE_DIR = Path(__file__).parent
LOG_FILE = BASE_DIR / "checkin.log"


def log(msg: str) -> None:
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_accounts() -> list:
    """从 auth 目录读取登录态（明文 JSON），按 token 去重"""
    if not AUTH_DIR.is_dir():
        log(f"ERROR: 未找到登录态目录 {AUTH_DIR}，请先打开 WorkBuddy 并登录")
        return []
    accounts, seen = [], set()
    for path in sorted(AUTH_DIR.glob("*.info")):
        name = path.stem
        try:
            session = json.loads(path.read_text(encoding="utf-8"))
            token = (session.get("auth") or {}).get("accessToken")
            if not token:
                log(f"ERROR: [{name}] 登录态中无 accessToken，请重新登录")
                continue
            if token in seen:
                continue
            seen.add(token)
            accounts.append((name, session))
        except Exception as e:
            log(f"ERROR: 解析 [{name}] 失败：{e}")
    return accounts


def api(path: str, session: dict) -> dict:
    auth = session["auth"]
    headers = {
        "Authorization": f"Bearer {auth['accessToken']}",
        "X-User-Id": session["account"]["uid"],
        "X-Domain": auth.get("domain", ""),
        "Content-Type": "application/json",
    }
    r = requests.post(f"{API_BASE}/{path}", headers=headers, json={}, timeout=30)
    return r.json()


def checkin_api(name: str, session: dict) -> bool:
    """HTTP API 签到，成功返回 True"""
    # 检查 accessToken 是否过期（毫秒时间戳；过期时需手动打开
    # WorkBuddy 刷新登录态文件后重试）
    expires_at = (session.get("auth") or {}).get("expiresAt") or 0
    if expires_at / 1000 < time.time():
        log(f"[{name}] accessToken 已过期，需启动 WorkBuddy 刷新登录态")
        return False

    try:
        status = api("checkin-status", session)
    except Exception as e:
        log(f"[{name}] 查询签到状态失败：{e}")
        return False

    data = status.get("data") or {}
    if status.get("code") != 0:
        log(f"[{name}] 查询签到状态异常：{status.get('msg')}")
        return False
    if data.get("today_checked_in"):
        log(f"[{name}] (API) 今日已签到")
        return True

    try:
        claim = api("daily-checkin", session)
    except Exception as e:
        log(f"[{name}] 领取积分失败：{e}")
        return False

    if claim.get("code") == 0:
        credit = (claim.get("data") or {}).get("credit", "?")
        log(f"[{name}] (API) 签到成功，获得积分：{credit}")
        return True
    if claim.get("code") == 10001:  # 今天已签到，请明天再来
        log(f"[{name}] (API) 今日已签到")
        return True
    log(f"[{name}] (API) 签到失败：{claim.get('msg')}")
    return False


def main() -> int:
    log("=" * 50)
    log("[WorkBuddy] 开始每日积分领取")
    log("=" * 50)
    accounts = load_accounts()
    if not accounts:
        log("ERROR: 没有可用登录态，请先打开 WorkBuddy 并登录")
        return 1
    results = [checkin_api(name, session) for name, session in accounts]
    return 0 if all(results) else 1


if __name__ == "__main__":
    code = main()
    try:
        if sys.stdin and sys.stdin.isatty():
            input("\n按回车键退出...")
    except Exception:
        pass
    sys.exit(code)
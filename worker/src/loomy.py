from datetime import datetime, timedelta, timezone

from reward_api import request_json, run_accounts


FIRST_LOGIN_URL = "https://loomyad.xunfei.cn/api/v1/points/first-login"
BUSINESS_TIMEZONE = timezone(timedelta(hours=8))


def check_in(token):
    body = request_json(
        "POST", FIRST_LOGIN_URL, headers={"Accept": "application/json", "token": token}, json={}
    )
    if body.get("code") == "100002":
        return "token_expired"
    data = body.get("data")
    if body.get("code") != "000000" or not isinstance(data, dict):
        return "checkin_failed"

    cycle_date = data.get("dailyCycleDate")
    if cycle_date and cycle_date != datetime.now(BUSINESS_TIMEZONE).date().isoformat():
        return "stale_daily_cycle"
    processed = data.get("alreadyProcessed")
    if processed is True:
        return "already_checked"
    if processed is False and type(data.get("dailyQuota")) in (int, float):
        return "checked_in"
    return "status_unknown"


def run(config):
    return run_accounts(config, "loomy", "Loomy", check_in)

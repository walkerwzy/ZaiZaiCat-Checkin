import json

from api import WorkBuddyAPI, _pick_bool
from workers import WorkerEntrypoint


def load_accounts(config):
    if not config:
        raise RuntimeError("Missing Worker Secret: WORKBUDDY_CONFIG")

    try:
        accounts = json.loads(config)["workbuddy"]["accounts"]
    except (KeyError, TypeError, ValueError):
        raise RuntimeError("WORKBUDDY_CONFIG must contain workbuddy.accounts") from None

    if not isinstance(accounts, list) or not accounts:
        raise RuntimeError("workbuddy.accounts must be a non-empty list")
    return accounts


def check_in(account):
    if not isinstance(account, dict):
        return "invalid_account"
    access_token = account.get("access_token")
    if not isinstance(access_token, str) or not access_token.strip():
        return "invalid_account"

    api = WorkBuddyAPI(
        access_token=access_token.strip(),
        uid=account.get("uid"),
        enterprise_id=account.get("enterprise_id"),
        domain=account.get("domain"),
        timeout=15,
    )
    status = api.get_checkin_status()
    if not status["success"]:
        return "token_expired" if status.get("error_type") == "token_expired" else "status_failed"
    if not status["active"]:
        return "inactive"
    if status["today_checked_in"]:
        return "already_checked"
    if _pick_bool(status["raw"], "today_checked_in", "todayCheckedIn", default=True):
        return "status_unknown"

    result = api.daily_checkin()
    if result["success"]:
        return "checked_in"
    if result.get("error_type") == "token_expired":
        return "token_expired"

    latest = api.get_checkin_status()
    if latest["success"] and latest["today_checked_in"]:
        return "already_checked"
    if latest.get("error_type") == "token_expired":
        return "token_expired"
    return "checkin_failed"


class Default(WorkerEntrypoint):
    async def scheduled(self, controller, env, ctx):
        accounts = load_accounts(getattr(self.env, "WORKBUDDY_CONFIG", None))
        failures = 0
        for index, account in enumerate(accounts, start=1):
            try:
                result = check_in(account)
            except Exception:
                result = "unexpected_error"
            print(f"WorkBuddy account #{index}: {result}")
            if result not in ("checked_in", "already_checked", "inactive"):
                failures += 1

        if failures:
            raise RuntimeError(f"WorkBuddy check-in failed for {failures} account(s)")

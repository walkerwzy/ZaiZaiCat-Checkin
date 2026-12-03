from trae_api import TraeAPI


def check_in(account):
    if not isinstance(account, dict):
        return "invalid_account"
    access_token = account.get("access_token")
    if not isinstance(access_token, str) or not access_token.strip():
        return "invalid_account"

    device_id = str(account.get("device_id") or "").strip()
    api = TraeAPI(access_token.strip(), device_id, timeout=15, retry=False)
    status = api.get_checkin_status()
    if not status["success"]:
        return "token_expired" if status.get("error_type") == "token_expired" else "status_failed"
    if not status["enable"]:
        return "inactive"
    if status["checked_in"]:
        return "already_checked"
    if status["raw"].get("checked_in") is not False:
        return "status_unknown"
    if not device_id:
        return "missing_device_id"

    result = api.claim_checkin()
    if result["success"]:
        return "checked_in"
    if result.get("error_type") == "token_expired":
        return "token_expired"

    latest = api.get_checkin_status()
    if latest["success"] and latest["checked_in"]:
        return "already_checked"
    if latest.get("error_type") == "token_expired":
        return "token_expired"
    if result.get("code") in (9074, 9095):
        return "device_rejected"
    return "checkin_failed"


def run(config):
    accounts = config.get("accounts") if isinstance(config, dict) else None
    if not isinstance(accounts, list) or not accounts:
        print("Trae: trae.accounts must be a non-empty list")
        return False

    success = True
    for index, account in enumerate(accounts, start=1):
        try:
            result = check_in(account)
        except Exception:
            result = "unexpected_error"
        print(f"Trae account #{index}: {result}")
        if result not in ("checked_in", "already_checked", "inactive"):
            success = False
    return success

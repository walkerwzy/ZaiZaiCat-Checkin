import requests


class RewardError(Exception):
    pass


def request_json(method, url, **kwargs):
    try:
        response = requests.request(method, url, timeout=15, allow_redirects=False, **kwargs)
    except requests.RequestException:
        raise RewardError("network_failed") from None
    if response.status_code in (401, 403):
        raise RewardError("token_expired")
    if not 200 <= response.status_code < 300:
        raise RewardError("request_failed")
    try:
        body = response.json()
    except ValueError:
        raise RewardError("invalid_response") from None
    if not isinstance(body, dict):
        raise RewardError("invalid_response")
    return body


def run_accounts(config, platform, label, check_in):
    accounts = config.get("accounts") if isinstance(config, dict) else None
    if not isinstance(accounts, list) or not accounts:
        print(f"{label}: {platform}.accounts must be a non-empty list")
        return False

    success = True
    for index, account in enumerate(accounts, start=1):
        token = account.get("access_token") if isinstance(account, dict) else None
        try:
            result = check_in(token.strip()) if isinstance(token, str) and token.strip() else "invalid_account"
        except RewardError as error:
            result = str(error)
        except Exception:
            result = "unexpected_error"
        print(f"{label} account #{index}: {result}")
        if result not in ("checked_in", "already_checked", "inactive"):
            success = False
    return success

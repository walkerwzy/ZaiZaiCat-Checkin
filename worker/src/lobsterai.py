import re
from functools import partial
from urllib.parse import quote
from uuid import uuid4

from reward_api import RewardError, request_json, run_accounts


BASE_URL = "https://lobsterai-server.youdao.com/api/client-activities"
UPDATE_URL = "https://api-overmind.youdao.com/openapi/get/luna/hardware/lobsterai/prod/update"
FALLBACK_VERSION = "2026.11.30"


def client_version():
    try:
        body = request_json("GET", UPDATE_URL)
    except RewardError:
        return FALLBACK_VERSION
    data = body.get("data")
    release = data.get("value") if isinstance(data, dict) else None
    version = release.get("version") if isinstance(release, dict) else None
    if isinstance(version, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}", version):
        return version
    return FALLBACK_VERSION


def activity_request(method, url, headers, **kwargs):
    body = request_json(method, url, headers=headers, **kwargs)
    data = body.get("data")
    code = body.get("code")
    if type(code) is not int or code != 0 or not isinstance(data, dict):
        raise RewardError("activity_request_failed")
    return data


def check_in(token, version):
    headers = {"Accept": "application/json", "Authorization": f"Bearer {token}", "Cache-Control": "no-store"}
    slot = activity_request("GET", f"{BASE_URL}/slot", headers, params={
        "placement": "desktop_sidebar", "clientVersion": version,
        "containerApiVersion": 2, "platform": "darwin",
    })
    slot_state = slot.get("slotState")
    if not isinstance(slot_state, str) or not slot_state:
        return "status_unknown"
    if slot_state != "available":
        return "inactive"

    activity = slot.get("activity")
    if not isinstance(activity, dict):
        return "status_unknown"
    code = activity.get("activityCode")
    revision = activity.get("configRevision")
    if not isinstance(code, str) or not code or type(revision) is not int:
        return "status_unknown"

    url = f"{BASE_URL}/{quote(code, safe='')}"
    context = activity_request(
        "GET", f"{url}/context", headers, params={"configRevision": revision}
    )
    state = context.get("state")
    claimed = state.get("claimedToday") if isinstance(state, dict) else None
    if claimed is True:
        return "already_checked"
    actions = context.get("actions")
    if claimed is not False or not isinstance(actions, list):
        return "status_unknown"
    if "check_in" not in actions:
        return "inactive"

    activity_request("POST", f"{url}/actions/check_in", headers, json={
        "configRevision": revision, "idempotencyKey": str(uuid4()), "payload": {},
    })
    return "checked_in"


def run(config):
    return run_accounts(config, "lobsterai", "LobsterAI", partial(check_in, version=client_version()))

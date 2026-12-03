import json

from workers import WorkerEntrypoint
from trae import run as run_trae
from workbuddy import run as run_workbuddy


CHECKIN_RUNNERS = {"workbuddy": run_workbuddy, "trae": run_trae}


def load_config(env):
    secret_name = "CHECKIN_CONFIG"
    raw_config = getattr(env, secret_name, None)
    if raw_config is None:
        secret_name = "WORKBUDDY_CONFIG"
        raw_config = getattr(env, secret_name, None)
    if raw_config is None:
        raise RuntimeError("Missing Worker Secret: CHECKIN_CONFIG (or WORKBUDDY_CONFIG)")

    try:
        config = json.loads(raw_config)
    except (TypeError, ValueError):
        raise RuntimeError(f"{secret_name} must be a JSON object") from None
    if not isinstance(config, dict):
        raise RuntimeError(f"{secret_name} must be a JSON object")
    return config


class Default(WorkerEntrypoint):
    async def scheduled(self, controller, env, ctx):
        config = load_config(self.env)
        platforms = [name for name in CHECKIN_RUNNERS if name in config]
        if not platforms:
            raise RuntimeError("No supported check-in platform in configuration")

        failures = [name for name in platforms if not CHECKIN_RUNNERS[name](config[name])]
        if failures:
            raise RuntimeError(f"Check-in failed: {', '.join(failures)}")

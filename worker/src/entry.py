from pyodide.ffi import JsProxy
from workers import WorkerEntrypoint
from lobsterai import run as run_lobsterai
from loomy import run as run_loomy
from trae import run as run_trae
from workbuddy import run as run_workbuddy


CHECKIN_RUNNERS = {
    "workbuddy": run_workbuddy,
    "trae": run_trae,
    "loomy": run_loomy,
    "lobsterai": run_lobsterai,
}


def load_config(env):
    config = getattr(env, "CHECKIN_CONFIG", None)
    if config is None:
        raise RuntimeError("Missing Worker JSON binding: CHECKIN_CONFIG")
    if isinstance(config, JsProxy):
        config = config.to_py()
    if not isinstance(config, dict):
        raise RuntimeError("CHECKIN_CONFIG must be a JSON object")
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

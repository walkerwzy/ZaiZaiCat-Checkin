"""CLI and config writing shared by macOS account importers."""

import argparse
import fcntl
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Callable


CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "token.json"


def merge_account(path: Path, platform: str, account: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    directory_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(directory_fd, fcntl.LOCK_EX)
        config = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if not isinstance(config, dict):
            raise ValueError("配置文件顶层必须是 JSON 对象")
        node = config.setdefault(platform, {})
        if not isinstance(node, dict):
            raise ValueError(f"{platform} 配置必须是 JSON 对象")
        accounts = node.setdefault("accounts", [])
        if not isinstance(accounts, list):
            raise ValueError(f"{platform}.accounts 必须是数组")

        for existing in accounts:
            if isinstance(existing, dict) and str(existing.get("user_id")) == account["user_id"]:
                existing.update(user_id=account["user_id"], access_token=account["access_token"])
                existing.setdefault("account_name", account["account_name"])
                break
        else:
            accounts.append(account)

        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as file:
            temporary_path = Path(file.name)
            try:
                json.dump(config, file, ensure_ascii=False, indent=2)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
                os.replace(temporary_path, path)
            finally:
                temporary_path.unlink(missing_ok=True)
    finally:
        os.close(directory_fd)


def run_import(
    platform: str, app_name: str, default_source: Path, read_account: Callable[[Path], dict]
) -> None:
    parser = argparse.ArgumentParser(description=f"导入已登录的 {app_name} macOS 客户端账号")
    parser.add_argument("--path", type=Path, default=default_source, help="指定本机登录态文件")
    parser.add_argument("--config", type=Path, default=CONFIG_PATH, help="指定输出配置文件")
    parser.add_argument("--list", action="store_true", help="只预览导入结果")
    args = parser.parse_args()

    try:
        source = args.path.expanduser()
        if not source.is_file():
            raise ValueError(f"找不到登录态文件 {source}，请先在客户端登录")
        account = read_account(source)
        if args.list:
            print(f"发现 1 个 {app_name} 账号（预览，未写入配置）")
            return
        config_path = args.config.expanduser().resolve()
        merge_account(config_path, platform, account)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{app_name} 导入失败：{exc}\n")
    print(f"已将 {app_name} 账号写入 {config_path} 的 {platform}.accounts")

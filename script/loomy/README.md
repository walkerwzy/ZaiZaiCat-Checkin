# Loomy macOS 登录态导入

在 Loomy 桌面客户端登录后，从仓库根目录运行：

```bash
python3 script/loomy/import_accounts.py --list
python3 script/loomy/import_accounts.py
```

脚本读取 `~/Library/Application Support/loomy/auth-session.json`，把 `session` 和 `userid` 分别写为 `config/token.json` 中 `loomy.accounts` 的 `access_token` 和 `user_id`。再次导入同一账号会更新令牌并保留已有账号名。

`--path` 可指定登录态文件，`--config` 可指定输出配置。脚本只需 Python 标准库。

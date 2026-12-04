# LobsterAI macOS 登录态导入

在 LobsterAI 桌面客户端登录后，从仓库根目录运行：

```bash
python3 script/lobsterai/import_accounts.py --list
python3 script/lobsterai/import_accounts.py
```

脚本以只读方式打开 `~/Library/Application Support/LobsterAI/lobsterai.sqlite`，读取当前账号的访问令牌和用户 ID，写入 `config/token.json` 的 `lobsterai.accounts`。再次导入同一账号会更新令牌并保留已有账号名。

`--path` 可指定数据库文件，`--config` 可指定输出配置。脚本只需 Python 标准库。

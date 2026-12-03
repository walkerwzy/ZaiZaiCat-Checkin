# Cloudflare Worker 部署教程

这是 WorkBuddy 和 Trae CN 共用的 Worker 部署目录。Worker 不开公网入口，Cron 每天北京时间 **08:30、14:30、20:30** 触发。两个平台都先查状态，确认未签到才提交。仅在账号和活动允许自动化时使用。

## 1. 准备 Cloudflare 部署凭据

部署凭据和签到凭据是两回事：`CLOUDFLARE_API_TOKEN` 让 Wrangler 发布 Worker；`CHECKIN_CONFIG` 让已经运行的 Worker 签到。Codex 的 Cloudflare MCP OAuth 登录不会生成 GitHub Actions 所需的部署令牌。GitHub 上已经填过部署凭据的话，无需重新创建或填写。

1. 在 Cloudflare 后台选择要部署的账号，进入 **Account API tokens → Create Token**。
2. 在 **Permission policies** 打开 **Custom** 下拉菜单，选择 **Edit Cloudflare Workers**，权限限制到该账号。确认并创建令牌；令牌值只显示一次，直接复制到 GitHub Secret 或本地凭据文件，不要发到对话、日志或源码里。
3. 复制同一账号的 **Account ID**（不是 Zone ID），作为 `CLOUDFLARE_ACCOUNT_ID`。

只想本地部署时，也可以改用 `npx wrangler login`，不用创建 API Token 或填写本地凭据文件；GitHub Actions 仍需要部署令牌。

## 2. 本地部署

需要 Node.js 22.12+、Python 3.12+ 和 `uv`。如果用 API Token，编辑本目录的 `.deploy.env`，取消下面两项的注释并填值。如果没有这个文件，用 `cp worker/deploy.env.example worker/.deploy.env` 从仓库根目录创建。以点开头的文件在默认视图中隐藏，可运行 `ls -la worker` 查看。

```dotenv
CLOUDFLARE_ACCOUNT_ID=your-account-id
CLOUDFLARE_API_TOKEN=your-deployment-token
```

本地部署优先使用终端环境变量，其次由 `uv` 读取 `worker/.deploy.env`。也可以使用 Wrangler 登录态。`.deploy.env` 已被 Git 忽略，使用这个文件名可避免 Wrangler 自动加载其中的部署凭据作为运行时变量。

从仓库根目录运行：

```bash
bash worker/deploy.sh --dry-run
bash worker/deploy.sh
```

第一条只检查打包，第二条将 Worker 和 Cron 部署到 `auth_checker`。部署使用 Cloudflare 后台已有的签到凭据。

## 3. 配置 GitHub 自动部署

在 GitHub 仓库的 **Settings → Secrets and variables → Actions** 添加：

| 标签 | 名称 | 值 |
| --- | --- | --- |
| Secrets | `CLOUDFLARE_API_TOKEN` | Cloudflare 部署令牌 |
| Variables | `CLOUDFLARE_ACCOUNT_ID` | Cloudflare 账号 ID |

推送到 `main` 时，Actions 会把这两项作为进程环境变量传给 `worker/deploy.sh`。Actions 不读取本地 dotenv，也不需要签到凭据。若要发布本次迁移，推送新提交；重新运行过往的 Action 不会包含本次改动。

## 4. 在 Worker 后台配置签到凭据

部署成功后，进入 Cloudflare **Workers & Pages → auth_checker → Settings → Variables and Secrets**，添加类型为 **Secret**、名称为 `CHECKIN_CONFIG` 的绑定。

值填本地 `config/token.json` 中需要运行的平台配置。Trae CN 使用 `script/trae/import_accounts.py` 导出的桌面 `access_token` 和该账号已注册的 `device_id`。

```json
{
  "workbuddy": { "accounts": [{ "access_token": "your-workbuddy-access-token" }] },
  "trae": { "accounts": [{ "access_token": "your-trae-access-token", "device_id": "your-registered-device-id" }] }
}
```

Worker 会读取 `workbuddy` 和 `trae` 节点，忽略其他平台的配置。两个平台的令牌均由本地重新导出后更新 Secret。请仅在 Secret 中存放这份配置，Cloudflare 部署令牌按前面的步骤单独设置。

旧的 `WORKBUDDY_CONFIG` 不用删除或重填：只在 `CHECKIN_CONFIG` 尚未设置时作为回退。两个 Secret 都设了就只用 `CHECKIN_CONFIG`；如果新值格式有误，会报错而不是悄悄切回旧值。若只想继续跑 WorkBuddy、暂不把完整配置放到 Cloudflare，留用旧 Secret 即可。

如果用 Wrangler 在本地模拟 Worker，可将同一段 JSON 写成 `CHECKIN_CONFIG='…'` 放在 `worker/.dev.vars`。无论本地还是线上，Python 都从 Worker 的 `self.env` 读取绑定。

## 5. 确认签到结果

在 Cloudflare 的 Worker Logs 中可以按 `WorkBuddy` 和 `Trae` 查看结果。`checked_in` 表示签到成功，`already_checked` 表示已签，`inactive` 表示活动未开或不适用。遇到 `token_expired`，重新在本地导出并更新正在使用的 Secret。Trae 出现 `missing_device_id` 或 `device_rejected` 时，核对该账号导出的注册设备 ID。

官方参考：[GitHub Actions 部署](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/) · [Workers Secrets](https://developers.cloudflare.com/workers/configuration/secrets/)。

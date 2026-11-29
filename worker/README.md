# Cloudflare Worker 部署教程

这是项目共用的 Worker 部署目录。目前只启用 WorkBuddy；其他平台的配置可以保留，但不会执行。Worker 不开公网入口，Cron 每天北京时间 **08:30、14:30、20:30** 触发。WorkBuddy 先查状态，确认未签到才提交。仅在账号和活动允许自动化时使用。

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

`deploy.sh` 用 `uv` 读取 dotenv，不当作 Shell 脚本执行。终端环境变量优先；其次为新的 `worker/.deploy.env`，最后为旧的 `script/workbuddy/worker/.deploy.env`。不填文件也可以用 Wrangler 登录态。`.deploy.env` 已被 Git 忽略，特意不叫 `.env`，避免被 Wrangler 当成本地 Worker 的运行时变量加载。

从仓库根目录运行：

```bash
bash worker/deploy.sh --dry-run
bash worker/deploy.sh
```

第一条只检查打包；第二条部署 Worker 和 Cron。为避免另建 Worker 或重复注册定时任务，线上名称仍是 `workbuddy-checkin`。旧命令 `bash script/workbuddy/worker/deploy.sh` 会转发到新入口。两种方式都不会读取或上传本地 `config/token.json`。

## 3. 配置 GitHub 自动部署

在 GitHub 仓库的 **Settings → Secrets and variables → Actions** 添加：

| 标签 | 名称 | 值 |
| --- | --- | --- |
| Secrets | `CLOUDFLARE_API_TOKEN` | Cloudflare 部署令牌 |
| Variables | `CLOUDFLARE_ACCOUNT_ID` | Cloudflare 账号 ID |

推送到 `main` 时，Actions 会把这两项作为进程环境变量传给 `worker/deploy.sh`。Actions 不读取本地 dotenv，也不需要签到凭据。若要发布本次迁移，推送新提交；重新运行过往的 Action 不会包含本次改动。

## 4. 在 Worker 后台配置签到凭据

部署成功后，进入 Cloudflare **Workers & Pages → workbuddy-checkin → Settings → Variables and Secrets**，添加类型为 **Secret**、名称为 `CHECKIN_CONFIG` 的绑定。

值填本地 `config/token.json` 的**完整 JSON 文本**，不必筛到 `workbuddy` 节点，也不用改动本地导出脚本。例如：

```json
{
  "workbuddy": { "accounts": [{ "access_token": "your-workbuddy-access-token" }] },
  "another_platform": { "token": "another-platform-token" }
}
```

Worker 只把 `workbuddy` 节点交给已启用的签到模块，不会使用其他节点或自动续期。但把完整配置放入 Secret 意味着其他平台的凭据也会存入 Cloudflare；不要把文件放入源码、部署包或 GitHub Actions，也不要把 Cloudflare 部署令牌混入这份配置。

旧的 `WORKBUDDY_CONFIG` 不用删除或重填：只在 `CHECKIN_CONFIG` 尚未设置时作为回退。两个 Secret 都设了就只用 `CHECKIN_CONFIG`；如果新值格式有误，会报错而不是悄悄切回旧值。若只想继续跑 WorkBuddy、暂不把完整配置放到 Cloudflare，留用旧 Secret 即可。

如果用 Wrangler 在本地模拟 Worker，可将同一段 JSON 写成 `CHECKIN_CONFIG='…'` 放在 `worker/.dev.vars`；它只用于本地运行，不会上传。旧目录已有 `.dev.vars` 的话，可以手动移到新目录，旧键名仍可用。无论本地还是线上，Python 都从 Worker 的 `self.env` 读取绑定。

## 5. 确认签到结果

在 Cloudflare 的 Worker Logs 查看 Cron 运行：`checked_in` 表示签到成功，`already_checked` 表示已签，`inactive` 表示活动未开或不适用。遇到 `token_expired`，重新在本地导出并更新正在使用的 Secret 即可，不用改代码或重新跑部署脚本。三次定时能弥补部分临时故障，但不能替代有效的签到令牌。

官方参考：[GitHub Actions 部署](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/) · [Workers Secrets](https://developers.cloudflare.com/workers/configuration/secrets/)。

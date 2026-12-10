---
name: claude-account-clean
description: 在 macOS 上做 Claude 换号彻底清场：先只读盘点、再备份并定向清理 Claude Code、Claude Desktop、系统钥匙串与浏览器的旧账号登录态、缓存及设备记录，同时保留对话历史、Skills、Hooks、MCP 与项目代码；清理完成后提供环境自检与可选的 Claude NetGuard 断网保护工具。适用于换号清场或封号后重开环境。不用于绕过平台验证或解除已封账号限制。
---

# Claude 换号彻底清理（macOS）

本 Skill 专用于 macOS 上**换新 Claude 账号前的彻底清场**，只保留一套完整的彻底清理流程（先只读盘点、确认后先备份再清理）；另外**可选随附** `Claude NetGuard v2.0.4` 断网保护安装包，用户按需决定是否安装。

## 绝对边界与保护原则

1. **绝不删除或修改个人资产**：
   - `~/.claude/` 下的 `CLAUDE.md`、`projects`、`sessions`、`history.jsonl`、`file-history`、`skills`、`plugins`、`hooks`、`commands`、`agents`、`scripts`、`mcp-servers`、`usage-data`、`plans`、`tasks`、`todos`、`settings.json`、`settings.local.json`、`session-env`、`scheduled-tasks`、`debug`。
   - Claude Desktop 的 `claude_desktop_config.json`（MCP 配置）以及本地会话目录（`claude-code-sessions`、`local-agent-mode-sessions`、`scratch-workspaces`）。
   - 任何用户项目代码、Git 仓库、其他软件数据。
2. **先备份、只移废纸篓、不永久 `rm -rf`**：
   - 所有将删除或修改的文件，先完整复制到权限为 `0700` 的 `~/ClaudeBackups/claude-account-clean-<时间戳>/` 并逐文件做 SHA-256 校验，再将移除目标移入 `~/.Trash/claude-account-clean-<时间戳>/`。
   - 绝不在输出或日志中打印任何 Token、Cookie 值、钥匙串密码或环境变量值。
3. **防自杀守卫**：
   - **如果当前正在执行本 Skill 的工具本身就是 Claude Code**，严禁让 Claude Code 清理自身正在使用的 `~/.claude`。只运行只读审计命令，把完整清单展示给用户，提醒用户切到 Codex、Gemini CLI 或普通 macOS 终端中执行清理命令。
4. **诚实说明技术边界**：
   - 本 Skill 清理的是本机可见的缓存、登录态、JSON 标识和登录钥匙串项，**不能解除已封账号的封禁**，也**不能删除或重置受 Apple 签名保护的硬件安全区密钥（如 `Q6L2SF6YDW.com.anthropic.claude.hwkey`）**。

---

## 标准执行流程

### 第 1 步：只读盘点（默认零改动）

先运行只读审计，不修改任何文件，向用户展示本机真实存在的残留清单：

```bash
python3 scripts/cleanup.py --audit
```

审计会自动覆盖以下 6 块并输出结构化报告（仅输出路径、键名、数量和条目名，不输出敏感值）：
1. **Claude Code**：缓存、日志、`.credentials.json`、`.claude/policy-limits.json*`、`.claude/remote-settings.json*`、`~/.config/claude-code`、`~/.claude.json`（及 `~/.claude/.claude.json`、`.claude/backups`）中的 27 个账号/隐藏缓存键与 `userID`/`machineID`/`anonymousId`。
2. **Claude Desktop**：可再生缓存、`Cookies`/`Local Storage`/`Session Storage`/`IndexedDB`/`Preferences`/`TransportSecurity`/`WebStorage`/`DIPS`、`ant-did`/`ant-device-registry.json`、`config.json` 账号键、以及 `Claude-3p`、`HTTPStorages`、`WebKit`、`ByHost/*.plist`、`com.anthropic.claudefordesktop.plist`、`savedState`。
3. **macOS 登录钥匙串**：仅列服务名，检查 `Claude Code-credentials`、`Claude Safe Storage`、`Claude Code-write-check` 及其他带 `claude`/`anthropic` 的登录钥匙串项。
4. **全浏览器只读盘点**：扫描 Chrome（`Default` 及所有 `Profile N`）、Edge、Arc、Brave、Safari 中命中 `claude.ai`、`claude.com`、`anthropic.com`、`stripe.com`、`link.com` 的站点存储以及 Claude 官方 Chrome 扩展（`fcoeoabgfenejglbffodgkkbkcdhcgfn`）。
5. **Shell 环境变量**：扫描 `.zshrc`、`.zprofile`、`.bashrc`、`.bash_profile` 中 `ANTHROPIC_`、`CLAUDE_` 变量名。
6. **IDE 插件与第三方客户端**：检查 VS Code、Cursor、Windsurf 的 Claude 扩展，以及 OpenBot、Orca 等客户端的提醒。

### 第 2 步：退出 Claude 并在真实终端执行彻底清理

向用户展示第 1 步扫出的清单并说明本次换号彻底清理会执行的动作：
- 清理 Claude Code & Desktop 全部可再生缓存、策略/远端配置缓存（`policy-limits.json*`、`remote-settings.json*`）、`~/.config/claude-code` 与日志；
- 清理 `.claude/.credentials.json` 及 `~/.claude.json`（含 `~/.claude/.claude.json` 与 `.claude/backups` 滚动备份）里的 27 个账号/隐藏缓存键与 `firstStartTime`；
- 轮换 `~/.claude.json`（含 `~/.claude/.claude.json` 及滚动备份）里的 `userID`、`machineID`、`anonymousId`；
- 定向清理 Claude Desktop 的 `Cookies`、`Local Storage`、`Session Storage`、`IndexedDB`、`Network`、`Preferences`、`TransportSecurity`、`WebStorage`、`DIPS`、`ant-did`、`ant-device-registry.json`、`config.json` 账号键，以及 `Claude-3p`、`HTTPStorages`、`WebKit`、`ByHost/*.plist`、`.plist`、`savedState`（**100% 保留 `claude_desktop_config.json` 与本地会话**）；
- 自动删除 macOS 登录钥匙串中的 3 条标准项：`Claude Code-credentials`、`Claude Safe Storage`、`Claude Code-write-check`（绝不读取其密码值）；若第 1 步审计发现其他自定义含 `claude`/`anthropic` 的钥匙串条目，提示用户在「钥匙串访问」中手动核对删除。

请用户先正常退出 Claude Desktop、Claude Code 进程，**以及 Chrome / Edge / Arc / Brave**（如果浏览器已退出，脚本会自动备份并精准清理 5 个目标域名的 Cookies 与 IndexedDB，绝不碰书签/密码和其他网站；未退出则安全跳过不强杀），然后在真实终端运行（**禁止用管道 `echo 确认 | ...` 绕过人工确认**）：

```bash
python3 scripts/cleanup.py --apply
```

用户在终端输入 `确认` 后执行备份与清理。结束后向用户汇报备份目录、废纸篓批次路径、已清理/轮换项以及任何失败或跳过项。

### 第 3 步：彻底隔离浏览器（不要只点“退出登录”）与周边核对

已退出的 Chrome / Edge / Arc / Brave 的目标域名 Cookies 与 IndexedDB 已由脚本自动清理完毕（收藏夹、密码与其他网站 100% 保留）。阅读 [`references/browser-cleanup.md`](references/browser-cleanup.md) 引导用户二选一并核对 Google 登录态：
- **首选最稳做法：新建独立浏览器 Profile**。在 Chrome / Edge 右上角点头像 →「添加」一个新的用户资料，以后这个新资料**只登新的 Claude 账号**，不和旧号混用；
- **如果必须在原浏览器里用：彻底清站点数据**。打开浏览器设置 → 隐私与安全 → 第三方/站点数据（如 `chrome://settings/content/all`），分别搜索 `claude.ai`、`claude.com`、`anthropic.com`、`stripe.com`、`link.com`（含 Stripe Link），把 **Cookie、LocalStorage、IndexedDB、Service Worker** 全部删干净，**然后重启浏览器**；
- **核对 Google 登录态**：如果之前是用旧 Gmail 一键登录的，确保在新浏览器 Profile（或原浏览器）里**不要再登录那个被封过的旧 Google 账号**；
- 如用过 Safari，在 Safari 设置 → 隐私 → 管理网站数据中删除上述域名；
- 若审计到 `.zshrc` 环境变量或 VS Code / Cursor / OpenBot 等插件授权，一并提醒退出或清理。

### 第 4 步：复查、换号前体检与（可选）安装断网保护

阅读 [`references/post-clean-checklist.md`](references/post-clean-checklist.md) 引导用户完成收尾：
1. **二次只读复查**：再次运行 `python3 scripts/cleanup.py --audit` 确认残留已清净。
2. **登新号前 4 项网络自检**：换新 IP（独享家宽/静态住宅）、关闭 IPv6、打开代理 TUN 模式、在 `https://ip.net.coffee/claude` 与 `https://test-ipv6.com` 核对无泄露且终端 `curl -s https://ipinfo.io/json` 与浏览器出口完全一致。
3. **（可选）询问用户是否需要安装随附的断网保护工具 `Claude NetGuard`**：
   - **不要默认自动打开安装包**，先询问用户是否需要安装断网保护；如果用户只做本地清理或已有其他防护，直接跳过本步即可。
   - 若用户需要，再运行 `open "assets/Claude-NetGuard-v2.0.4-macOS-Universal.dmg"` 打开镜像（支持 Apple Silicon 与 Intel，内含图形化安装器与一键卸载器），引导其双击安装器完成安装。
4. **提醒后续销毁备份**：新号正常稳定使用后，提醒用户自行删掉 `~/ClaudeBackups/claude-account-clean-*` 并清空废纸篓，避免旧凭据长期留在磁盘。

### 第 5 步：用完即走（移除本一次性 Skill）

本 Skill 属于一次性清理工具，全部清理与复查完成后即可移除，避免常驻占用 AI 上下文（如果刚才安装了 `Claude NetGuard`，它已独立安装到系统，移除本 Skill 不影响其运行）：

```bash
npx skills remove claude-account-clean
```

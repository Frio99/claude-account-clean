---
name: claude-account-clean
description: 在 macOS 上全面审计、备份并定向清理 Claude Code、Claude Desktop、系统钥匙串与浏览器的旧账号登录态、缓存及设备记录，同时保留对话历史、Skills、Hooks、MCP 与项目代码；清理完成后引导环境自检与安装随附的 Claude NetGuard 断网保护工具。适用于换号清场、退出旧账号、登录异常排障或卸载前整理。不用于绕过平台验证或解除已封账号限制。
---

# Claude 账号与本机痕迹全量安全清理（macOS）

本 Skill 用于在 macOS 上安全盘点并清理旧 Claude 账号的本地残留，支持**温和清（`safe`）**与**换号彻底清（`full`）**两档模式，并随附 `Claude NetGuard v2.0.4` 断网保护安装包供清理完成后按需安装。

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
1. **Claude Code**：缓存、日志、`.credentials.json`、`~/.claude.json` 中的 27 个账号/隐藏缓存键、`userID`/`machineID`/`anonymousId` 及 `.claude/backups`。
2. **Claude Desktop**：可再生缓存、`Cookies`/`Local Storage`/`Session Storage`/`IndexedDB`/`Preferences`/`TransportSecurity`/`WebStorage`/`DIPS`、`ant-did`/`ant-device-registry.json`、`config.json` 账号键、以及 `Claude-3p`、`HTTPStorages`、`WebKit`、`ByHost/*.plist`、`com.anthropic.claudefordesktop.plist`、`savedState`。
3. **macOS 登录钥匙串**：仅列服务名，检查 `Claude Code-credentials`、`Claude Safe Storage`、`Claude Code-write-check` 及其他带 `claude`/`anthropic` 的登录钥匙串项。
4. **全浏览器只读盘点**：扫描 Chrome（`Default` 及所有 `Profile N`）、Edge、Arc、Brave、Safari 中命中 `claude.ai`、`claude.com`、`anthropic.com`、`stripe.com`、`link.com` 的站点存储以及 Claude 官方 Chrome 扩展（`fcoeoabgfenejglbffodgkkbkcdhcgfn`）。
5. **Shell 环境变量**：扫描 `.zshrc`、`.zprofile`、`.bashrc`、`.bash_profile` 中 `ANTHROPIC_`、`CLAUDE_` 变量名。
6. **IDE 插件与第三方客户端**：检查 VS Code、Cursor、Windsurf 的 Claude 扩展，以及 OpenBot、Orca 等客户端的提醒。

### 第 2 步：让用户确认清理档位

把第 1 步扫出来的清单展示给用户，请用户明确选择档位（不要替用户默认升级到 `full`）：

- **`safe`（温和清 — 适合普通排障、重新登录）**：
  - 清理 Claude Code & Desktop 可再生缓存与日志；
  - 清理 `.claude/.credentials.json` 及 `.claude.json` 中的 27 个账号/隐藏缓存键；
  - **保留** `userID`/`machineID`、macOS 钥匙串、Desktop Cookie 与设备记录。
- **`full`（换号彻底清 — 适合封号后准备登新号）**：
  - 包含 `safe` 全部清理项；
  - 轮换 `~/.claude.json` 及 `.claude/backups/.claude.json.backup.*` 中的 `userID`、`machineID`、`anonymousId`；
  - 定向清理 Claude Desktop 的 `Cookies`、`Local Storage`、`Session Storage`、`IndexedDB`、`Network`、`Preferences`、`TransportSecurity`、`WebStorage`、`DIPS`、`ant-did`、`ant-device-registry.json`、`config.json` 账号键，以及 `Claude-3p`、`HTTPStorages`、`WebKit`、`ByHost/*.plist`、`.plist`、`savedState`（**保留 `claude_desktop_config.json` 与本地会话**）；
  - 删除 macOS 登录钥匙串中的 `Claude Code-credentials`、`Claude Safe Storage`、`Claude Code-write-check`（脚本不会读取其内容）。

### 第 3 步：退出 Claude 并在真实终端执行

1. 提醒用户先正常退出 Claude Desktop 和所有运行中的 Claude Code 进程（脚本检测到残留进程会自动停止，绝不强杀）。
2. 在真实终端执行对应档位（**禁止用管道 `echo CONFIRM | ...` 绕过人工确认**）：

```bash
# 温和清
python3 scripts/cleanup.py --scope safe --apply

# 换号彻底清
python3 scripts/cleanup.py --scope full --apply
```

3. 用户核对脚本展开的最终清单后，手打 `CONFIRM` 开始备份并清理。
4. 清理完成后，向用户汇报：备份目录路径、废纸篓批次路径、已清理/轮换项目、以及任何失败或跳过的项目（若中途失败，严禁宣称全部成功）。

### 第 4 步：引导完成浏览器与周边手动收尾

Python 脚本**故意不直接改写浏览器 SQLite / LevelDB 数据库**（防止损坏其他站点登录态）。根据第 1 步审计出的本机实际命中的浏览器与 Profile，阅读 [`references/browser-cleanup.md`](references/browser-cleanup.md) 并给出针对性的分步指引：
- 清理 `claude.ai`、`claude.com`、`anthropic.com`、`stripe.com`、`link.com` 的站点数据；
- 如果准备换新号，强烈建议直接新建一个全新的独立 Chrome / Edge Profile；
- 若审计到 `.zshrc` 环境变量或 VS Code / Cursor / OpenBot 等插件授权，一并提醒退出或清理。

### 第 5 步：复查、换号前体检与引导安装断网保护（Claude NetGuard）

阅读 [`references/post-clean-checklist.md`](references/post-clean-checklist.md) 引导用户完成最后 3 件事：
1. **二次只读复查**：再次运行 `python3 scripts/cleanup.py --audit` 确认残留已清净。
2. **登新号前 4 项网络自检**：换新 IP（独享家宽/静态住宅）、关闭 IPv6、打开代理 TUN 模式、在 `https://ip.net.coffee/claude` 与 `https://test-ipv6.com` 核对无泄露且终端 `curl -s https://ipinfo.io/json` 与浏览器出口完全一致。
3. **引导安装随附的断网保护工具（可选，强烈推荐）**：
   - 本 Skill 已内置 `assets/Claude-NetGuard-v2.0.4-macOS-Universal.dmg`（支持 Apple Silicon 与 Intel，已修复旧版句柄与线程池卡死问题，内含图形化安装器与一键卸载器）。
   - 向用户说明它的作用：**在代理断线、节点漂移或 Mac 休眠唤醒的那 1～2 秒自动阻断 Claude 流量，防止国内真实 IP 裸奔泄露**。
   - 用户同意后，运行 `open "assets/Claude-NetGuard-v2.0.4-macOS-Universal.dmg"` 打开镜像，引导其双击安装器完成安装，并提醒若以后不需要，直接双击镜像里的「卸载 Claude NetGuard.app」即可干净卸载。
4. **提醒后续销毁备份**：新号正常稳定使用后，提醒用户自行删掉 `~/ClaudeBackups/claude-account-clean-*` 并清空废纸篓，避免旧凭据长期留在磁盘。

### 第 6 步：用完即走（可选移除本 Skill）

本 Skill 属于一次性清理工具，全部清理、复查与断网保护安装完成后即可移除，避免常驻占用 AI 上下文（菜单栏里的 `Claude NetGuard` 会继续保留运行）：

```bash
npx skills remove claude-account-clean
```

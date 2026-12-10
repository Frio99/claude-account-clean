---
name: claude-account-clean
description: 在 macOS 上做 Claude 换号彻底清场：先只读盘点、再备份并定向清理 Claude Code、Claude Desktop、系统钥匙串与浏览器的旧账号登录态、缓存及设备记录，同时保留对话历史、Skills、Hooks、MCP 与项目代码；清理完成后提供环境自检与可选的 Claude NetGuard 断网保护工具。适用于换号清场或封号后重开环境。不用于绕过平台验证或解除已封账号限制。
---

# Claude 换号彻底清理（macOS）

本 Skill 专用于 macOS 上**换新 Claude 账号前的彻底清场**，只保留一套完整的彻底清理流程（先只读盘点、确认后先备份再清理）；另外**可选随附** `Claude NetGuard v2.0.4` 断网保护安装包，用户按需决定是否安装。

## 沟通原则（非常重要：全程说人话）

面向用户汇报和引导时，**一律用普通人一眼能看懂的大白话**，严禁把脚本输出的原始 JSON、一长串隐藏路径（如 `HTTPStorages`、`ByHost`、`DIPS`、`Trust Tokens`、`ant-did`、`SHA-256`、`IndexedDB`、`LocalStorage`、`27 个键名`）直接甩给用户：
- 汇报盘点结果时，直接按「**查到了哪些旧账号残留**」+「**哪些重要东西完全不会动**」两块，用简短白话总结（例如：“查到电脑上还留着旧号登录记录、桌面端缓存、3 条系统钥匙串记录，以及 Chrome 里残留的网站登录数据”）。
- 只有用户主动追问技术细节时，才展开具体文件路径或技术名词。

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

先运行只读扫描（不会修改任何文件），再**把结果翻译成通俗白话**列给用户看：

```bash
python3 scripts/cleanup.py --audit
```

向用户汇报时，用简短清晰的清单说明查到了哪几类残留（不贴原始 JSON，也不打印任何密码/密钥）：
1. **命令行版 Claude（Claude Code）**：旧账号登录信息、缓存和设备记录；
2. **桌面版 Claude 客户端**：旧账号登录状态、缓存和设备信息；
3. **苹果系统钥匙串**：记住的旧 Claude 密码/登录凭据；
4. **浏览器**：Chrome / Edge / Arc / Brave / Safari 里残留的 Claude 和付款网站登录数据；
5. **电脑环境变量与其他软件**：终端配置文件里残余的旧密钥设置，以及编辑器插件/第三方客户端的旧登录状态。

同时明确向用户承诺：**聊天记录、自己配的指令/插件、电脑里的项目代码、浏览器收藏夹和其他网站密码，一个都不会动。**

### 第 2 步：退出软件 → 确认后先备份再清理

先让用户正常关闭 Claude 客户端、命令行版 Claude，以及 Chrome / Edge / Arc / Brave（**关掉浏览器后，工具能自动把里面的 Claude/付款网站记录顺手清掉，书签密码和其他网站完全不受影响**；没关也没关系，会自动跳过）。

然后请用户在终端里运行清理命令，并手动输入 **`确认`**（不能跳过人工确认）：

```bash
python3 scripts/cleanup.py --apply
```

脚本会自动完成以下动作（给用户说明白即可，不用讲底层细节）：
- **先留后路**：动任何文件前先自动存一份备份，删掉的东西也只放进废纸篓，随时能找回；
- **清掉旧号痕迹**：退出旧账号、清干净本地缓存和设备记录，并给电脑换一套新的设备编号，避免新号被认成老号；
- **清理系统密码记录**：自动删掉系统钥匙串里常见的 3 条旧 Claude 登录记录（如果第 1 步还查到其他带 `claude`/`anthropic` 的自定义记录，提醒用户打开「钥匙串访问」手动删一下）；
- **自动清理已关闭浏览器的旧记录**：只清 Claude 和付款相关网站，收藏夹、密码和其他网站原封不动。

清完后用几句大白话告诉用户：清理成功了、备份存在哪、有没有哪项被跳过（比如当时浏览器没关）。

### 第 3 步：彻底隔离浏览器（别只点“退出登录”）

阅读 [`references/browser-cleanup.md`](references/browser-cleanup.md)，用通俗的话给用户两个选法，并提醒检查旧谷歌账号：
- **最省心、最稳的做法（推荐）**：直接在 Chrome 或 Edge 右上角点头像 →「添加」新建一个浏览器分身（新用户资料），以后这个新分身**只用来登新的 Claude 账号**，彻底和旧号隔开；
- **如果必须留在原来的浏览器里用**：打开浏览器设置 → 隐私与安全 → 网站数据，依次搜索 `claude.ai`、`claude.com`、`anthropic.com`、`stripe.com`、`link.com`，把搜出来的全部点垃圾桶删掉，**然后彻底关掉浏览器重新打开**；
- **检查一下谷歌账号**：如果以前是用旧 Gmail 一键登录的，千万别在新浏览器分身里再登那个被封过的旧谷歌账号；
- 如果用过 Safari，也按同样方法在 Safari 设置 → 隐私 → 管理网站数据里删掉这几个网站；
- 如果第 1 步查到终端里有旧环境变量，或 VS Code / Cursor 等软件登过旧号，顺手提醒退一下。

### 第 4 步：再查一遍确认干净 + 换新网络 +（可选）断网保护

阅读 [`references/post-clean-checklist.md`](references/post-clean-checklist.md) 陪用户收尾：
1. **再扫一遍确认清干净**：重新跑一次 `python3 scripts/cleanup.py --audit`，用白话确认旧痕迹都清掉了。
2. **登新号前 4 个必查项**：
   - 换掉之前出事的节点 IP 和旧付款卡（别用同一张卡和同一个旧节点）；
   - 打开 `https://ip.net.coffee/claude` 确认新网络干干净净、没泄露国内地址；
   - 确认 IPv6 已关闭（打开 `https://test-ipv6.com` 测一下）；
   - 代理打开 TUN 模式，确认终端和浏览器出去的是同一个海外 IP。
3. **（可选）问一句要不要装防断网保护工具**：
   - **不要直接帮用户打开安装包**，先用大白话问一句：“另外这里附带了一个免费防断网小工具（Claude NetGuard），平时梯子突然断了会自动拦住 Claude 防止泄露真实 IP，你需要装吗？只需要清场的话跳过就行。”
   - 用户说要装，再运行 `open "assets/Claude-NetGuard-v2.0.4-macOS-Universal.dmg"` 引导双击安装。
4. **过几天记得清备份**：提醒用户新号稳稳用上几天后，把 `~/ClaudeBackups/` 里的旧备份删掉并清空废纸篓。

### 第 5 步：用完就能卸，不占地方

清完环境后，这个一次性清理工具就可以卸掉了（如果刚才装了防断网小工具，它会独立留在顶部菜单栏继续保护，不受影响）：

```bash
npx skills remove claude-account-clean
```

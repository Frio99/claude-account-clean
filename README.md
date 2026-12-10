# claude-account-clean

面向 macOS 的 **Claude 换号彻底清理 Skill**（可选随附 `Claude NetGuard v2.0.4` 断网保护安装包）。

专为「换号清场 / 账号受限后重开本机环境」设计：默认先只读盘点、确认后先备份再彻底清理，同时严格保护你的对话历史、`CLAUDE.md`、Skills、Hooks、MCP 配置和项目代码。

## 核心特性

- **默认只读盘点（零改动）**：只看不删，一键盘点 Claude Code、Claude Desktop、macOS 登录钥匙串、全浏览器（Chrome 多 Profile / Edge / Arc / Brave / Safari）、Shell 环境变量和 IDE 插件，绝不打印任何 Token 或 Cookie 值。
- **一键换号彻底清**：
  - 清理 Claude Code 缓存、日志、`policy-limits.json*`、`remote-settings.json*`、`~/.config/claude-code`、CLI 凭证和 `~/.claude.json`（含 `~/.claude/.claude.json` 与滚动备份）里 27 个账号/隐藏缓存字段，并轮换 `userID`/`machineID`/`anonymousId`；
  - 定向清理 Claude Desktop 的 `Cookies`、`Local Storage`、`Session Storage`、`IndexedDB`、`ant-did`、`ant-device-registry.json` 及隐藏系统目录（`HTTPStorages`、`WebKit`、`ByHost`、`Claude-3p`），同时 **100% 保留 `claude_desktop_config.json` MCP 配置和本地会话**；
  - 自动清理 macOS 登录钥匙串里的 3 条 Claude 凭据（`Claude Code-credentials`、`Claude Safe Storage`、`Claude Code-write-check`）；
  - **浏览器彻底隔离**：退出 Chrome / Edge / Arc / Brave 后自动备份并精准清理 `claude.ai`、`claude.com`、`anthropic.com`、`stripe.com`、`link.com` 的 Cookies 与 IndexedDB（**书签/收藏夹、密码和其他网站登录态 100% 保留**），并配套「首选新建独立 Profile + 核对旧 Google 登录态」与「原浏览器彻底清理 LocalStorage / Service Worker 并重启」双方案指引。
- **安全可回滚**：写入前先做 SHA-256 完整备份到 `~/ClaudeBackups/`（权限 `0700`），移除项只进入时间戳废纸篓，绝不直接 `rm -rf`，且必须在真实终端输入 `确认` 才执行。
- **可选随附断网保护安装包**：`assets/Claude-NetGuard-v2.0.4-macOS-Universal.dmg`（Universal 通用版，含图形化安装器与一键卸载器），清完环境后按需决定是否安装，不强制。

## 目录结构

```text
claude-account-clean/
├── SKILL.md                                           # Agent 主指令
├── README.md                                          # 使用说明
├── scripts/
│   └── cleanup.py                                     # macOS 只读审计与换号彻底清理脚本
├── references/
│   ├── browser-cleanup.md                             # 全浏览器（含 Stripe Link）定向清理指南
│   └── post-clean-checklist.md                        # 复查、4 项网络自检与 NetGuard 安装引导
├── assets/
│   └── Claude-NetGuard-v2.0.4-macOS-Universal.dmg     # 断网保护安装包（含卸载器）
└── tests/
    └── test_cleanup.py                                # 自动化单元测试
```

## 安装与使用

### 方式 1：一行命令安装 Skill（推荐）
```bash
npx skills add Frio99/claude-account-clean
```

安装完成后，在 Codex、Gemini 或其他 AI 助手里直接说：

> 用 `claude-account-clean` 帮我盘点并清理本机 Claude 残留。

*(注意：不要用正在运行中的 Claude Code 自己清理自己，请切换到 Codex、Gemini 或直接打开 macOS 终端操作；最后的断网保护工具为可选步骤，按需决定是否安装。)*

### 方式 2：直接在 macOS 终端运行脚本

```bash
# 1. 只读盘点（零改动，先看清单）
python3 scripts/cleanup.py --audit

# 2. 执行换号彻底清理（需在终端输入 确认）
python3 scripts/cleanup.py --apply

# 3.（可选）按需打开随附断网保护工具安装包
open assets/Claude-NetGuard-v2.0.4-macOS-Universal.dmg
```

## 运行单元测试

```bash
python3 -m unittest discover -s tests -v
```

## 边界说明

- 本工具仅整理本机数据与协助搭建防漏环境，不能解除平台已生效的账号封禁，也无法重置受 Apple 签名保护的硬件安全区密钥。
- 已退出的 Chrome / Edge / Arc / Brave 会自动精准清理目标域名的 Cookies 与 IndexedDB（先备份、逐条校验不误删其他网站，不碰书签与密码）；LocalStorage 和 Safari 提供分步补清指引。

## 用完即走

本 Skill 属于一次性清理工具，清完旧号残留并装好断网保护后，可以直接卸载本 Skill，不占日常 AI 上下文（已安装的 `Claude NetGuard` 断网保护会继续独立运行）：

```bash
npx skills remove claude-account-clean
```

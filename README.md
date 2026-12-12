# claude-account-clean

**macOS 专用的 Claude 换号清场小助手**（可选附带防断网小工具 `Claude NetGuard`）。

老号受限后准备换新号，最怕电脑里留着旧账号的登录记录和设备痕迹，导致新号刚登上去就被关联。这个工具帮你把旧痕迹清干净，同时完好保留你自己的重要资料。

## 它能帮你做什么？

- **先查再动，心里有底**：第一步只扫描、不改电脑里任何文件，先用大白话告诉你电脑上还留着哪些旧号痕迹。
- **该留的一个不删**：你的历史聊天记录、`CLAUDE.md`、自己装的 Skills/插件、MCP 配置、电脑里的项目代码，以及浏览器的收藏夹、密码和其他网站登录状态，**全部原封不动保留**。
- **该清的清彻底**：
  - 清掉命令行版和桌面版 Claude 的旧账号登录信息、缓存和设备记录，并给电脑换一套全新的设备编号；
  - 清掉苹果系统钥匙串里记住的旧 Claude 密码凭据；
  - 退出 Chrome / Edge / Arc / Brave 后，自动清掉 Claude 和付款网站（`claude.ai`、`claude.com`、`anthropic.com`、`stripe.com`、`link.com`）的残留数据，不动其他任何网站；
  - 配套图文步骤帮你彻底隔离浏览器（推荐新建浏览器分身）并检查旧谷歌账号登录态。
- **有备份、可反悔**：改任何文件前都会先自动备份到 `~/ClaudeBackups/`，删掉的东西也只放进废纸篓，不会直接永久删除；而且必须在终端亲手输入 `确认` 才会开始。
- **可选附带防断网工具**：内置 `assets/Claude-NetGuard-v2.0.5-macOS-Universal.dmg`（兼容 M 系列和 Intel Mac），梯子突然断线时自动拦住 Claude 防止裸连国内网络。不需要的话直接跳过即可。

## 怎么用？（30 秒上手）

### 方式 1：让 AI 助手帮你一步步做（推荐）

先安装这个小助手（**不要用 Claude Code 自己清自己**，在 Codex、Gemini 或其他 AI 助手里操作）：

```bash
npx skills add Frio99/claude-account-clean
```

装完直接跟 AI 说：

> 用 `claude-account-clean` 帮我检查并清理电脑上的旧 Claude 残留。

AI 会按步骤陪你完成：**先只查不删 → 你确认后自动备份清理 → 浏览器隔离指引 → 复查确认清干净 → 问你要不要装防断网工具**。

### 方式 2：自己直接在终端跑

```bash
# 第 1 步：只扫描看看有哪些残留（不改动任何文件）
python3 scripts/cleanup.py --audit

# 第 2 步：确认无误后开始备份并清理（需输入 确认）
python3 scripts/cleanup.py --apply

# 第 3 步（可选）：需要防断网保护再打开这个安装包
open assets/Claude-NetGuard-v2.0.5-macOS-Universal.dmg
```

## 用完就能卸，不占地方

清完旧号残留后，可以直接把这个一次性清理助手卸掉（如果刚才装了防断网小工具，它会独立留在顶部菜单栏继续守护，不受影响）：

```bash
npx skills remove claude-account-clean
```

## 提前说明两个边界

- 本工具只负责把电脑本地的旧痕迹清干净、帮你搭好干净的换号环境，**没法把已经封掉的老号解封**。
- 新号稳定使用几天确认不需要恢复备份后，记得手动删掉 `~/ClaudeBackups/` 里的旧备份并清空废纸篓。

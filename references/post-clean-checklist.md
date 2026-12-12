# 清理后复查、换号前体检与断网保护安装指南

## 一、清理完成后的二次复查

1. 再次运行只读审计，确认目标残留已经清空（且不要在复查前提前启动 Claude，启动会重新生成新文件）：
   ```bash
   python3 scripts/cleanup.py --audit
   ```
2. 关于备份与回滚：
   - 每次执行 `--apply` 都会在 `~/ClaudeBackups/claude-account-clean-<时间戳>/` 生成完整备份与 `report.json`（含 SHA-256 校验值），移除项位于 `~/.Trash/claude-account-clean-<时间戳>/`。
   - **如需回滚**：先退出 Claude，对照 `report.json` 将对应文件从备份目录拷回原位即可。
   - **换号成功后务必清理备份**：确认新号使用正常且不需要回滚后，手动删除 `~/ClaudeBackups/claude-account-clean-*` 并清空废纸篓，避免旧账号凭证长期留在磁盘。
3. 关于无法清除的系统硬件密钥：
   - 部分版本 Claude Desktop 会在 Apple 签名受保护的访问组（如 `Q6L2SF6YDW.com.anthropic.claude.hwkey`）下登记设备密钥，macOS 禁止外部进程读取或删除。本工具不会伪造签名或注入进程，报告中会如实标明边界。

---

## 二、登录新 Claude 账号前的 4 项环境自检

换号前**不要**把旧出口 IP 和旧卡直接带去新号，先做完下面 4 项检查：

1. **更换干净出口与支付方式**：
   - 弃用曾封过号的机房出口 IP，改用固定的独享静态住宅或真家宽出口（前置中转 + 家宽落地）；
   - 曾被封号刷过的信用卡/虚拟卡不要复用，优先使用 iPhone + 美区 Apple ID 内购。
2. **核验出口纯净度与防泄漏**：
   - 打开 `https://ip.net.coffee/claude`，确认出口国家在支持地区、IP 类型为住宅/ISP，且 **DNS 泄露检测** 和 **WebRTC UDP 泄露检测** 均显示无国内泄漏。
3. **关闭 IPv6**：
   - 在 macOS 系统网络设置与代理软件中均关闭 IPv6，打开 `https://test-ipv6.com` 确认无 IPv6 裸连。
4. **开启代理 TUN 模式并核对终端与浏览器出口一致**：
   - 在终端运行 `curl -s https://ipinfo.io/json`，确认返回的出口 IP 与浏览器中看到的 IP 100% 一致。

---

## 三、可选：安装随附的断网保护工具（Claude NetGuard v2.0.5）

> **本步骤完全可选**：如果你只需要清理本机旧账号残留，或已经装了其他断网保护工具，直接跳过本节即可。

### 为什么可以考虑装它？
电脑休眠唤醒、节点断线重连或代理软件崩溃的那 1～2 秒内，Claude 后台进程和网页标签页仍会自动发送心跳请求，容易通过本地 Wi-Fi 直连把真实国内 IP 写入账号风控日志。

本 Skill 已随附最新修复版断网保护工具：
- 安装镜像路径：`assets/Claude-NetGuard-v2.0.5-macOS-Universal.dmg`
- 支持架构：Apple Silicon（M1/M2/M3/M4）+ Intel 通用版（macOS 13+）
- 镜像内含：图形化安装器（`.pkg`）、图形化一键卸载器（`卸载 Claude NetGuard.app`）与使用说明。

### 引导安装步骤

1. 打开内置 DMG 镜像：
   ```bash
   open "assets/Claude-NetGuard-v2.0.5-macOS-Universal.dmg"
   ```
2. 在弹出的磁盘窗口中，双击 **「安装 Claude NetGuard.pkg」**，按提示输入 Mac 开机密码完成安装。
3. 安装完成后，顶部菜单栏会出现状态指示灯：
   - **`🟢 US`（或对应允许国家）**：代理 TUN 正常，已安全放行；
   - **`🔴 已阻断`**：检测到 TUN 断开、出口异常或 IPv6 泄露，已自动通过 PF 防火墙和 hosts 阻断 Claude 流量，防止裸奔。
4. **日常使用小贴士**：
   - 安装前请确保代理软件已开启 **TUN 模式** 且节点位于美/日/新/英等支持地区（香港节点会被拦截）；
   - 点顶部菜单栏图标可随时使用「立即全面检测」「临时暂停防护」「出口防漂移锁定」；
   - 如果以后不想用了，重新打开 DMG 双击里面的 **「卸载 Claude NetGuard.app」**（或在终端运行 `sudo bash "/Library/Application Support/ClaudeNetGuard/uninstall-core.sh"`），会自动清理所有防火墙规则和 hosts 区块。

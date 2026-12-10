# 浏览器与周边客户端精准清理指南（macOS）

只要在执行 `python3 scripts/cleanup.py --apply` 前先退出 Chrome / Edge / Arc / Brave，脚本会**先完整备份、再精准删除以下 5 个域名的 Cookies 与 IndexedDB**（绝对不碰书签/收藏夹、密码、历史记录和其他任何网站）。

下面步骤仅用于补清 **LocalStorage / Service Worker**（或浏览器当时未退出被跳过的情况）以及 **Safari**。

---

## 一、必须覆盖的域名清单

清理任何浏览器的站点数据时，按以下 **5 组域名** 逐一检索删除（不要粗暴用关键词 `claude` 全删书签或 GitHub 页面）：

1. `claude.ai`（及所有子域）
2. `claude.com`（及所有子域）
3. `anthropic.com`（及所有子域）
4. `stripe.com`（网页订阅付款与 Stripe Radar 缓存）
5. `link.com`（Stripe Link 自动保存的支付指纹与快捷结账）

> **注意共享第三方分区**：Cloudflare、hCaptcha、Persona 可能同时服务于 ChatGPT、Shopify、交易所等其他网站，**只清理上面 5 个顶层站点自身的存储**，不要整站清空 Cloudflare 或全部 Cookie。

---

## 二、彻底隔离浏览器（不要只点“退出登录”）

### 方案 A（首选最稳做法）：新建独立浏览器 Profile

- 在 **Chrome / Edge** 右上角点头像 → **「添加」**一个新的用户资料，以后这个新资料**只登新的 Claude 账号**，不和旧号混用。
- **核对 Google 登录态**：如果之前是用旧 Gmail 一键登录的，确保在新浏览器 Profile 里**不要再登录那个被封过的旧 Google 账号**。

### 方案 B（如果必须在原浏览器里用）：彻底清站点数据并重启浏览器

#### 1. Google Chrome（务必逐个 Profile 检查：`Default`、`Profile 1`、`Profile 2`…）

1. 先关闭所有打开的 `claude.ai`、`anthropic.com`、`stripe.com` 标签页。
2. 打开 **浏览器设置 → 隐私与安全 → 第三方/站点数据**，或地址栏直接打开：
   ```text
   chrome://settings/content/all
   ```
3. 在右上角搜索框依次输入并删除（点右侧垃圾桶图标），把 **Cookie、LocalStorage、IndexedDB、Service Worker** 全部删干净：
   - `claude.ai`
   - `claude.com`
   - `anthropic.com`
   - `stripe.com`（包含 Stripe Link）
   - `link.com`
4. **检查 Claude 官方扩展**：
   - 打开 `chrome://extensions`，查看是否安装了 Claude 扩展（已知官方扩展 ID：`fcoeoabgfenejglbffodgkkbkcdhcgfn`）。
   - 如果换新号，建议先移除扩展或等清完后再重装。
5. **核对 Google 登录态 & 重启浏览器**：
   - 确认不要再用被封过的旧 Gmail 一键登录 Claude；
   - 删完站点数据后**彻底退出并重启浏览器**（不影响你的收藏夹/书签、已存密码和其他网站）。

#### 2. Edge / Arc / Brave（Chromium 内核）

- **Edge**：打开设置 → 隐私、搜索和服务 → 站点数据（或 `edge://settings/content/all`），搜索并删掉上述 5 个域名的 Cookie、LocalStorage、IndexedDB、Service Worker，然后重启浏览器。
- **Brave**：地址栏打开 `brave://settings/content/all`，同样搜索并删掉上述 5 个域名后重启浏览器。
- **Arc**：菜单栏 **Arc → 设置 → 隐私设置** 或在地址栏打开 `chrome://settings/content/all` 按域名清理；同时检查不同的 Space/Profile，清完重启。

#### 3. Safari 浏览器（macOS）

1. 打开 **Safari → 设置（`Cmd + ,`）→ 隐私 → 管理网站数据…**。
2. 在右上角搜索框依次输入并选中移除：
   - `claude.ai`
   - `claude.com`
   - `anthropic.com`
   - `stripe.com`
   - `link.com`
3. 同时打开 macOS **密码** App，搜索 `claude` 和 `anthropic`，删除旧账号自动填充条目，防止登录新号时误填旧号。

---

## 三、周边盲区核对（换号前别漏）

1. **Shell 环境变量**：
   - 如果审计发现 `~/.zshrc`、`~/.zprofile`、`~/.bashrc` 里设置了 `ANTHROPIC_API_KEY`、`ANTHROPIC_AUTH_TOKEN`、`CLAUDE_CODE_*` 等变量，打开对应文件注释或删掉旧配置后执行 `source ~/.zshrc`。
2. **IDE 扩展**：
   - 如果在 **VS Code / Cursor / Windsurf** 里装过官方 Claude Code 扩展，打开对应 IDE 退出旧账号登录状态。
3. **第三方桌面客户端**：
   - 如果在 **OpenBot、Orca、Cherry Studio** 等桌面端授权过旧 Claude 账号，记得在对应软件的「服务商 / 账号管理」中移除或断开旧授权。

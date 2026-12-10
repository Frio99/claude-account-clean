# 浏览器与周边客户端精准清理指南（macOS）

为了避免直接改写浏览器底层 SQLite / LevelDB 导致书签、密码或其他网站登录态损坏，浏览器部分由脚本负责**自动只读盘点**，再按本机实际命中的浏览器与配置文件执行原生清理。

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

## 二、分浏览器操作路径

### 1. Google Chrome（务必逐个 Profile 检查：`Default`、`Profile 1`、`Profile 2`…）

1. 先关闭所有打开的 `claude.ai`、`anthropic.com`、`stripe.com` 标签页。
2. 地址栏直接打开：
   ```text
   chrome://settings/content/all
   ```
3. 在右上角搜索框依次输入并删除（点右侧垃圾桶图标）：
   - `claude.ai`
   - `claude.com`
   - `anthropic.com`
   - `stripe.com`
   - `link.com`
4. **检查 Claude 官方扩展**：
   - 打开 `chrome://extensions`，查看是否安装了 Claude 扩展（已知官方扩展 ID：`fcoeoabgfenejglbffodgkkbkcdhcgfn`）。
   - 如果换新号，建议先移除扩展或等清完后再重装。
5. **换新号最佳实践（比清旧资料更彻底）**：
   - 点 Chrome 右上角头像 → **添加**，直接为新 Claude 账号新建一个**全新的独立 Profile**，避免旧 Profile 里残留的 Service Worker、字体/插件指纹和历史缓存关联。

### 2. Edge / Arc / Brave（Chromium 内核）

- **Edge**：地址栏打开 `edge://settings/content/all`，同样搜索并删掉上述 5 个域名。
- **Brave**：地址栏打开 `brave://settings/content/all`，搜索并删掉上述 5 个域名。
- **Arc**：菜单栏 **Arc → 设置 → 隐私设置** 或在地址栏打开 `chrome://settings/content/all` 按域名清理；同时检查不同的 Space/Profile。

### 3. Safari 浏览器（macOS）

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

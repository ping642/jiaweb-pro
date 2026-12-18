# jiaweb-pro · 山河国策 内测资格查询

碗银游戏《山河国策》内测资格查询页。输入问卷时填写的手机号 / QQ / 邮箱，查询内测资格，命中即返回专属内测码。

## 页面

- `index.html` — 查询页（单文件，图片已 base64 内嵌，部署零图片依赖）
- `neice.json` — 资格名单（问卷码 `WY-XXXXXXXX` → 内测码）
- `serve.py` — 本地开发服务器（零依赖，仅 Python 标准库）

## 查询逻辑

与游戏端 `BetaCodeVerifier` 完全一致：

1. 输入标识 → djb2 哈希 `(标识 + 盐).toLowerCase()` → 32 位无符号回绕 → 8 位大写十六进制 → 查询码 `WY-XXXXXXXX`
   （盐 `WANYIN_2026_SHGZ_ALPHA`）
2. 用查询码在 `neice.json` 名单中比对
3. 命中 → 返回内测码（带复制）；未命中 → 提示未获得资格

## 部署（GitHub Pages）

本仓库已配置为 GitHub Pages 站点：

1. 推送本仓库 `main` 分支
2. 仓库 **Settings → Pages → Source** 选择 **main branch**，保存
3. 访问站点（形如 `https://ping642.github.io/jiaweb-pro/`）

页面与 `neice.json` 同源，浏览器端同源拉取，无跨域（CORS）问题。

## 更新内测码

修改 `neice.json` 后提交推送，GitHub Pages 自动更新（可能需等几分钟缓存刷新）。

> 也可用 `serve.py` 本地运行：`python3 serve.py --port 8765`，访问 `http://127.0.0.1:8765/`。
> `serve.py` 的 `/neice.json` 会优先从 gitee 拉取实时名单，失败回落本地 `neice.json`。

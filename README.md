# GrowthGarden · 儿童语言认知成长乐园

通用家庭陪伴训练网页（V1.0.1）。不用于诊断，不替代专业评估。默认每轮3道题，支持随时暂停、跳过、结束。当前图片为图标占位，后续更新真实图片。

## 使用
直接打开 `index.html`，或启动 `python -m http.server 8000` 后访问 `http://localhost:8000`。中文语音依赖浏览器和操作系统；请人工验证实际发音。无需付费 API。

## GitHub Pages
新建公开仓库 `GrowthGarden`，将此目录中的内容（含隐藏目录 `.github`）放入 `main` 根目录。Settings → Pages → Build and deployment → Deploy from a branch → `main` / `(root)` → Save。等待 GitHub 的实际部署结果。

## 浏览器自动测试
GitHub Actions 的 Browser E2E workflow 在 push、PR 或手动运行时执行七项 Chromium 测试。
本地运行：
```sh
pip install -r requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
```
覆盖首页/手机布局、认物/刷新持久化、理解题与复习、表达、两步指令、休息/跳过/结束、导出导入与设置。当前编写环境的 Chromium 拒绝访问本地 HTTP 与 file 地址（ERR_BLOCKED_BY_ADMINISTRATOR），七项均未进入实际页面断言；必须在 CI 中重新运行。未测试真实设备发音。

## 隐私
公开代码不得包含儿童姓名、评估资料、照片、语音、训练记录。练习记录存储在浏览器 localStorage 中，导出 CSV/JSON 仅供家长私下保存，切勿提交到 GitHub。浏览器语音服务可能联网。GitHub Pages 与本地文件是不同来源，迁移旧记录需在旧网页导出 JSON 后在新网页导入；记录并不会自动同步到其他设备。公开部署不等于私密账号系统。此版本没有后端，也没有用户认证。

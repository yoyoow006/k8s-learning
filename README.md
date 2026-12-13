# 从零开始学 Kubernetes · 学习网站

基于 MkDocs Material 的 K8s 系列学习站点，部署在 GitHub Pages。

## 本地预览

```bash
pip install -r requirements.txt
mkdocs serve
# 浏览器打开 http://127.0.0.1:8000
```

## 内容生成（仅本地）

`docs/` 下的文章由 `convert_eli5.py` 从 `eli5/ep*-eli5.html` 生成：

- 提取每个源文件 `<body>` 的图解内容，包进 `.eli5-page` 容器（样式见 `docs/stylesheets/eli5.css`）；
- 压缩空行，保证整页是一个 raw HTML 块，Markdown 不会误解析；
- 文末追加公众号二维码卡片，并重建各模块 `index.md`；
- 运行结束会打印 `mkdocs.yml` nav 标题对照表（改标题后同步更新 nav）。

另外会转换两个命名空间隔离的图解系列（每篇样式有独立差异，`@keyframes` 按命名空间重命名避免同名动画冲突）：

- **模块九·区块链与虚拟币**（`eli5/eli5-blockchain-0*.html` 等 12 篇）→ `.eli5-crypto.eli5-cNN`，
  样式生成到 `docs/stylesheets/eli5-crypto.css`；
- **模块十·ESP32 与智能硬件**（`eli5/ep1-esp32-eli5.html` 等 6 篇）→ `.eli5-esp32.eli5-eNN`，
  样式生成到 `docs/stylesheets/eli5-esp32.css`。

```bash
python convert_eli5.py        # 从 eli5/ep*.html 生成 docs/module-X
pytest tests/                 # 构建脚本单测
node tests/test_filename.mjs  # 下载文件名推导单测
mkdocs build --strict         # 严格构建校验
```

> CI（`.github/workflows/ci.yml`）**不**运行 `convert_eli5.py`，只执行 `mkdocs build`。文章内容已提交在 `docs/` 中。

`build_docs.py` 是旧版 Markdown 管线（从同级 `../k8s_articles` 拉长文），保留作参考；**不要**在当前站点上运行，否则会覆盖 ELI5 图解版。

## 新增/修改一篇 ELI5 文章

1. 把自包含 HTML 文章放入 `eli5/`，命名 `epNN-eli5.html`（NN = 篇号 01~37）；
2. 如样式有新增类，合并进 `docs/stylesheets/eli5.css`（记得加 `.eli5-page` 作用域）；
3. 运行 `python convert_eli5.py`，按打印的对照表同步 `mkdocs.yml` 的 nav 标题；
4. `mkdocs serve` 本地确认后提交。

## 首次发布到 GitHub Pages

1. 在 GitHub 新建空仓库 `yoyoow006/k8s-learning`（不要勾选初始化文件）。
2. 仓库 **Settings → Pages → Build and deployment → Source** 选 **GitHub Actions**。
3. 关联远程并推送（使用你的 SSH 别名）：

   ```bash
   git remote add origin git@github-yoyoo.com:yoyoow006/k8s-learning.git
   git push -u origin main
   ```

4. 推送后 GitHub Actions 自动构建发布，访问 `https://yoyoow006.github.io/k8s-learning/`。

## 代码块下载说明（旧版功能，ELI5 文章未使用）

每个代码块带「复制」与「下载」按钮。下载文件名按内容智能推导：

- YAML 优先取 `metadata.name`（如 `nginx-pod.yaml`），其次 `kind`，再次 `snippet-NN.yaml`；
- bash/shell → `commands-NN.sh`；json → `data-NN.json`；其他 → 按语言后缀或 `snippet-NN.txt`。

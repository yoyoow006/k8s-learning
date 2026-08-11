# 从零开始学 Kubernetes · 学习网站

基于 MkDocs Material 的 K8s 系列学习站点，部署在 GitHub Pages。

## 本地预览

```bash
pip install -r requirements.txt
mkdocs serve
# 浏览器打开 http://127.0.0.1:8000
```

## 内容生成（仅本地）

`docs/` 下的文章由 `build_docs.py` 从源文章目录生成。完整版文章直接拷贝，缺失完整版的篇章自动生成占位页。

```bash
python build_docs.py          # 从 ../k8s_articles 读取并生成 docs/module-X
pytest tests/                 # 构建脚本单测
node tests/test_filename.mjs  # 下载文件名推导单测
mkdocs build --strict         # 严格构建校验
```

> CI（`.github/workflows/ci.yml`）**不**运行 `build_docs.py`，只执行 `mkdocs build`。文章内容已提交在 `docs/` 中。

## 补全/新增一篇完整版

1. 把完整版 Markdown 放到源文章目录（同级 `../k8s_articles/`）；
2. 编辑 `build_docs.py` 的 `MANIFEST`，把对应条目的 `src` 填为该文件名；
3. 运行 `python build_docs.py`，占位页即被替换为完整内容；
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

## 代码块下载说明

每个代码块带「复制」与「下载」按钮。下载文件名按内容智能推导：

- YAML 优先取 `metadata.name`（如 `nginx-pod.yaml`），其次 `kind`，再次 `snippet-NN.yaml`；
- bash/shell → `commands-NN.sh`；json → `data-NN.json`；其他 → 按语言后缀或 `snippet-NN.txt`。

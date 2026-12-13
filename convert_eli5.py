#!/usr/bin/env python3
"""把 eli5/ 下的图解文章转换为 MkDocs 页面。

用法：
    python convert_eli5.py

输入：
    - eli5/ep01-eli5.html ~ ep37-eli5.html     K8s 系列（module-1~8）
    - eli5/eli5-blockchain-0*.html 等          区块链与虚拟币系列（module-9）
    - eli5/ep1-esp32-eli5.html 等              ESP32 系列（module-10）
    （均为自包含 HTML，内联 SVG/CSS，无外部依赖）
输出：
    - docs/module-X/NN-*.md   正文（raw HTML 块 + 公众号页脚）
    - docs/module-X/index.md  模块目录（module-9/10 为图解落地页）
    - docs/stylesheets/eli5-crypto.css（虚拟币系列按文章命名空间生成的样式）
    - docs/stylesheets/eli5-esp32.css（ESP32 系列按文章命名空间生成的样式）

设计说明：
    - K8s 系列文章编号与 build_docs.MANIFEST 一一对应（1~37 篇，8 个模块），
      样式统一收敛到 docs/stylesheets/eli5.css（选择器限定 .eli5-page）；
    - 虚拟币 / ESP32 系列每篇文章样式有独立差异，因此分别按
      .eli5-crypto.eli5-cNN 与 .eli5-esp32.eli5-eNN 命名空间逐篇隔离；
    - @keyframes 名称按命名空间重命名（不同文章可能定义同名动画，如 dash），
      animation 引用同步改写；
    - 输出前把 <body> 内所有空行压缩成单个换行，使整块内容成为
      一个 raw HTML block，确保 Markdown 引擎不会误解析其中的
      # / - 开头文本（它们本是 .cmd 代码块里的注释）；
    - K8s 标题从 <title> 提取，用于模块 index；mkdocs.yml 的 nav 标题
      需与此保持一致（运行后会打印对照表）。
"""
from pathlib import Path
import re
import sys

from build_docs import MANIFEST, MODULE_TITLES, article_footer, target_rel

ROOT = Path(__file__).resolve().parent
ELI5_DIR = ROOT / "eli5"
DOCS_DIR = ROOT / "docs"

_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S)
_BODY_RE = re.compile(r"<body>(.*?)</body>", re.S)
_BLANK_RE = re.compile(r"\n\s*\n+")
_RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def ep_path(num: int) -> Path:
    return ELI5_DIR / f"ep{num:02d}-eli5.html"


# ---------------------------------------------------------------------------
# 虚拟币系列（module-9）：8 篇区块链正传 + 4 篇专题
# ---------------------------------------------------------------------------

CRYPTO_MODULE = 9
CRYPTO_MODULE_TITLE = "区块链与虚拟币"
CRYPTO_INDEX_SRC = "eli5-blockchain-index.html"
CRYPTO_CSS_REL = Path("stylesheets") / "eli5-crypto.css"

CRYPTO_MANIFEST = [
    # ---- 8 篇正传（区块链 ELI5 图解系列） ----
    {"num": 1,  "title": "什么是区块链？",           "target": "什么是区块链",       "src": "eli5-blockchain-01-什么是区块链.html",   "desc": "全民记账本，谁也改不了"},
    {"num": 2,  "title": "区块怎么连成链？",         "target": "区块怎么连成链",     "src": "eli5-blockchain-02-区块怎么连成链.html",  "desc": "哈希指纹，环环相扣"},
    {"num": 3,  "title": "谁来记账？挖矿与共识",      "target": "谁来记账挖矿与共识",  "src": "eli5-blockchain-03-谁来记账挖矿与共识.html", "desc": "全球算力抢答赛"},
    {"num": 4,  "title": "比特币 vs 以太坊",         "target": "比特币vs以太坊",     "src": "eli5-blockchain-04-比特币vs以太坊.html",  "desc": "数字黄金 vs 世界电脑"},
    {"num": 5,  "title": "钱包与私钥",              "target": "钱包与私钥",        "src": "eli5-blockchain-05-钱包与私钥.html",     "desc": "钥匙丢 = 钱全没"},
    {"num": 6,  "title": "智能合约",                "target": "智能合约",          "src": "eli5-blockchain-06-智能合约.html",       "desc": "链上自动售货机"},
    {"num": 7,  "title": "DeFi 与 NFT",            "target": "DeFi与NFT",        "src": "eli5-blockchain-07-DeFi与NFT.html",      "desc": "代码当银行 · 链上房产证"},
    {"num": 8,  "title": "Layer2 与安全（终章）",    "target": "Layer2与安全",      "src": "eli5-blockchain-08-Layer2与安全.html",   "desc": "高速公路 + 保命指南"},
    # ---- 4 篇专题 ----
    {"num": 9,  "title": "比特币如何运转？会崩盘吗？", "target": "比特币如何运转",    "src": "eli5-bitcoin.html",                     "desc": "谁发币 · 谁维护 · 减半周期"},
    {"num": 10, "title": "区块链挖矿",              "target": "区块链挖矿",        "src": "eli5-mining.html",                      "desc": "猜数字的全球记账比赛"},
    {"num": 11, "title": "币安 63 亿美元被盗事件",    "target": "币安被盗事件",      "src": "eli5-binance-hack.html",                "desc": "史上最大盗窃案复盘"},
    {"num": 12, "title": "虚拟货币 vs 数字人民币",    "target": "虚拟币vs数字人民币", "src": "eli5-crypto-vs-ecny.html",              "desc": "去中心化 vs 国家队"},
]


# ---------------------------------------------------------------------------
# ESP32 系列（module-10）：5 集闯关正传 + 1 篇 AI 宠物实作
# ---------------------------------------------------------------------------

ESP32_MODULE = 10
ESP32_MODULE_TITLE = "ESP32 与智能硬件"
ESP32_INDEX_SRC = "eli5-esp32-series.html"
ESP32_CSS_REL = Path("stylesheets") / "eli5-esp32.css"

ESP32_MANIFEST = [
    {"num": 1, "title": "点亮第一盏灯",             "target": "点亮第一盏灯",      "src": "ep1-esp32-eli5.html"},
    {"num": 2, "title": "连上 WiFi",               "target": "连上WiFi",         "src": "ep2-esp32-eli5.html"},
    {"num": 3, "title": "接传感器看懂世界",          "target": "接传感器看懂世界",  "src": "ep3-esp32-eli5.html"},
    {"num": 4, "title": "有脸有声音",              "target": "有脸有声音",       "src": "ep4-esp32-eli5.html"},
    {"num": 5, "title": "毕业作品：AI 桌面宠物",     "target": "毕业作品AI桌面宠物", "src": "ep5-esp32-eli5.html"},
    {"num": 6, "title": "用 ESP32-S3 做一只桌面 AI 宠物", "target": "ESP32-S3桌面AI宠物", "src": "eli5-esp32s3-ai-pet.html"},
]


def esp32_target_rel(e) -> str:
    """返回相对 docs/ 的目标路径，如 module-10/01-点亮第一盏灯.md"""
    return f"module-{ESP32_MODULE}/{e['num']:02d}-{e['target']}.md"

def crypto_target_rel(e) -> str:
    """返回相对 docs/ 的目标路径，如 module-9/01-什么是区块链.md"""
    return f"module-{CRYPTO_MODULE}/{e['num']:02d}-{e['target']}.md"


def visual_footer() -> str:
    """图解系列（虚拟币 / ESP32）文末公众号卡片（文案与 K8s 系列区分）。"""
    return """

---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多图解技术内容

</div>
"""


def scope_selector(sel: str, ns: str) -> str:
    """单个（可能逗号分隔前的）选择器加作用域前缀。"""
    scoped = []
    for s in sel.split(","):
        s = s.strip()
        if not s:
            continue
        if s in ("body", "html"):
            scoped.append(ns)                 # body/html → 容器本身
        elif s == "*":
            scoped.append(f"{ns} *")
        else:
            scoped.append(f"{ns} {s}")
    return ", ".join(scoped)


def scope_rules(segment: str, ns: str) -> str:
    """对不含 @-块的规则文本逐条加前缀。"""
    parts = []
    for m in _RULE_RE.finditer(segment):
        sel = " ".join(m.group(1).split())
        dec = " ".join(m.group(2).split())
        if sel and dec:
            parts.append(f"{scope_selector(sel, ns)} {{ {dec} }}")
    return " ".join(parts)


def scope_css(css: str, ns: str, ns_id: str = "") -> str:
    """把自包含 HTML 的 <style> 规则限定到 ns 作用域。

    - body/html → ns 本身；* → ns *；其余选择器前置 ns；
    - @media 内部规则同样加前缀；
    - @keyframes 名称加 ns_id 前缀（不同文章可能定义同名动画，如 dash），
      animation / animation-name 引用同步改写；
    - 源 CSS 无字符串字面量含花括号（已验证），括号计数扫描安全。
    """
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S).strip()
    out = []
    kf_renames = {}
    i, n = 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j == -1:
            break
        header = css[i:j].strip()
        k, depth = j + 1, 1
        while k < n and depth:
            if css[k] == "{":
                depth += 1
            elif css[k] == "}":
                depth -= 1
            k += 1
        inner = css[j + 1 : k - 1].strip()
        if header.startswith("@keyframes"):
            m = re.match(r"(@keyframes\s+)([\w-]+)(.*)", header, re.S)
            if m and ns_id:
                old = m.group(2)
                new = f"{ns_id}-{old}"
                kf_renames[old] = new
                header = m.group(1) + new + m.group(3)
            out.append(f"{header} {{ {inner} }}")
        elif header.startswith("@media"):
            out.append(f"{header} {{ {scope_rules(inner, ns)} }}")
        else:
            out.append(f"{scope_selector(header, ns)} {{ {inner} }}")
        i = k
    result = "\n".join(out)
    # keyframes 改名后，同步改写 animation 引用（均在 <style> 块内，已验证）
    for old, new in kf_renames.items():
        result = re.sub(
            r"((?:animation|animation-name)\s*:\s*[^;}]*?)\b" + re.escape(old) + r"\b",
            lambda m, new=new: m.group(1) + new,
            result,
            flags=re.I,
        )
    return result


def _card_href(e) -> str:
    """目录卡片指向构建后的站点目录（raw HTML 链接不会被 MkDocs 改写）。"""
    return f"{e['num']:02d}-{e['target']}/"


def crypto_index_md(body: str) -> str:
    return (
        "---\n"
        "title: 模块九·区块链与虚拟币\n"
        "---\n\n"
        f'<div class="eli5-crypto eli5-cidx">\n{body}\n</div>\n{visual_footer()}'
    )


def convert_crypto(eli5_dir: Path, docs_dir: Path) -> list:
    """转换虚拟币系列：12 篇文章 + 图解目录页 + 命名空间 CSS。"""
    eli5_dir, docs_dir = Path(eli5_dir), Path(docs_dir)
    css_parts = [
        "/* 本文件由 convert_eli5.py 从 eli5/ 各源文件 <style> 自动生成。",
        "   虚拟币系列每篇样式有独立差异，按 .eli5-crypto.eli5-cNN 逐篇隔离，",
        "   互不冲突，也不会影响 K8s 系列的 .eli5-page 页面。 */",
        ".eli5-crypto { border-radius: 14px; overflow: hidden; margin: 1.5em 0; }",
    ]
    titles = []
    for e in CRYPTO_MANIFEST:
        src = eli5_dir / e["src"]
        if not src.is_file():
            raise FileNotFoundError(f"缺少虚拟币系列源文件：{src}")
        html = src.read_text(encoding="utf-8")
        style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
        _, body = extract(html)
        ns = f".eli5-crypto.eli5-c{e['num']:02d}"
        ns_id = f"eli5_c{e['num']:02d}"
        css_parts.append(f"/* 第 {e['num']} 篇 · {e['title']} */")
        css_parts.append(scope_css(style, ns, ns_id))
        dest = docs_dir / crypto_target_rel(e)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(
            f'<div class="eli5-crypto eli5-c{e["num"]:02d}">\n{body}\n</div>\n{visual_footer()}',
            encoding="utf-8",
        )
        titles.append((e["num"], e["title"]))

    # ---- 图解目录页（沿用源目录设计，链接改写 + 追加 4 篇专题卡片） ----
    idx_src = eli5_dir / CRYPTO_INDEX_SRC
    if not idx_src.is_file():
        raise FileNotFoundError(f"缺少目录页源文件：{idx_src}")
    idx_html = idx_src.read_text(encoding="utf-8")
    idx_style = re.search(r"<style>(.*?)</style>", idx_html, re.S).group(1)
    _, idx_body = extract(idx_html)
    # 链接改写为站点目标目录
    for e in CRYPTO_MANIFEST:
        idx_body = idx_body.replace(f'href="{e["src"]}"', f'href="{_card_href(e)}"')
    # 追加 4 篇专题卡片（保持原卡片 DOM 结构）
    extra_cards = "\n".join(
        f'  <a class="ep" href="{_card_href(e)}"><span class="n">{e["num"]:02d}</span>'
        f'<span><span class="t">{e["title"]}</span><br><span class="d">{e["desc"]}</span></span></a>'
        for e in CRYPTO_MANIFEST if e["num"] > 8
    )
    idx_body = idx_body.replace("</main>", extra_cards + "\n</main>")
    # 副标题更新为 12 篇
    idx_body = idx_body.replace("8 期毕业", "8 期正传 + 4 篇专题毕业")
    idx_dest = docs_dir / f"module-{CRYPTO_MODULE}" / "index.md"
    idx_dest.parent.mkdir(parents=True, exist_ok=True)
    idx_dest.write_text(crypto_index_md(idx_body), encoding="utf-8")
    css_parts.append("/* 图解目录页 */")
    css_parts.append(scope_css(idx_style, ".eli5-crypto.eli5-cidx", "eli5_cidx"))

    css_dest = docs_dir / CRYPTO_CSS_REL
    css_dest.parent.mkdir(parents=True, exist_ok=True)
    css_dest.write_text("\n\n".join(css_parts) + "\n", encoding="utf-8")
    return titles


def esp32_index_md(body: str) -> str:
    """ESP32 模块落地页（front matter + raw HTML 块 + 公众号页脚）。"""
    return (
        "---\n"
        "title: 模块十·ESP32 与智能硬件\n"
        "---\n\n"
        f'<div class="eli5-esp32 eli5-eidx">\n{body}\n</div>\n{visual_footer()}'
    )


def convert_esp32(eli5_dir: Path, docs_dir: Path) -> list:
    """转换 ESP32 系列：6 篇文章 + 总览落地页 + 命名空间 CSS。

    与虚拟币系列不同，总览页是叙事型路线图（无链接卡片），
    原样转换即可，无需链接改写。
    """
    eli5_dir, docs_dir = Path(eli5_dir), Path(docs_dir)
    css_parts = [
        "/* 本文件由 convert_eli5.py 从 eli5/ 各源文件 <style> 自动生成。",
        "   ESP32 系列每篇样式有独立差异，按 .eli5-esp32.eli5-eNN 逐篇隔离；",
        "   @keyframes 名称带命名空间前缀，避免与其它文章同名动画冲突。 */",
        ".eli5-esp32 { border-radius: 14px; overflow: hidden; margin: 1.5em 0; }",
    ]
    titles = []
    for e in ESP32_MANIFEST:
        src = eli5_dir / e["src"]
        if not src.is_file():
            raise FileNotFoundError(f"缺少 ESP32 系列源文件：{src}")
        html = src.read_text(encoding="utf-8")
        style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
        _, body = extract(html)
        cls = f"eli5-e{e['num']:02d}"
        css_parts.append(f"/* 第 {e['num']} 篇 · {e['title']} */")
        css_parts.append(scope_css(style, f".eli5-esp32.{cls}", cls.replace("-", "_")))
        dest = docs_dir / esp32_target_rel(e)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(
            f'<div class="eli5-esp32 {cls}">\n{body}\n</div>\n{visual_footer()}',
            encoding="utf-8",
        )
        titles.append((e["num"], e["title"]))

    # ---- 总览落地页（叙事型路线图，原样转换） ----
    idx_src = eli5_dir / ESP32_INDEX_SRC
    if not idx_src.is_file():
        raise FileNotFoundError(f"缺少总览页源文件：{idx_src}")
    idx_html = idx_src.read_text(encoding="utf-8")
    idx_style = re.search(r"<style>(.*?)</style>", idx_html, re.S).group(1)
    _, idx_body = extract(idx_html)
    idx_dest = docs_dir / f"module-{ESP32_MODULE}" / "index.md"
    idx_dest.parent.mkdir(parents=True, exist_ok=True)
    idx_dest.write_text(esp32_index_md(idx_body), encoding="utf-8")
    css_parts.append("/* 模块总览页 */")
    css_parts.append(scope_css(idx_style, ".eli5-esp32.eli5-eidx", "eli5_eidx"))

    css_dest = docs_dir / ESP32_CSS_REL
    css_dest.parent.mkdir(parents=True, exist_ok=True)
    css_dest.write_text("\n\n".join(css_parts) + "\n", encoding="utf-8")
    return titles


def extract(html: str):
    """返回 (title, body)：从自包含 HTML 中提取标题与正文。"""
    m = _TITLE_RE.search(html)
    if not m:
        raise ValueError("缺少 <title>")
    b = _BODY_RE.search(html)
    if not b:
        raise ValueError("缺少 <body>")
    title = m.group(1).strip()
    # 压缩空行：让整块 body 成为一个连续 raw HTML block
    body = _BLANK_RE.sub("\n", b.group(1).strip())
    return title, body


def article_md(body: str) -> str:
    """生成一篇文章页的 Markdown（raw HTML 块 + 公众号页脚）。"""
    return f'<div class="eli5-page">\n{body}\n</div>\n{article_footer()}'


def module_index_md(module_title: str, entries) -> str:
    """模块首页（entries 为 (entry, ep_title) 列表）。"""
    lines = [f"# 模块·{module_title}", ""]
    for e, ep_title in entries:
        rel = target_rel(e)
        lines.append(f"- [第 {e['num']} 篇 · {ep_title}]({Path(rel).name})")
    return "\n".join(lines) + "\n"


def main(eli5_dir: Path = ELI5_DIR, docs_dir: Path = DOCS_DIR) -> int:
    eli5_dir = Path(eli5_dir)
    docs_dir = Path(docs_dir)
    if not eli5_dir.is_dir():
        print(f"[ERROR] ELI5 源目录不存在：{eli5_dir}", file=sys.stderr)
        return 1

    by_module = {}
    written = 0
    for e in MANIFEST:
        src = ep_path(e["num"])
        if not src.is_file():
            print(f"[ERROR] 缺少源文件：{src}", file=sys.stderr)
            return 1
        title, body = extract(src.read_text(encoding="utf-8"))
        dest = docs_dir / target_rel(e)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(article_md(body), encoding="utf-8")
        by_module.setdefault(e["module"], []).append((e, title))
        written += 1

    # 各模块首页
    for module, entries in sorted(by_module.items()):
        idx = docs_dir / f"module-{module}" / "index.md"
        idx.write_text(module_index_md(MODULE_TITLES[module], entries), encoding="utf-8")

    print(f"[OK] 已转换 {written} 篇 ELI5 文章 + {len(by_module)} 个模块首页")

    # ---- 虚拟币系列（module-9） ----
    crypto_titles = convert_crypto(eli5_dir, docs_dir)
    print(f"[OK] 已转换 {len(crypto_titles)} 篇虚拟币文章 + 图解目录页 + {CRYPTO_CSS_REL}")

    # ---- ESP32 系列（module-10） ----
    esp32_titles = convert_esp32(eli5_dir, docs_dir)
    print(f"[OK] 已转换 {len(esp32_titles)} 篇 ESP32 文章 + 总览落地页 + {ESP32_CSS_REL}")

    print("\n=== mkdocs.yml nav 标题对照表 ===")
    for module, entries in sorted(by_module.items()):
        print(f"# module-{module}")
        for e, title in entries:
            print(f'  {e["num"]:02d}  {title}')
    print(f"# module-{CRYPTO_MODULE}")
    for num, title in crypto_titles:
        print(f"  {num:02d}  {title}")
    print(f"# module-{ESP32_MODULE}")
    for num, title in esp32_titles:
        print(f"  {num:02d}  {title}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

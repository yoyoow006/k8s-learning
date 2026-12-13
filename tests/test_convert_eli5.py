import sys, importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_module():
    return importlib.import_module("convert_eli5")


def test_extract_title_and_body():
    ce = load_module()
    html = "<html><head><title>测试标题</title></head><body>\n<div>正文</div>\n</body></html>"
    title, body = ce.extract(html)
    assert title == "测试标题"
    assert body == "<div>正文</div>"


def test_extract_compresses_blank_lines():
    """body 内空行必须压缩：保证整块内容是一个 raw HTML block。"""
    ce = load_module()
    html = (
        "<head><title>t</title></head><body>\n"
        "<div>a</div>\n\n\n   \n<div>b</div>\n\n</body>"
    )
    _, body = ce.extract(html)
    assert "\n\n" not in body
    assert body == "<div>a</div>\n<div>b</div>"


def test_article_md_wraps_body_and_appends_footer():
    ce = load_module()
    out = ce.article_md("<div class=\"section\">hi</div>")
    assert out.startswith('<div class="eli5-page">\n<div class="section">hi</div>\n</div>\n')
    assert "wechat-cta" in out          # 公众号页脚
    assert "eli5-page" in out
    # raw HTML 块内部不允许出现空行（尾随换行用于分隔 markdown 块，需剥除）
    raw_block = out.split("\n---\n", 1)[0].rstrip("\n")
    assert "\n\n" not in raw_block


def test_module_index_md_uses_eli5_title():
    ce = load_module()
    e = {"num": 5, "module": 1, "title": "旧标题", "target": "Pod-最小调度单元", "src": None}
    out = ce.module_index_md("入门与核心概念", [(e, "Pod：K8s 最小单位的秘密")])
    assert "Pod：K8s 最小单位的秘密" in out
    assert "旧标题" not in out
    assert "05-Pod-最小调度单元.md" in out


def test_ep_path_shape():
    ce = load_module()
    assert ce.ep_path(3).name == "ep03-eli5.html"
    assert ce.ep_path(37).name == "ep37-eli5.html"


def test_all_37_ep_sources_exist():
    ce = load_module()
    missing = [n for n in range(1, 38) if not ce.ep_path(n).is_file()]
    assert missing == [], f"缺少 ELI5 源文件：{missing}"


# ---------- 虚拟币系列（module-9） ----------

def test_crypto_manifest_has_12_articles():
    ce = load_module()
    assert len(ce.CRYPTO_MANIFEST) == 12
    nums = sorted(e["num"] for e in ce.CRYPTO_MANIFEST)
    assert nums == list(range(1, 13))


def test_crypto_target_rel_shape():
    ce = load_module()
    e = {"num": 1, "target": "什么是区块链"}
    assert ce.crypto_target_rel(e) == "module-9/01-什么是区块链.md"


def test_scope_css_prefixes_selectors():
    ce = load_module()
    css = ".hero { text-align:center; } body { background:#0f1220; } * { margin:0; }"
    out = ce.scope_css(css, ".eli5-crypto.eli5-c01")
    assert ".eli5-crypto.eli5-c01 .hero { text-align:center; }" in out
    assert ".eli5-crypto.eli5-c01 { background:#0f1220; }" in out
    assert ".eli5-crypto.eli5-c01 * { margin:0; }" in out


def test_scope_css_comma_and_descendant():
    ce = load_module()
    out = ce.scope_css(".a, .b .c { color:red; }", ".eli5-crypto.eli5-c02")
    assert ".eli5-crypto.eli5-c02 .a, .eli5-crypto.eli5-c02 .b .c { color:red; }" in out


def test_scope_css_media_inner_scoped_keyframes_kept():
    ce = load_module()
    css = (
        "@media(max-width:600px){ .duel .box{flex:1 1 100%;} }"
        "@keyframes roll { 0%{transform:rotate(0)} 100%{transform:rotate(360deg)} }"
    )
    out = ce.scope_css(css, ".eli5-crypto.eli5-c03")
    assert "@media(max-width:600px) { .eli5-crypto.eli5-c03 .duel .box { flex:1 1 100%; } }" in out
    assert "@keyframes roll" in out
    assert "0%{transform:rotate(0)}" in out          # keyframes 内部保持原样
    assert ".eli5-crypto.eli5-c03 0%" not in out     # 百分比选择器不能被加前缀


def test_scope_css_renames_keyframes_with_ns_id():
    """传 ns_id 时：keyframes 改名 + animation 引用同步改写（解决同名冲突）。"""
    ce = load_module()
    css = "@keyframes dash { 0%{opacity:0} } .x { animation:dash 1.5s infinite; }"
    out = ce.scope_css(css, ".eli5-esp32.eli5-e05", "eli5_e05")
    assert "@keyframes eli5_e05-dash {" in out
    assert "animation:eli5_e05-dash 1.5s infinite" in out
    assert "animation:dash" not in out
    # 原名 keyframes 定义不再存在
    assert "@keyframes dash " not in out


def test_scope_css_no_rename_without_ns_id():
    """不传 ns_id 时保持原行为（keyframes 原样）。"""
    ce = load_module()
    out = ce.scope_css("@keyframes roll { 0%{x:0} }", ".eli5-crypto.eli5-c03")
    assert "@keyframes roll" in out


def test_crypto_sources_exist():
    ce = load_module()
    missing = [
        e["src"] for e in ce.CRYPTO_MANIFEST
        if not (ROOT / "eli5" / e["src"]).is_file()
    ]
    assert missing == [], f"缺少虚拟币源文件：{missing}"
    assert (ROOT / "eli5" / ce.CRYPTO_INDEX_SRC).is_file()


# ---------- ESP32 系列（module-10） ----------

def test_esp32_manifest_has_6_articles():
    ce = load_module()
    assert len(ce.ESP32_MANIFEST) == 6
    nums = sorted(e["num"] for e in ce.ESP32_MANIFEST)
    assert nums == list(range(1, 7))


def test_esp32_target_rel_shape():
    ce = load_module()
    e = {"num": 1, "target": "点亮第一盏灯"}
    assert ce.esp32_target_rel(e) == "module-10/01-点亮第一盏灯.md"


def test_esp32_sources_exist():
    ce = load_module()
    missing = [
        e["src"] for e in ce.ESP32_MANIFEST
        if not (ROOT / "eli5" / e["src"]).is_file()
    ]
    assert missing == [], f"缺少 ESP32 源文件：{missing}"
    assert (ROOT / "eli5" / ce.ESP32_INDEX_SRC).is_file()


def test_esp32_index_md_shape():
    ce = load_module()
    idx = ce.esp32_index_md('<div class="wrap"></div>')
    assert idx.startswith("---\ntitle: 模块十·ESP32 与智能硬件\n---\n\n")
    assert '<div class="eli5-esp32 eli5-eidx">\n' in idx
    assert "wechat-cta" in idx


def test_crypto_article_and_index_md_shape():
    ce = load_module()
    body = '<div class="hero"><h1>hi</h1></div>'
    article = f'<div class="eli5-crypto eli5-c01">\n{body}\n</div>\n{ce.visual_footer()}'
    assert article.startswith('<div class="eli5-crypto eli5-c01">\n')
    assert "wechat-cta" in article
    idx = ce.crypto_index_md(body)
    assert idx.startswith("---\ntitle: 模块九·区块链与虚拟币\n---\n\n")
    assert '<div class="eli5-crypto eli5-cidx">\n' in idx

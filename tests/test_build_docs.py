import sys, importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_module():
    return importlib.import_module("build_docs")


def test_manifest_has_37_articles():
    bd = load_module()
    assert len(bd.MANIFEST) == 37


def test_manifest_nums_unique_and_complete():
    bd = load_module()
    nums = sorted(e["num"] for e in bd.MANIFEST)
    assert nums == list(range(1, 38))


def test_manifest_modules_cover_1_to_8():
    bd = load_module()
    assert sorted({e["module"] for e in bd.MANIFEST}) == [1, 2, 3, 4, 5, 6, 7, 8]


def test_target_rel_path_shape():
    bd = load_module()
    e = {"num": 5, "module": 1, "target": "Pod-最小调度单元"}
    assert bd.target_rel(e) == "module-1/05-Pod-最小调度单元.md"


def test_has_source_true_when_file_exists(tmp_path):
    bd = load_module()
    src = tmp_path / "demo.md"
    src.write_text("# x\n")
    entry = {"src": "demo.md"}
    assert bd.has_source(entry, tmp_path) is True


def test_has_source_false_when_missing(tmp_path):
    bd = load_module()
    assert bd.has_source({"src": "nope.md"}, tmp_path) is False


def test_has_source_false_when_src_none(tmp_path):
    bd = load_module()
    assert bd.has_source({"src": None}, tmp_path) is False


def test_placeholder_contains_title_and_hint():
    bd = load_module()
    e = {"num": 10, "module": 3, "title": "StatefulSet：有状态应用的正确姿势",
         "target": "StatefulSet-有状态应用", "src": None}
    out = bd.placeholder_md(e)
    assert "StatefulSet" in out
    assert "完整版整理中" in out
    assert "module-3/10-StatefulSet-有状态应用.md" in out


def test_module_index_lists_articles():
    bd = load_module()
    entries = [
        {"num": 1, "module": 1, "title": "K8s 是什么", "target": "a", "src": "x.md"},
        {"num": 2, "module": 1, "title": "核心概念", "target": "b", "src": None},
    ]
    out = bd.module_index_md("入门与核心概念", entries)
    assert "入门与核心概念" in out
    assert "K8s 是什么" in out
    assert "01-a.md" in out
    assert "核心概念" in out


def test_rewrite_links_maps_jianjie_to_site_target():
    bd = load_module()
    text = "上一篇：[第 26 篇](26-链路追踪-Jaeger-OpenTelemetry-精简.md)"
    out = bd.rewrite_links(text, {"module": 6})
    assert "26-链路追踪.md" in out
    assert "精简" not in out


def test_rewrite_links_maps_directory_to_home():
    bd = load_module()
    out = bd.rewrite_links("[目录](./00-目录.md)", {"module": 5})
    assert "../index.md" in out


def test_rewrite_links_leaves_http():
    bd = load_module()
    s = "[x](https://example.com/a.md)"
    assert bd.rewrite_links(s, {"module": 1}) == s


def test_rewrite_links_leaves_unchanged_internal():
    bd = load_module()
    s = "[详见](index.md)"
    assert bd.rewrite_links(s, {"module": 1}) == s


def test_article_footer_has_qr_and_account():
    bd = load_module()
    footer = bd.article_footer()
    assert "../assets/wechat-qrcode.png" in footer
    assert bd.WECHAT_ACCOUNT in footer
    assert "wechat-cta" in footer


def test_main_appends_footer_only_to_complete_articles(tmp_path):
    bd = load_module()
    src_dir = tmp_path / "src"
    docs_dir = tmp_path / "docs"
    src_dir.mkdir()

    full_entry = next(e for e in bd.MANIFEST if e["num"] == 1)          # 有完整版
    placeholder_entry = next(e for e in bd.MANIFEST if e["num"] == 10)  # src=None 占位
    (src_dir / full_entry["src"]).write_text("# 完整版正文\n", encoding="utf-8")

    assert bd.main(src_dir, docs_dir) == 0

    complete_out = docs_dir / bd.target_rel(full_entry)
    placeholder_out = docs_dir / bd.target_rel(placeholder_entry)
    assert "../assets/wechat-qrcode.png" in complete_out.read_text(encoding="utf-8")
    assert "wechat-qrcode" not in placeholder_out.read_text(encoding="utf-8")

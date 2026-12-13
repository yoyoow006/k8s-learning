#!/usr/bin/env python3
"""清单驱动的本地构建工具：把源文章目录里的完整版拷进 docs/，并为缺失项生成占位页。

CI 不调用本脚本；它是本地开发工具。新增/补全文章后本地运行一次即可。
源文章目录默认为仓库同级 ../k8s_articles。
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
SOURCE_DIR_DEFAULT = ROOT.parent / "k8s_articles"
DOCS_DIR = ROOT / "docs"

# 模块标题
MODULE_TITLES = {
    1: "入门与核心概念",
    2: "核心机制",
    3: "核心资源",
    4: "存储体系",
    5: "安全与权限",
    6: "可观测性",
    7: "CI/CD 与 GitOps",
    8: "生态工具链",
}

# 唯一事实源：37 篇文章
# src 为源文章目录里的完整版文件名；None 表示尚无完整版（生成占位）
MANIFEST = [
    {"num": 1,  "module": 1, "title": "K8s 是什么？为什么需要它？", "target": "k8s-是什么-为什么需要它", "src": "01-k8s-是什么-为什么需要它.md"},
    {"num": 2,  "module": 1, "title": "K8s 核心概念速览", "target": "k8s-核心概念速览", "src": "02-k8s-核心概念速览.md"},
    {"num": 3,  "module": 1, "title": "10 分钟搭建你的第一个 K8s 集群", "target": "搭建第一个集群", "src": "03-k8s-搭建第一个集群.md"},
    {"num": 4,  "module": 1, "title": "K8s 整体架构深度解析", "target": "架构深度解析", "src": "04-k8s-架构深度解析.md"},
    {"num": 5,  "module": 1, "title": "Pod：K8s 调度的最小单元", "target": "Pod-最小调度单元", "src": "05-pod-k8s最小调度单元.md"},
    {"num": 6,  "module": 2, "title": "声明式 API 与控制循环", "target": "声明式API与控制循环", "src": "06-声明式API与控制循环.md"},
    {"num": 7,  "module": 2, "title": "自动化编排与调度", "target": "自动化编排与调度", "src": "07-自动化编排与调度.md"},
    {"num": 8,  "module": 2, "title": "网络模型：Pod 如何相互通信", "target": "网络模型", "src": "08-网络模型.md"},
    {"num": 9,  "module": 3, "title": "Deployment：掌控无状态应用", "target": "Deployment-掌控无状态应用", "src": "09-Deployment-掌控无状态应用.md"},
    {"num": 10, "module": 3, "title": "StatefulSet：有状态应用的正确姿势", "target": "StatefulSet-有状态应用", "src": "10-StatefulSet-有状态应用的正确姿势.md"},
    {"num": 11, "module": 3, "title": "DaemonSet：每个节点都要有", "target": "DaemonSet-每个节点都要有", "src": "11-DaemonSet-每个节点都要有.md"},
    {"num": 12, "module": 3, "title": "ConfigMap & Secret：配置管理双剑客", "target": "ConfigMap与Secret", "src": "12-ConfigMap与Secret-配置管理双剑客.md"},
    {"num": 13, "module": 3, "title": "Service 深入：ClusterIP/NodePort/LoadBalancer", "target": "Service深入", "src": "13-Service深入-ClusterIP-NodePort-LoadBalancer.md"},
    {"num": 14, "module": 3, "title": "Ingress：一个域名搞定多服务路由", "target": "Ingress", "src": "14-Ingress-一个域名搞定多服务路由.md"},
    {"num": 15, "module": 4, "title": "Volume 基础：emptyDir/hostPath/nfs", "target": "Volume基础", "src": "15-Volume基础-emptyDir-hostPath-nfs.md"},
    {"num": 16, "module": 4, "title": "PV & PVC：存储抽象详解", "target": "PV-PVC详解", "src": "16-PV-PVC-详解-存储抽象.md"},
    {"num": 17, "module": 4, "title": "StorageClass：动态存储按需创建 PV", "target": "StorageClass", "src": "17-StorageClass-动态存储-按需创建PV.md"},
    {"num": 18, "module": 4, "title": "存储实战：MySQL/Redis 持久化部署", "target": "存储实战", "src": "18-存储实战-MySQL-Redis持久化部署.md"},
    {"num": 19, "module": 5, "title": "RBAC 权限控制", "target": "RBAC权限控制", "src": "19-RBAC-权限控制.md"},
    {"num": 20, "module": 5, "title": "ServiceAccount 深入", "target": "ServiceAccount深入", "src": "20-ServiceAccount-深入.md"},
    {"num": 21, "module": 5, "title": "NetworkPolicy 网络策略", "target": "NetworkPolicy", "src": "21-NetworkPolicy-网络策略.md"},
    {"num": 22, "module": 5, "title": "Pod 安全：SecurityContext 与 PSA", "target": "Pod安全", "src": "22-Pod安全-SecurityContext与PSA.md"},
    {"num": 23, "module": 6, "title": "监控全景：Prometheus + Grafana", "target": "监控全景", "src": "23-监控全景-Prometheus-Grafana.md"},
    {"num": 24, "module": 6, "title": "Prometheus 实战：自定义指标与告警", "target": "Prometheus实战", "src": "24-Prometheus实战-自定义指标与告警.md"},
    {"num": 25, "module": 6, "title": "日志管理：EFK vs Loki", "target": "日志管理", "src": "25-日志管理-EFK-vs-Loki.md"},
    {"num": 26, "module": 6, "title": "链路追踪：Jaeger/OpenTelemetry", "target": "链路追踪", "src": "26-链路追踪-Jaeger-OpenTelemetry.md"},
    {"num": 27, "module": 6, "title": "健康检查与探针：Liveness/Readiness/Startup", "target": "健康检查与探针", "src": "27-健康检查与探针-Liveness-Readiness-Startup.md"},
    {"num": 28, "module": 7, "title": "CI/CD 全景：从 Jenkins 到 GitOps", "target": "CICD全景", "src": "28-CICD全景-从Jenkins到GitOps.md"},
    {"num": 29, "module": 7, "title": "Helm 入门到实战", "target": "Helm入门到实战", "src": "29-Helm入门到实战.md"},
    {"num": 30, "module": 7, "title": "Kustomize 配置管理", "target": "Kustomize配置管理", "src": "30-Kustomize配置管理.md"},
    {"num": 31, "module": 7, "title": "Argo CD 实战：GitOps 部署", "target": "ArgoCD实战", "src": "31-ArgoCD实战-GitOps部署.md"},
    {"num": 32, "module": 7, "title": "镜像全流程：构建/推送/拉取/安全扫描", "target": "镜像全流程", "src": "32-镜像全流程-构建推送拉取策略安全扫描.md"},
    {"num": 33, "module": 8, "title": "Istio 服务网格入门", "target": "Istio服务网格入门", "src": "33-Istio服务网格入门.md"},
    {"num": 34, "module": 8, "title": "Istio 实战：流量拆分/熔断/限流", "target": "Istio实战", "src": "34-Istio实战-流量拆分熔断限流.md"},
    {"num": 35, "module": 8, "title": "Operator 入门：CRD 自定义控制器", "target": "Operator入门", "src": "35-Operator入门-CRD自定义控制器.md"},
    {"num": 36, "module": 8, "title": "多集群管理", "target": "多集群管理", "src": "36-多集群管理.md"},
    {"num": 37, "module": 8, "title": "K8s 故障排查手册", "target": "故障排查手册", "src": "37-K8s故障排查手册.md"},
]


def target_rel(entry) -> str:
    """返回相对 docs/ 的目标路径，如 module-1/05-Pod-最小调度单元.md"""
    return f"module-{entry['module']}/{entry['num']:02d}-{entry['target']}.md"


def has_source(entry, source_dir: Path) -> bool:
    src = entry.get("src")
    if not src:
        return False
    return (Path(source_dir) / src).is_file()


def placeholder_md(entry) -> str:
    rel = target_rel(entry)
    return f"""# {entry['title']}

!!! warning "完整版整理中"
    本文完整版正在整理中，敬请期待。

**所属模块**：模块 {entry['module']}　|　**篇号**：第 {entry['num']} 篇

---

完整版写好后，本文（`docs/{rel}`）会被替换为完整内容：

1. 把完整版 Markdown 放到源文章目录（同级 `../k8s_articles`），文件名任意；
2. 在 `build_docs.py` 的 `MANIFEST` 中，把本条目的 `src` 填为该文件名；
3. 运行 `python build_docs.py`，`docs/{rel}` 即被替换为完整内容。
"""


def module_index_md(module_title: str, entries) -> str:
    lines = [f"# 模块·{module_title}", ""]
    for e in entries:
        rel = target_rel(e)
        lines.append(f"- [第 {e['num']} 篇 · {e['title']}]({Path(rel).name})")
    return "\n".join(lines) + "\n"


# 公众号名称（文末关注卡片）
WECHAT_ACCOUNT = "玥哲"


def article_footer() -> str:
    """完整版文章末尾的「关注公众号」卡片（Markdown）。

    占位篇与模块首页不加。整体包在一个 md_in_html 的 div 里，图片用
    Markdown 语法（MkDocs 自动改写路径），文字居中由 stylesheets/extra.css
    的 .wechat-cta 控制。
    """
    return f"""

---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「{WECHAT_ACCOUNT}」**，获取更多 K8s 实战内容

</div>
"""


_NUM_RE = re.compile(r"^\.?/?(\d{1,2})")
_MD_LINK_RE = re.compile(r"\]\((?P<target>[^)#]+\.md)\)")


def _num_to_target():
    return {e["num"]: Path(target_rel(e)).name for e in MANIFEST}


def rewrite_links(text: str, entry) -> str:
    """把文章里指向源文件名（精简版/系列目录）的内部链接，改写为站点目标文件名。

    规则（仅作用于本地 .md 链接，不动 http 与锚点）：
    - 含「目录」的链接 → 站点首页 ../index.md
    - 以篇号 NN 开头、且 NN 在 MANIFEST 中 → 改写为对应站点文件名（同模块同目录）
    - 其余（如已正确的 index.md）保持不变
    """
    num_map = _num_to_target()

    def repl(m):
        target = m.group("target")
        if "://" in target:
            return m.group(0)
        base = target.rsplit("/", 1)[-1]
        if "目录" in base:
            return "](../index.md)"
        nm = _NUM_RE.match(base)
        if nm and int(nm.group(1)) in num_map:
            return f"]({num_map[int(nm.group(1))]})"
        return m.group(0)

    return _MD_LINK_RE.sub(repl, text)


def main(source_dir: Path = SOURCE_DIR_DEFAULT, docs_dir: Path = DOCS_DIR) -> int:
    source_dir = Path(source_dir)
    docs_dir = Path(docs_dir)
    print("[WARN] build_docs.py 是旧版 Markdown 管线，会覆盖 ELI5 图解文章；"
          "当前内容管线请使用 convert_eli5.py", file=sys.stderr)
    if not source_dir.is_dir():
        print(f"[ERROR] 源文章目录不存在：{source_dir}", file=sys.stderr)
        return 1

    n_full = n_placeholder = 0
    missing_src = []
    by_module = {}
    for e in MANIFEST:
        by_module.setdefault(e["module"], []).append(e)
        dest = docs_dir / target_rel(e)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if has_source(e, source_dir):
            content = (source_dir / e["src"]).read_text(encoding="utf-8")
            content = rewrite_links(content, e)
            content += article_footer()
            dest.write_text(content, encoding="utf-8")
            n_full += 1
        else:
            if e.get("src"):
                missing_src.append(e["src"])
            dest.write_text(placeholder_md(e), encoding="utf-8")
            n_placeholder += 1

    # 各模块首页
    for module, entries in by_module.items():
        idx = docs_dir / f"module-{module}" / "index.md"
        idx.write_text(module_index_md(MODULE_TITLES[module], entries), encoding="utf-8")

    print(f"[OK] 完整版 {n_full} 篇，占位 {n_placeholder} 篇")
    if missing_src:
        print("[WARN] 以下 src 在源目录找不到（已转为占位）：")
        for s in missing_src:
            print(f"  - {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

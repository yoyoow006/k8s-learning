# 从零开始学 Kubernetes

> 面向有一定开发经验、但还没深入接触 K8s 的工程师。从核心概念一路到生产实战，共 **8 大模块、37 篇**。

每一篇都配有可**一键复制 / 单独下载**的 YAML 与命令示例——下载下来直接 `kubectl apply`，动手跑通。

---

## 学习路径

| 阶段 | 模块 | 你将掌握 |
|------|------|----------|
| 入门 | [模块一·入门与核心概念](module-1/index.md) | K8s 是什么、核心概念、搭集群、架构、Pod |
| 基础 | [模块二·核心机制](module-2/index.md) | 声明式 API、调度、网络模型 |
| 核心 | [模块三·核心资源](module-3/index.md) | Deployment / StatefulSet / DaemonSet / ConfigMap / Service / Ingress |
| 进阶 | [模块四·存储体系](module-4/index.md) | Volume / PV-PVC / StorageClass / 存储实战 |
| 进阶 | [模块五·安全与权限](module-5/index.md) | RBAC / ServiceAccount / NetworkPolicy / Pod 安全 |
| 进阶 | [模块六·可观测性](module-6/index.md) | Prometheus / 日志 / 链路追踪 / 探针 |
| 实战 | [模块七·CI/CD 与 GitOps](module-7/index.md) | CI/CD 全景 / Helm / Kustomize / Argo CD / 镜像 |
| 高阶 | [模块八·生态工具链](module-8/index.md) | Istio / Operator / 多集群 / 故障排查 |

!!! tip "怎么用这个站点"
    - **左侧导航**按模块组织，**顶部**可一键切换模块；
    - **右上角搜索**支持全文检索；
    - 每段代码都可**复制**或**下载为独立文件**直接运行；
    - 标注「完整版整理中」的篇章正在持续更新。

---

## 源码与反馈

本站源码托管于 [GitHub](https://github.com/yoyoow006/k8s-learning)，欢迎 Issue 与 Star。

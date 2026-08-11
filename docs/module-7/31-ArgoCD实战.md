# Argo CD 实战：GitOps 部署

> 从零开始学 Kubernetes · 第 31 篇

前情回顾：上一篇我们聊了 **Kustomize**——那个用「图层叠加」思想管理多环境配置的强大工具。不用写复杂的模板，不用维护大量重复的 YAML，base 定义基础配置，overlay 定义差异，一套代码跑遍 dev/staging/prod。我们深入了解了 kustomization.yaml 的语法、patches、generators 以及生产环境中的最佳实践。

但停下来想想——配置管理解决了「YAML 怎么组织」的问题，可**部署这一步**还是得你手动敲 `kubectl apply -k overlays/prod`。开发改了代码，CI 跑完构建，新的镜像 tag 出来了，你还得手动去改 Kustomize 的 image tag，再手动 apply。

半夜三点被叫起来回滚，手抖多敲了一个空格，线上就炸了。人肉操作，天生不可靠。

**Argo CD 就是来终结这个问题的。**

---

## 为什么要学 Argo CD？

想象一下，你是一个建筑工地的项目经理。

传统部署模式下，你是这样工作的：
1. 设计师发来新的施工图纸（Git 仓库有新 commit）
2. 你收到通知（CI 构建完成）
3. 你拿着图纸去工地，对着工人大喊：「把三楼那堵墙拆了，换成玻璃幕墙！」（手动 kubectl apply）
4. 工人按你说的改了
5. 你发现改错了，又跑回去喊：「改回来！」

这个过程中，你（运维人员）是**唯一的执行者**，也是**唯一的故障点**。你忘了改，系统就保持旧状态；你改错了，系统就崩溃；你生病请假了，部署就停摆。

GitOps 模式下，工作是这样：
1. 设计师发来新的施工图纸（Git push）
2. 施工队自动收到通知，比对图纸差异
3. 施工队自动按新图纸施工
4. 你在办公室的大屏幕上看着一切发生，有问题点一下「回滚」

这就是 GitOps 的核心哲学：**Git commit = 部署动作**。

---

# Block 1：GitOps 理念深入理解

## 1.1 GitOps 的三大支柱

GitOps 不是某个工具的商标，而是一套方法论。理解它的核心原则，才能真正用好 Argo CD。

### 支柱一：声明式（Declarative）

传统运维是**命令式**的：
```bash
kubectl scale deployment my-app --replicas=5
kubectl set image deployment my-app my-app=v2.0
```

GitOps 是**声明式**的：
```yaml
# Git 仓库中的 YAML
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 5
  template:
    spec:
      containers:
      - image: my-app:v2.0
```

关键区别：
- **命令式**：告诉系统「怎么做」（scale 到 5，set image）
- **声明式**：告诉系统「要什么」（replicas=5，image=v2.0）

声明式的巨大优势：**幂等性**。你执行 100 次，结果都是一样的。命令式操作执行第二次可能就报错（已经 scale 到 5 了，再 scale 就不是你想的那样了）。

### 支柱二：版本化（Versioned）

所有配置都在 Git 仓库中，每个变更都是一次 commit：
- 谁改的：Git author
- 什么时候改的：Git timestamp
- 改了什么：`git diff`
- 为什么改：commit message

这意味着：
- ✅ 天然的审计日志
- ✅ 出问题可以 `git revert`
- ✅ 可以用 PR/MR 流程做 Code Review
- ✅ 可以用 branch 保护机制（禁止直接 push 到 main）

### 支柱三：自动拉取（Automated）

GitOps 系统会**主动**拉取 Git 仓库的变化，而不是等着 CI 被动触发。

```
┌────────────────────────────────────────────────────────┐
│                     Git 仓库                            │
│                                                         │
│  main @ a3f8c2  ───────────────────────────────►  main  │
│  (旧版本)            git push                         (新版本)
│                                                         │
└─────────────────────┬──────────────────────────────────┘
                      │
        ┌─────────────┴─────────────┐
        │                           │
        ▼                           ▼
┌──────────────┐           ┌──────────────┐
│  CI/CD       │           │  Argo CD     │
│  (可选)      │           │  (持续轮询)   │
│  构建镜像     │           │  检测变化     │
└──────────────┘           └──────┬───────┘
                                   │
                                   ▼
                            ┌──────────────┐
                            │  K8s 集群     │
                            │  自动同步     │
                            └──────────────┘
```

注意：Argo CD **不依赖 CI**。即使你没有 CI，Argo CD 也能工作（你自己改 YAML push 到 Git，Argo CD 自动同步）。但在生产实践中，通常是 CI + Argo CD 组合：
- CI 负责构建镜像、更新 Git 中的 image tag
- Argo CD 负责把 Git 中的配置同步到 K8s

## 1.2 GitOps vs Push-based CD

传统 CI/CD 是「推式」部署：
```text
┌────────┐   构建    ┌─────────┐   push    ┌─────────┐
│ 开发者  │ ────────► │ CI/CD   │ ────────► │ K8s集群  │
└────────┘           └─────────┘           └─────────┘
                                  ▲
                                  │
                            需要集群凭证
```

GitOps 是「拉式」部署：
```text
┌────────┐   push    ┌─────────┐   pull    ┌─────────┐
│ 开发者  │ ────────► │ Git仓库  │ ◄──────── │ Argo CD │
└────────┘           └─────────┘           └─────────┘
                                           │
                                           │ pull Git
                                           ▼
                                      ┌─────────┐
                                      │ K8s集群  │
                                      └─────────┘
```

关键区别：

| 维度 | Push-based (传统) | GitOps (拉式) |
|------|-------------------|---------------|
| **部署方向** | CI 推送到集群 | Argo CD 从 Git 拉 |
| **凭证管理** | CI 需要集群 kubeconfig | Argo CD 在集群内运行，不需要外部凭证 |
| **安全性** | CI 被攻陷 = 集群被攻陷 | Git 被攻陷 ≠ 集群被攻陷（Argo CD 可以拒绝同步） |
| **网络拓扑** | CI 需要能访问集群 | Argo CD 只需要访问 Git |
| **可见性** | CI 日志分散 | Argo CD UI 统一展示所有应用状态 |
| **回滚** | CI 需要重新部署旧版本 | Argo CD 回滚 = Git revert |

## 1.3 什么时候用 GitOps

GitOps 不是银弹。以下场景**特别适合** GitOps：

- ✅ 多环境部署（dev/staging/prod）
- ✅ 多集群管理（多个 K8s 集群）
- ✅ 需要严格审计的行业（金融、医疗）
- ✅ 团队规模较大，需要协作
- ✅ 需要快速回滚能力

以下场景 GitOps **不是最佳选择**：

- ❌ 临时实验环境
- ❌ 极其简单的单应用部署（直接 Helm 可能更简单）
- ❌ 非 K8s 资源（比如还要部署虚拟机、数据库实例等需要混合编排）

---

# Block 2：Argo CD 架构与组件

## 2.1 Argo CD 是什么

**Argo CD** 是 CNCF 毕业项目，专门为 Kubernetes 设计的 GitOps 持续部署（CD）工具。

官网定义：> *"Argo CD is a declarative, GitOps continuous delivery tool for Kubernetes."*

它的核心能力可以概括为一句话：**watch 你的 Git 仓库，自动把 YAML 同步到 K8s 集群。**

### Argo CD vs Flux CD

两大主流 GitOps 工具对比：

| 特性 | Argo CD | Flux CD |
|------|---------|---------|
| **UI Dashboard** | ✅ 自带美观 Web UI | ❌ 无内置 UI，需要第三方 |
| **手动同步** | ✅ UI 一键同步 | ⚠️ 需命令行 `flux reconcile` |
| **多集群管理** | ✅ 原生支持，一个 UI 管理所有集群 | ✅ 支持但配置复杂 |
| **RBAC** | ✅ SSO 集成（Dex/LDAP/OIDC） | ✅ 基于 Kubernetes RBAC |
| **Application CRD** | ✅ 声明式 Application 资源 | ⚠️ 用 Kustomization/HR 风格 |
| **学习曲线** | 中等 | 较陡 |
| **社区活跃度** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **安装复杂度** | 低（一条命令） | 中低 |
| **Helm 支持** | ✅ 原生 | ✅ 原生 |
| **Kustomize 支持** | ✅ 原生 | ✅ 原生 |

> 💡 **选择建议**：
> - 需要可视化界面 → Argo CD
> - 追求轻量极简 → Flux CD
> - 需要多集群统一管理 → Argo CD
> - 已有大量 Flux CD 经验 → Flux CD
> - 本系列聚焦 Argo CD

## 2.2 Argo CD 架构详解

先看完整架构图：

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Argo CD (argocd namespace)                        │
│                                                                     │
│  ┌─────────────┐    ┌──────────────┐    ┌───────────────┐           │
│  │  API Server  │    │ Repo Server  │    │  Application   │           │
│  │              │    │              │    │   Controller   │           │
│  │  - CRUD API  │    │ - 克隆Git     │    │ - 轮询 Git     │           │
│  │  - Web UI    │◄───│ - 渲染模板    │◄───│ - 对比状态     │           │
│  │  - gRPC API  │    │ - 缓存manifest│    │ - 执行同步     │           │
│  │  - Auth (Dex)│    │              │    │ - 健康检查     │           │
│  └──────┬──────┘    └──────────────┘    └───────┬───────┘           │
│         │                                         │                   │
└─────────┼─────────────────────────────────────────┼───────────────────┘
          │ UI/CLI/gRPC                          │ 同步指令
          │                                       │
┌─────────┴──────────┐                   ┌────────┴────────┐
│  用户/管理员        │                   │  Redis (缓存)   │
│  浏览器 / CLI      │                   │  (可选)         │
└────────────────────┘                   └─────────────────┘
          
┌─────────────────────────────────────────────────────────────────────┐
│                        Git 仓库                                      │
│                                                                     │
│  k8s-manifests/                                                     │
│  ├── base/                                                          │
│  │   ├── deployment.yaml                                            │
│  │   ├── service.yaml                                               │
│  │   └── kustomization.yaml                                         │
│  └── overlays/                                                      │
│      ├── dev/kustomization.yaml                                     │
│      └── prod/kustomization.yaml                                    │
│                                                                     │
│  ◄────────────────────────────────────────────────────────────────  │
│              Application Controller 定期轮询                          │
└─────────────────────────────────────────────────────────────────────┘
```

### 核心组件详解

| 组件 | 职责 | 技术实现 | 类比 |
|------|------|----------|------|
| **Application Controller** | 监听 Git 变化，对比当前状态与期望状态，执行同步 | Go 编写，使用 informer 监听 K8s 资源 | 施工队长 |
| **Repo Server** | 克隆 Git 仓库，渲染 Helm/Kustomize 模板，缓存结果 | Go 编写，支持 Helm/Kustomize/Jsonnet/YAML | 图纸翻译官 |
| **API Server** | 提供 CRUD API、Web UI、gRPC 接口，处理认证 | Go 编写，使用 Dex 做认证 | 前台接待 |
| **UI (Web UI)** | 基于 React 的管理界面，可视化应用状态 | React + TypeScript | 办公室展示墙 |
| **Dex** | OIDC 认证提供商，支持 LDAP/SAML/GitHub/GitLab | Go 编写，OAuth2/OIDC 代理 | 身份验证员 |

### 数据流详解

一个完整的同步流程：

```text
1. 用户创建 Application CRD
         │
         ▼
2. Application Controller 检测到新 Application
         │
         ▼
3. 通知 Repo Server 拉取 Git 仓库并渲染
         │
         ├─> Repo Server clone Git 仓库
         ├─> 检测是 Kustomize/Helm/纯 YAML
         ├─> 渲染成标准 K8s YAML
         └─> 缓存到 Redis（可选）
         │
         ▼
4. Application Controller 获取渲染后的 manifests
         │
         ▼
5. 对比 Git 期望状态 vs K8s 当前状态
         │
         ├─> 没差异 → 标记为 Synced
         ├─> 有差异 → 根据 Sync Policy 决定
         │   ├─> 自动同步 → 立即执行
         │   └─> 手动同步 → 等待用户触发
         │
         ▼
6. 执行同步（kubernetes apply）
         │
         ▼
7. 持续监控资源健康状态
         │
         ├─> Deployment → 检查 replicas 是否就绪
         ├─> Service → 检查是否有 endpoints
         ├─> Ingress → 检查是否有地址配置
         └─> StatefulSet → 检查每个 Pod 是否就绪
```

## 2.3 Argo CD 的核心概念

### Application CRD

Argo CD 引入了 `Application` 自定义资源（CRD），这是它的核心抽象。

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: my-app
  namespace: argocd
spec:
  project: default
  source:               # 从哪里来
    repoURL: https://github.com/org/manifests.git
    targetRevision: main
    path: overlays/dev
  destination:          # 到哪里去
    server: https://kubernetes.default.svc
    namespace: my-app
  syncPolicy:           # 怎么同步
    automated:
      prune: true
      selfHeal: true
```

Application 就是 Argo CD 的「部署单」，告诉它：
- 源：去哪个 Git 仓库、哪个分支、哪个目录找 YAML
- 目标：部署到哪个集群、哪个 namespace
- 策略：自动同步还是手动同步，要不要 prune

### Project

Project 是 Application 的逻辑分组，用于：
- 隔离不同团队的 Application
- 限制 Application 的部署范围（只能部署到特定 namespace/集群）
- 统一配置 RBAC 权限

```yaml
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: team-a
  namespace: argocd
spec:
  description: Team A 的应用
  sourceRepos:                              # 允许的 Git 仓库
  - https://github.com/team-a/*
  - https://gitlab.company.com/team-a/*
  destinations:                              # 允许部署的目标
  - namespace: 'team-a-*'
    server: https://kubernetes.default.svc
  roles:                                     # 项目级 RBAC
  - name: team-a-developers
    description: Team A 开发者
    policies:
    - p, proj:team-a:developers, applications, *, team-a/*
```

### Sync Status

Application 有几种状态，UI 上会用不同颜色标识：

| 状态 | 颜色 | 说明 |
|------|------|------|
| **Synced** | 🟢 | Git 和 K8s 状态一致 |
| **OutOfSync** | 🔴 | Git 和 K8s 状态不一致，需要同步 |
| **Unknown** | ⚪ | Argo CD 还没完成状态检查 |
| **Progressing** | 🔵 | 正在执行同步 |
| **FailedToSync** | 🔴 | 同步失败 |

### Health Status

每个资源都有自己的健康状态：

| 资源类型 | Healthy 条件 |
|----------|--------------|
| **Deployment** | 所有 replicas 都 Ready，没有更旧的 Deployment 存在 |
| **StatefulSet** | 所有 replicas 都 Ready |
| **Service** | 至少有一个 endpoint（除非是 Headless） |
| **Ingress** | 有地址配置 |
| **PVC** | Bound 状态 |
| **Pod** | Phase=Running 且所有 Container 都 ready |

---

# Block 3：安装与配置

## 3.1 安装 Argo CD

### 方式一：快速体验（Namespace 模式）

适合本地开发、测试：

```bash
# 1. 创建 namespace
kubectl create namespace argocd

# 2. 安装 Argo CD
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# 3. 等待所有 Pod 就绪
kubectl wait --for=condition=available --timeout=600s \
  deployment/argocd-server -n argocd

# 4. 端口转发访问 UI
kubectl port-forward svc/argocd-server -n argocd 8080:443

# 5. 获取初始密码
argocd admin initial-password -n argocd
# 输出类似：xG4vP2hN9mT8kL3qW6rY

# 6. 浏览器打开 https://localhost:8080
# 用户名: admin
# 密码: (上面获取的初始密码)
```

> ⚠️ **注意**：使用 `--insecure` 跳过证书验证（仅用于本地测试）：
> ```bash
> argocd login localhost:8080 --insecure
> ```

### 方式二：生产安装（全局模式）

生产环境推荐安装到集群级别（不指定 namespace）：

```bash
# 直接安装，不指定 -n argocd
kubectl apply -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
```

**区别**：

| 安装模式 | Namespace | 权限范围 | 适用场景 |
|----------|-----------|----------|----------|
| **Namespace 模式** | argocd | 只能管理 argocd namespace 内的资源 | 本地测试 |
| **全局模式** | argocd | 可以管理所有 namespace 的资源 | 生产环境 |

> ⚠️ **生产环境建议**：
> - 使用全局模式安装
> - 配置严格的 RBAC
> - 启用 SSO（Dex + LDAP/OIDC）
> - 启用 https（配置 TLS 证书）

### 安装 CLI 工具

虽然 UI 很好用，但 CLI 工具在脚本和 CI 中必不可少：

```bash
# macOS
brew install argocd

# Linux
curl -sLO https://github.com/argoproj/argo-cd/releases/latest/download/argocd-linux-amd64
chmod +x argocd-linux-amd64
sudo mv argocd-linux-amd64 /usr/local/bin/argocd

# 验证安装
argocd version

# 登录
argocd login localhost:8080 --insecure
# 用户名: admin
# 密码: (初始密码)
```

## 3.2 配置 Git 仓库访问

### 公有仓库（无需认证）

```bash
# 在 UI 上添加仓库
# Settings → Repositories → Connect Repo
# 或用 CLI：
argocd repo add https://github.com/your-org/public-repo.git
```

### 私有仓库（HTTPS + Token）

```bash
# 方式一：在 UI 添加（Settings → Repositories → Connect Repo using HTTPS）
# Repository URL: https://github.com/your-org/private-repo.git
# Username: your-github-username
# Password: your-personal-access-token

# 方式二：用 CLI 添加
argocd repo add https://github.com/your-org/private-repo.git \
  --username your-github-username \
  --password ghp_xxxxxxxxxxxxxxxxxxxx
```

> 💡 **GitHub Token 生成**：Settings → Developer settings → Personal access tokens → Generate new token，权限选 `repo`。

### 私有仓库（SSH + 密钥）

```bash
# 方式一：在 UI 添加（Settings → Repositories → Connect Repo using SSH）
# Repository URL: git@github.com:your-org/private-repo.git
# SSH Private Key: (粘贴你的私钥内容，包括 BEGIN/END 行)

# 方式二：用 CLI 添加
argocd repo add git@github.com:your-org/private-repo.git \
  --ssh-private-key-path ~/.ssh/id_rsa
```

### 多个 Git 仓库

Argo CD 支持管理多个 Git 仓库：

```bash
argocd repo add https://github.com/team-a/app1.git
argocd repo add https://github.com/team-a/app2.git
argocd repo add https://gitlab.company.com/team-b/app3.git

# 查看已添加的仓库
argocd repo list
```

## 3.3 配置多集群访问

### 管理本地集群

默认情况下，Argo CD 管理它自己运行的集群（`https://kubernetes.default.svc`）。

### 添加远程集群

```bash
# 1. 配置目标集群的 kubeconfig
kubectl config use-context prod-cluster

# 2. 在 Argo CD 所在的集群添加目标集群
argocd cluster add prod-cluster

# 3. 查看已管理的集群
argocd cluster list

# 输出示例：
# SERVER                                                          NAME        VERSION  STATUS   MESSAGE
# https://kubernetes.default.svc                                 in-cluster  Unknown   
# https://prod-k8s-api.company.com                               prod        v1.28.4  Active  
```

### 目标集群的权限

Argo CD 需要在目标集群上有足够的权限：

```bash
# 在目标集群上创建 ServiceAccount 和 RBAC
kubectl apply -f - <<EOF
apiVersion: v1
kind: ServiceAccount
metadata:
  name: argocd-manager
  namespace: kube-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: argocd-manager-role
rules:
- apiGroups:
  - '*'
  resources:
  - '*'
  verbs:
  - '*'
- nonResourceURLs:
  - '*'
  verbs:
  - '*'
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: argocd-manager-binding
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: argocd-manager-role
subjects:
- kind: ServiceAccount
  name: argocd-manager
  namespace: kube-system
EOF
```

---

# Block 4：实战 - 部署第一个应用

## 4.1 准备 Git 仓库

假设我们有一个应用，Git 仓库结构如下：

```
k8s-manifests/
├── base/
│   ├── deployment.yaml
│   ├── service.yaml
│   └── kustomization.yaml
└── overlays/
    ├── dev/
    │   └── kustomization.yaml
    └── prod/
        └── kustomization.yaml
```

**base/deployment.yaml**：
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-app
spec:
  replicas: 2
  selector:
    matchLabels:
      app: web-app
  template:
    metadata:
      labels:
        app: web-app
    spec:
      containers:
      - name: web-app
        image: myregistry.com/web-app:latest
        ports:
        - containerPort: 8080
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 256Mi
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 10
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 5
```

**base/service.yaml**：
```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-app
spec:
  selector:
    app: web-app
  ports:
  - port: 80
    targetPort: 8080
  type: ClusterIP
```

**base/kustomization.yaml**：
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- deployment.yaml
- service.yaml
```

**overlays/dev/kustomization.yaml**：
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: web-app-dev
resources:
- ../../base
images:
- name: myregistry.com/web-app
  newTag: v1.2.3-dev
replicas:
- count: 1
  name: web-app
```

## 4.2 创建 Application

### Application YAML

```yaml
# web-app-argocd.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web-app-dev
  namespace: argocd
  annotations:
    argocd.argoproj.io/sync-wave: "0"          # 同步波次，0 表示第一批同步
  finalizers:
    - resources-finalizer.argocd.argoproj.io    # 删除 Application 时自动清理关联资源
spec:
  # --- 项目配置 ---
  project: default                                # 默认项目，生产建议创建自定义项目

  # --- 源配置（从哪里来）---
  source:
    repoURL: https://github.com/your-org/k8s-manifests.git  # Git 仓库地址
    targetRevision: main                         # 分支 / tag / commit SHA
    path: overlays/dev                           # 仓库内的目录路径（Kustomize overlay）

  # --- 目标配置（到哪里去）---
  destination:
    server: https://kubernetes.default.svc       # 目标集群 API Server（当前集群）
    namespace: web-app-dev                        # 部署到哪个 namespace

  # --- 同步策略（怎么同步）---
  syncPolicy:
    automated:
      prune: true                                 # 自动删除 Git 里没有的资源
      selfHeal: true                              # 集群被手动改了，自动恢复
      allowEmpty: false                          # 不允许空目录（防止误删）
    syncOptions:
      - CreateNamespace=true                      # 自动创建目标 namespace
      - PrunePropagationPolicy=foreground         # 删除策略：foreground 等待依赖资源删除完成
      - ServerSideApply=true                      # 使用 Server-Side Apply 而不是 client-side apply
    retry:
      limit: 5                                    # 同步失败最多重试 5 次
      backoff:
        duration: 5s                              # 每次重试间隔
        factor: 2                                 # 间隔倍数（5s, 10s, 20s, 40s, 80s）
        maxDuration: 3m                           # 最大间隔

  # --- 忽略差异 ---
  ignoreDifferences:
  - group: apps
    kind: Deployment
    jsonPointers:
    - /spec/replicas                              # 忽略 replicas 的差异（允许手动扩缩容）

  # --- 健康检查 ---
  healthCheck:
    na: false                                     # 不禁用健康检查
```

### 逐字段详解

| 字段 | 说明 | 示例 |
|------|------|------|
| `source.repoURL` | Git 仓库地址，支持 HTTPS/SSH/GitLab/Gitea | `https://github.com/org/repo.git` |
| `source.targetRevision` | 分支名、tag 名、或 commit SHA | `main`, `v1.2.0`, `a3f8c2d` |
| `source.path` | 仓库内的路径，Argo CD 自动识别类型 | `overlays/dev`, `charts/my-chart` |
| `destination.server` | K8s API Server 地址 | `https://kubernetes.default.svc` |
| `destination.namespace` | 部署目标 namespace | `web-app-prod` |
| `syncPolicy.automated.prune` | Git 删了资源 → 集群也删 | `true` / `false` |
| `syncPolicy.automated.selfHeal` | 集群被手动改 → 自动恢复 | `true` / `false` |
| `syncOptions.CreateNamespace` | 自动创建 namespace | `true` / `false` |
| `syncOptions.ServerSideApply` | 使用 SSA 解决冲突 | `true` / `false` |

### 部署 Application

```bash
# 1. 应用到 Argo CD
kubectl apply -f web-app-argocd.yaml

# 2. 查看 Application 状态
argocd app get web-app-dev

# 3. 等待同步完成（自动模式下会自动触发同步）
argocd app wait web-app-dev --timeout 300

# 4. 查看 Pod 状态
kubectl get pods -n web-app-dev

# 输出示例：
# NAME                        READY   STATUS    RESTARTS   AGE
# web-app-6f8c4d9b7-x7k2p     1/1     Running   0          2m
```

## 4.3 在 UI 中查看状态

端口转发到本地：

```bash
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

浏览器打开 `https://localhost:8080`，你会看到一个漂亮的状态面板：

```
┌─────────────────────────────────────────────────────────────────┐
│  Applications            [🟢 web-app-dev]  Synced    Healthy    │
│  ─────────────────────────────────────────────────────────────  │
│                                                                 │
│  Cluster: https://kubernetes.default.svc                        │
│  Namespace: web-app-dev                                         │
│  Repository: github.com/your-org/k8s-manifests                  │
│  Path: overlays/dev                                              │
│  Revision: main@a3f8c21b                                        │
│                                                                 │
│  Status:  ✅ Healthy  ✅ Synced                                │
│                                                                 │
│  Resources: (2)                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 🟢 normal/Deployment  web-app  2/2 Ready  Updated 2m   │   │
│  │ 🟢 normal/Service     web-app  ClusterIP                 │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  [Sync]  [Refresh]  [History]  [Settings]                       │
└─────────────────────────────────────────────────────────────────┘
```

## 4.4 修改 Git，观察自动同步

现在我们来测试 Argo CD 的核心能力——自动同步。

```bash
# 在 Git 仓库本地修改
cd k8s-manifests

# 修改镜像版本
cat > overlays/dev/kustomization.yaml <<EOF
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: web-app-dev
resources:
- ../../base
images:
- name: myregistry.com/web-app
  newTag: v1.2.4-dev       # 从 v1.2.3-dev 升级
replicas:
- count: 3                 # 从 1 扩容到 3
  name: web-app
EOF

# 提交并推送
git add overlays/dev/kustomization.yaml
git commit -m "chore: upgrade web-app to v1.2.4 and scale to 3 replicas"
git push
```

Argo CD 会在 **3 分钟内**（默认轮询间隔）检测到变化并自动同步。

你也可以手动触发刷新：

```bash
# 方式一：UI 点击「Refresh」按钮

# 方式二：CLI 命令
argocd app get web-app-dev --refresh

# 查看同步进度
argocd app sync web-app-dev --timeout 300
```

查看结果：

```bash
# 检查 Deployment
kubectl get deployment web-app -n web-app-dev

# 输出：
# NAME      READY   UP-TO-DATE   AVAILABLE   AGE
# web-app   3/3     3            3           10m

# 检查 Pod 镜像
kubectl get pods -n web-app-dev -o jsonpath='{.items[*].spec.containers[0].image}'
# 输出：myregistry.com/web-app:v1.2.4-dev
```

### 配置 Webhook（即时同步）

不想等 3 分钟？可以配置 Git Webhook，Git push 后立刻通知 Argo CD。

在 GitHub/GitLab 配置 Webhook：

```yaml
# GitHub Webhook 配置
URL: https://argocd.example.com/api/webhook
Content type: application/json
Secret: (可选) your-webhook-secret
Events:
  - Push events
```

Argo CD 会自动检测 Application 的变化并立即触发同步。

## 4.5 回滚操作

Argo CD 的回滚超级简单——回到上一个 Git commit。

```bash
# 方式一：Git 层面回滚
cd k8s-manifests
git log --oneline
# 输出：
# a3f8c2b chore: upgrade to v1.2.4
# 7b9d1a5 chore: upgrade to v1.2.3

git revert a3f8c2b
git push

# Argo CD 会自动检测到变化并回滚

# 方式二：在 UI 中回滚
# Applications → web-app-dev → History → 选择历史版本 → Rollback

# 方式三：CLI 回滚到特定 revision
argocd app history web-app-dev
argocd app rollback web-app-dev 2  # 回滚到第 2 个历史版本
```

---

# Block 5：Sync Policy 深入剖析

## 5.1 自动同步 vs 手动同步

`syncPolicy` 是 Argo CD 最重要的配置，决定了「Git 变了之后怎么办」。

### 自动同步（Automated Sync）

```yaml
syncPolicy:
  automated:
    prune: true                               # 自动删除
    selfHeal: true                            # 自动修复
    allowEmpty: false                         # 不允许空目录
  syncOptions:
    - CreateNamespace=true
    - PrunePropagationPolicy=foreground
    - ServerSideApply=true
```

| 参数 | 作用 | 风险 |
|------|------|------|
| `prune: true` | Git 删了资源 → 集群也删 | ⚠️ 误删 Git 里的文件会导致集群资源被删 |
| `selfHeal: true` | 集群被手动改 → 自动恢复 | ⚠️ 紧急修复时改了集群会被秒回滚 |
| `allowEmpty: false` | 空目录不同步 | 防止误删所有资源 |
| `CreateNamespace=true` | 自动创建 namespace | 低风险 |
| `PrunePropagationPolicy=foreground` | 删除策略：foreground 等待依赖删除，background 后台删除 | foreground 更安全但慢 |
| `ServerSideApply=true` | 使用 SSA | 解决合并冲突，但要求 K8s 1.22+ |

### 手动同步（Manual Sync）

```yaml
syncPolicy:
  automated: {}                                  # 空对象 = 不开自动同步
  syncOptions:
    - CreateNamespace=true
```

需要手动触发：

```bash
# CLI 手动触发
argocd app sync web-app-dev

# UI 点击「Sync」按钮
```

## 5.2 不同环境的 Sync 策略

| 场景 | 推荐策略 | 原因 |
|------|---------|------|
| **开发环境** | ✅ 自动同步 + prune + selfHeal | 改了就生效，方便开发调试 |
| **测试环境** | ✅ 自动同步 + prune | 模拟生产部署流程 |
| **预发布环境** | ⚠️ 手动同步 + Auto-PR | 需要验证后再部署 |
| **生产环境** | ❌ 手动同步 + Approval | 每次部署需要人工确认 |

> ⚠️ **生产环境最佳实践**：
> - dev/staging 开启自动同步
> - **prod 必须手动同步**
> - 在 UI 上配置 `Require Approval`，每次同步前需要审批人点「Approve」
> - 出了事故，有人背锅；出了事故没人背锅，那才是最大的事故

### 生产环境 Sync Policy 配置

```yaml
# 生产环境 Application
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web-app-prod
  namespace: argocd
spec:
  project: production                           # 使用专门的生产项目
  source:
    repoURL: https://github.com/your-org/k8s-manifests.git
    targetRevision: release-1.2                # 生产固定到 release 分支
    path: overlays/prod
  destination:
    server: https://kubernetes.default.svc
    namespace: web-app-prod
  syncPolicy:
    automated: {}                              # 不开自动同步
    syncOptions:
      - CreateNamespace=true
    managedNamespaceComparators:              # namespace 级比较器
      - HasChanges                             # 有变化才同步
  ignoreDifferences:                           # 生产环境允许手动调整
  - group: apps
    kind: Deployment
    jsonPointers:
    - /spec/replicas
```

## 5.3 同步波次（Sync Wave）

当部署多个有依赖关系的应用时，需要按顺序部署。Argo CD 支持 Sync Wave：

```yaml
# 1. 数据库（第一批）
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: mysql-prod
  annotations:
    argocd.argoproj.io/sync-wave: "0"          # wave 0 最先同步
spec:
  # ...

---
# 2. 缓存（第二批）
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: redis-prod
  annotations:
    argocd.argoproj.io/sync-wave: "1"          # wave 1 第二批
spec:
  # ...

---
# 3. 应用（第三批）
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web-app-prod
  annotations:
    argocd.argoproj.io/sync-wave: "2"          # wave 2 最后同步
spec:
  # ...
```

同步顺序：mysql → redis → web-app，确保依赖正确。

---

# Block 6：多环境管理

## 6.1 方案一：多个 Application（最简单）

每个环境一个 Application CRD：

```yaml
# app-dev.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web-app-dev
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/your-org/k8s-manifests.git
    targetRevision: main
    path: overlays/dev
  destination:
    server: https://kubernetes.default.svc
    namespace: web-app-dev
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

```yaml
# app-staging.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web-app-staging
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/your-org/k8s-manifests.git
    targetRevision: main
    path: overlays/staging
  destination:
    server: https://kubernetes.default.svc
    namespace: web-app-staging
  syncPolicy:
    automated:
      prune: true
```

```yaml
# app-prod.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web-app-prod
  namespace: argocd
spec:
  project: production
  source:
    repoURL: https://github.com/your-org/k8s-manifests.git
    targetRevision: release-1.2                # 生产固定到 release 分支
    path: overlays/prod
  destination:
    server: https://kubernetes.default.svc
    namespace: web-app-prod
  syncPolicy:
    automated: {}                              # 不开自动同步
```

部署：

```bash
kubectl apply -f app-dev.yaml
kubectl apply -f app-staging.yaml
kubectl apply -f app-prod.yaml
```

**优点**：简单直接，易于理解
**缺点**：10 个应用 × 3 个环境 = 30 个 YAML 文件，难管理

## 6.2 方案二：App of Apps 模式（推荐）

核心思想：**用一个「根 Application」来管理所有子 Application。**

### Git 仓库结构

```
k8s-manifests/
├── argocd/
│   ├── root-app.yaml              # 根 Application
│   └── apps/                      # 子 Application 目录
│       ├── web-app-dev.yaml
│       ├── web-app-staging.yaml
│       ├── web-app-prod.yaml
│       ├── api-service-dev.yaml
│       └── api-service-prod.yaml
├── base/
│   └── ...
└── overlays/
    └── ...
```

### 根 Application

```yaml
# argocd/root-app.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: root-app
  namespace: argocd
  annotations:
    argocd.argoproj.io/sync-wave: "-10"     # 最优先同步
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: default
  source:
    repoURL: https://github.com/your-org/k8s-manifests.git
    targetRevision: main
    path: argocd/apps                       # 指向子 Application YAML 所在目录
  destination:
    server: https://kubernetes.default.svc
    namespace: argocd
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
```

### 子 Application 示例

```yaml
# argocd/apps/web-app-dev.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web-app-dev
  namespace: argocd
  annotations:
    argocd.argoproj.io/sync-wave: "0"
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: default
  source:
    repoURL: https://github.com/your-org/k8s-manifests.git
    targetRevision: main
    path: overlays/dev
  destination:
    server: https://kubernetes.default.svc
    namespace: web-app-dev
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
```

### App of Apps 工作流程

```
root-app (自动同步)
  │
  ├── web-app-dev (自动同步)
  ├── web-app-staging (自动同步)
  ├── web-app-prod (手动同步)
  ├── api-service-dev (自动同步)
  └── api-service-prod (手动同步)
```

Argo CD 发现 `argocd/apps/` 目录下的 YAML 都是 Application CRD，就会**自动创建这些子 Application**。

> 💡 **App of Apps 的好处**：
> - 新增应用？往 `argocd/apps/` 目录加一个 YAML 文件，push 到 Git，Argo CD 自动创建
> - 不需要 `kubectl apply` 每个子 Application
> - 统一管理所有应用的 Application 定义

## 6.3 方案三：ApplicationSet（高级）

Argo CD 2.3+ 引入的 ApplicationSet，用**模板 + 生成器**自动创建 Application。

### Git 目录生成器

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: web-app-envs
spec:
  generators:
    - git:
        repoURL: https://github.com/your-org/k8s-manifests.git
        revision: main
        directories:
          - path: overlays/*                # 自动发现 overlays 下的所有目录
  template:
    metadata:
      name: web-app-{{path.basename}}       # {{path.basename}} 会被替换为 dev/staging/prod
    spec:
      project: default
      source:
        repoURL: https://github.com/your-org/k8s-manifests.git
        targetRevision: main
        path: overlays/{{path.basename}}
      destination:
        server: https://kubernetes.default.svc
        namespace: web-app-{{path.basename}}
      syncPolicy:
        automated:
          prune: true
          selfHeal: true
        syncOptions:
          - CreateNamespace=true
```

Git 里新增一个 `overlays/staging/` 目录？ApplicationSet 自动生成对应的 Application。**连 YAML 都不用写了。**

### 列表生成器

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: multi-cluster-apps
spec:
  generators:
    - list:
        elements:
          - cluster: prod-cluster
            url: https://prod-k8s-api.company.com
            env: production
          - cluster: staging-cluster
            url: https://staging-k8s-api.company.com
            env: staging
          - cluster: dev-cluster
            url: https://dev-k8s-api.company.com
            env: development
  template:
    metadata:
      name: web-app-{{env}}
    spec:
      project: default
      source:
        repoURL: https://github.com/your-org/k8s-manifests.git
        targetRevision: main
        path: overlays/{{env}}
      destination:
        server: '{{url}}'
        namespace: web-app
      syncPolicy:
        automated:
          prune: true
          selfHeal: true
```

### Cluster 生成器（推荐用于多集群）

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: cluster-wide-apps
spec:
  generators:
    - clusters: {}                            # 自动发现 Argo CD 管理的所有集群
  template:
    metadata:
      name: web-app-{{name}}
    spec:
      project: default
      source:
        repoURL: https://github.com/your-org/k8s-manifests.git
        targetRevision: main
        path: overlays/{{name}}               # 假设每个集群有对应的 overlay
      destination:
        server: '{{server}}'                  # 自动使用集群的 server URL
        namespace: web-app
```

> 💡 **三种方案对比**：
> - **方案一（多个 Application）**：应用少（< 5 个），环境简单
> - **方案二（App of Apps）**：中等规模（5-20 个应用），需要灵活控制每个环境
> - **方案三（ApplicationSet）**：大规模（> 20 个应用）或多集群，自动化程度高

---

# Block 7：Argo CD + Helm + Kustomize 组合

## 7.1 Argo CD 的模板渲染能力

Argo CD 的 Repo Server 是一个通用的模板渲染引擎：

| 源类型 | 检测方式 | 渲染引擎 |
|--------|---------|----------|
| **Kustomize** | 目录包含 `kustomization.yaml` | Kustomize |
| **Helm Chart** | 指定 `chart` 字段或目录包含 `Chart.yaml` | Helm |
| **纯 YAML 目录** | 目录包含 YAML 文件但没有特殊标记 | 直接聚合 |
| **Jsonnet** | 文件扩展名 `.jsonnet` | Jsonnet |
| **插件自定义** | 配置 `plugin` | 自定义插件 |

## 7.2 Kustomize 源配置

```yaml
source:
  repoURL: https://github.com/your-org/k8s-manifests.git
  targetRevision: main
  path: overlays/dev                    # Kustomize overlay 目录
```

Argo CD 自动检测到 `kustomization.yaml`，用 Kustomize 渲染。

**目录结构示例**：
```
k8s-manifests/
├── base/
│   ├── deployment.yaml
│   ├── service.yaml
│   └── kustomization.yaml
└── overlays/
    └── dev/
        ├── kustomization.yaml
        └── patches/
            └── deployment-replicas.yaml
```

## 7.3 Helm Chart 源配置

### 方式一：Helm 仓库

```yaml
source:
  repoURL: https://charts.bitnami.com/bitnami      # Helm 仓库地址
  chart: nginx                                     # Chart 名称
  targetRevision: "15.0.0"                          # Chart 版本
  helm:
    releaseName: my-nginx                           # Helm Release 名称
    valueFiles:
      - values-dev.yaml                            # values 文件
    values: |
      replicaCount: 3                               # 内联 values
      service:
        type: ClusterIP
      image:
        tag: 1.25
```

### 方式二：Git 仓库中的 Chart

```yaml
source:
  repoURL: https://github.com/your-org/helm-charts.git
  targetRevision: main
  path: charts/my-app                              # Helm Chart 所在目录
  helm:
    releaseName: my-app
    values: |
      image:
        tag: v1.2.0
      resources:
        requests:
          cpu: 100m
          memory: 128Mi
```

### Helm Values 文件

```yaml
# values-dev.yaml
replicaCount: 1
image:
  tag: dev-latest
resources:
  requests:
    cpu: 50m
    memory: 64Mi
```

```yaml
# values-prod.yaml
replicaCount: 3
image:
  tag: "1.2.3"
resources:
  requests:
    cpu: 200m
    memory: 256Mi
```

## 7.4 Kustomize + Helm 混合使用

你可以用 Kustomize 引用 Helm Chart：

```yaml
# overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: web-app-prod
resources:
- ../../base

# 引用 Helm Chart（需要 kustomize helm 插件）
- helm-chart:

```

或者直接在 Argo CD Application 中配置：

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: postgres-prod
  namespace: argocd
spec:
  project: production
  source:
    repoURL: https://charts.bitnami.com/bitnami
    chart: postgresql
    targetRevision: "12.0.0"
    helm:
      releaseName: postgres-prod
      values: |
        global:
          postgresql:
            auth:
              existingSecret: postgres-credentials
        primary:
          persistence:
            enabled: true
            size: 100Gi
            storageClass: fast-ssd
  destination:
    server: https://kubernetes.default.svc
    namespace: database
  syncPolicy:
    automated:
      prune: true
```

## 7.5 模板渲染工作流

```
┌──────────────────────────────────────────────────────┐
│                    Git 仓库                           │
│                                                       │
│  ┌────────────────┐  ┌─────────────────────────┐    │
│  │ Helm Chart     │  │ Kustomize Overlays       │    │
│  │ (模板+默认值)   │  │ (环境差异: dev/prod)     │    │
│  └────────┬───────┘  └──────────┬──────────────┘    │
│           │                      │                   │
│  ┌────────┴──────────────────────┴──────────────┐   │
│  │          Application CRD                   │   │
│  │  source.chart = nginx                       │   │
│  │  source.path = overlays/prod                │   │
│  └──────────────────────────────────────────────┘   │
└───────────────────┬──────────────────────────────────┘
                    │ Git push
                    ▼
┌──────────────────────────────────────────────────────┐
│              Argo CD Repo Server                       │
│                                                       │
│  1. Clone Git 仓库                                   │
│  2. 检测 source 类型                                  │
│  3. 调用对应渲染引擎                                  │
│     ├─> Helm: helm template ...                      │
│     └─> Kustomize: kustomize build ...               │
│  4. 输出标准 K8s YAML                                │
│  5. 缓存到 Redis                                     │
└───────────────────┬──────────────────────────────────┘
                    │ 渲染后的 YAML
                    ▼
┌──────────────────────────────────────────────────────┐
│           Application Controller                      │
│                                                       │
│  1. 获取渲染后的 manifests                            │
│  2. 对比 Git 期望状态 vs K8s 当前状态                │
│  3. 执行同步（kubernetes apply）                      │
│  4. 监控健康状态                                      │
└──────────────────────────────────────────────────────┘
```

---

# Block 8：常见踩坑与解决方案

## 坑 1：Git 仓库里的 YAML 必须是标准 K8s 资源

### 现象

Argo CD 报错：`invalid manifests: no matches for kind`

### 原因

Argo CD 的 Repo Server 只认标准的 Kubernetes YAML。如果你在 `base/` 目录里放了 Kustomize 特有的字段（比如 `$patch`），Argo CD 可能渲染失败。

### 解决方案

```bash
# ✅ 正确：Argo CD 指向 overlays 目录，Kustomize 处理 base + overlay
source:
  path: overlays/dev

# ❌ 错误：直接指向 base 目录，里面可能有 Kustomize 特有字段
source:
  path: base
```

确保你指向的目录最终能渲染出标准的 K8s YAML：

```bash
# 本地验证
kustomize build overlays/dev
```

## 坑 2：Sync 是 delete + create，不是 in-place update

### 现象

Deployment 更新时，Pod 全部重建，导致短暂服务中断。

### 原因

Argo CD 默认的同步方式是**先删旧资源，再创建新资源**（不是原地更新）。

### 解决方案

**对于无状态服务（Deployment + Service）**：
- 问题不大，K8s 会滚动更新

**对于有状态服务（StatefulSet）**：
- 删除 Pod 会丢失临时数据（PVC 不会删，但 Pod 内临时文件会丢）

**对于 PVC**：
- 如果 Git 里的 PVC 规格变了（比如 size 从 10Gi 改成 20Gi），K8s 不允许 in-place 修改 PVC size（部分 StorageClass 支持），Argo CD 会删旧 PVC 创建新的——**数据全没了**

```bash
# 解决方案一：用 ServerSideApply
syncOptions:
  - ServerSideApply=true

# 解决方案二：用 Replace 而不是 Delete+Create
syncOptions:
  - Replace=true

# 解决方案三：忽略 PVC 的变化
ignoreDifferences:
- group: ""
  kind: PersistentVolumeClaim
  jsonPointers:
  - /spec/resources
```

> ⚠️ **有状态服务（数据库、消息队列）尽量不要让 Argo CD 管理 PVC。** 把 PVC 放在 Git 仓库外，手动管理或用专门的 Operator 管理。

## 坑 3：selfHeal 和手动修改会「打架」

### 现象

你手动 `kubectl edit` 改了集群里的资源，过几分钟发现又被改回来了。

### 原因

开了 `selfHeal: true` 之后，Argo CD 会在下一次轮询（3 分钟内）检测到差异，自动「修复」。

### 解决方案

**紧急修复场景**：先暂停自动同步

```bash
# 方式一：CLI 暂停
argocd app pause web-app-dev

# 方式二：临时关闭 selfHeal
kubectl patch app web-app-dev -n argocd --type merge \
  -p '{"spec":{"syncPolicy":{"automated":{"selfHeal":false}}}}'

# 修复完再打开
argocd app resume web-app-dev
kubectl patch app web-app-dev -n argocd --type merge \
  -p '{"spec":{"syncPolicy":{"automated":{"selfHeal":true}}}}'
```

**生产环境建议**：

```yaml
# 生产环境不开 selfHeal，允许临时手动调整
syncPolicy:
  automated:
    prune: true                               # 保留 prune
    selfHeal: false                           # 关闭 selfHeal
```

## 坑 4：Git 仓库权限问题

### 现象

Argo CD 报错：`cannot clone repository: authentication failed`

### 原因

Argo CD 的 Repo Server 需要能 clone 你的 Git 仓库。

### 解决方案

| 问题 | 解决方案 |
|------|----------|
| 私有仓库 clone 失败 | 在 Argo CD UI 的 Settings → Repositories 里配置 SSH Key 或 HTTPS Token |
| Deploy Key 没权限 | 给 Deploy Key 添加仓库的 Read 权限 |
| 子模块（submodule）拉取失败 | 确保 submodule 的仓库也有访问权限，Repo Server 会递归 clone |
| SSH 密钥过期 | 重新生成并更新 Repository 配置 |

## 坑 5：多集群部署时证书信任问题

### 现象

添加远程集群时报错：`x509: certificate signed by unknown authority`

### 原因

Argo CD 不信任目标集群的自签名证书。

### 解决方案

```bash
# 方式一：跳过证书验证（测试环境）
argocd cluster add prod-cluster --insecure

# 方式二：手动添加证书（生产环境）
# 获取目标集群的 CA 证书
kubectl config view --raw --minify --flatten -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' | base64 -d > ca.crt

# 添加集群时指定 CA 证书
argocd cluster add prod-cluster --certificate-authority-data=$(cat ca.crt | base64)
```

## 坑 6：Application 一直处于 Progressing 状态

### 现象

Application 状态一直是 `Progressing`，从未变成 `Synced`。

### 原因

可能是健康检查超时，或者资源真的不健康。

### 解决方案

```bash
# 查看 Application 事件
argocd app get web-app-dev --output json | jq '.status.operationState'

# 查看同步日志
argocd app logs web-app-dev --tail 100

# 手动触发同步并查看实时日志
argocd app sync web-app-dev --timeout 300 --log-level debug
```

常见原因：
- Deployment 没有 readiness 配置
- Service 没有 selector
- Ingress 没有有效的 ingress controller

## 坑 7：Argo CD 本身的高可用配置

### 现象

Argo CD 所在的节点宕机，所有部署都停了。

### 原因

Argo CD 默认是单实例部署，没有高可用。

### 解决方案

生产环境需要高可用部署：

```yaml
# argocd-ha.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
data:
  # 启用高可用
  controller.replicas: "3"
  # Redis 配置（需要外部 Redis）
  redis: |
    host: redis-service
    port: 6379
    databases:
      cache: 0
      session: 1
---

apiVersion: apps/v1
kind: Deployment
metadata:
  name: argocd-application-controller
spec:
  replicas: 3                                    # 3 副本
  template:
    spec:
      affinity:
        podAntiAffinity:                         # Pod 反亲和，分散到不同节点
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 100
            podAffinityTerm:
              labelSelector:
                matchLabels:
                  app.kubernetes.io/name: argocd-application-controller
              topologyKey: kubernetes.io/hostname
```

---

# 最佳实践清单

| # | 实践 | 级别 | 说明 |
|---|------|------|------|
| 1 | Git 仓库是唯一真相源 | ⭐⭐⭐ | 永远不要手动 kubectl apply，所有变更都通过 Git |
| 2 | 开发环境自动同步，生产环境手动同步 | ⭐⭐⭐ | 生产需要人工确认，避免误部署 |
| 3 | 启用 RBAC + SSO | ⭐⭐⭐ | 严格控制谁可以部署 |
| 4 | Git 仓库分支保护 | ⭐⭐⭐ | 禁止直接 push 到 main，必须走 PR |
| 5 | 使用 App of Apps 或 ApplicationSet | ⭐⭐ | 统一管理多应用 |
| 6 | 有状态服务（数据库）不用 Argo CD 管理 PVC | ⭐⭐ | 避免数据丢失 |
| 7 | 使用 ServerSideApply 解决冲突 | ⭐⭐ | 特别是 CRD 场景 |
| 8 | 配置健康检查 | ⭐⭐ | 自定义资源需要配置健康检查 |
| 9 | 启用 Git Webhook 实现即时同步 | ⭐ | 不想等 3 分钟轮询 |
| 10 | Argo CD 本身高可用部署 | ⭐ | 生产环境必备 |

---

# 核心知识点回顾

## Argo CD vs 传统部署

```
┌─────────────────────────────────────────────────────────────┐
│                    没有 Argo CD                             │
│                                                             │
│  开发 → Git → CI → 人工 kubectl apply → 人工验证            │
│                    ↑               ↑                        │
│                  容易忘           容易错                    │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│                    有了 Argo CD                             │
│                                                             │
│  开发 → Git push → Argo CD 自动同步 → 自动验证               │
│                        ↑                ↑                   │
│                    Git 即部署      UI 可视化                 │
└─────────────────────────────────────────────────────────────┘
```

## Argo CD 核心组件

| 组件 | 职责 |
|------|------|
| **Application Controller** | 监听 Git 变化，对比状态，执行同步 |
| **Repo Server** | 克隆 Git，渲染模板（Helm/Kustomize） |
| **API Server** | 提供 API + UI + 认证 |
| **UI** | 可视化界面 |

## Sync Policy 选择

| 环境 | prune | selfHeal | 说明 |
|------|-------|----------|------|
| **开发** | ✅ | ✅ | 全自动，方便开发 |
| **测试** | ✅ | ❌ | 自动部署，允许手动调试 |
| **生产** | ❌ | ❌ | 完全手动，需要审批 |

## 多环境管理方案

| 方案 | 适用规模 | 复杂度 |
|------|---------|--------|
| **多个 Application** | < 5 个应用 | 低 |
| **App of Apps** | 5-20 个应用 | 中 |
| **ApplicationSet** | > 20 个应用或多集群 | 高 |

## 记忆口诀

> **GitOps 三支柱，声明式、版本化、自动拉。**
> **Argo CD 四组件，Controller、Repo、API、UI 夸。**
> **开发开自动，生产需审批，Prune 要谨慎，SelfHeal 看场景。**
> **Kustomize 配 Helm，模板渲染它一家。**
> **多环境三方案，规模增长逐步加。**

---

# 下篇预告

GitOps 部署搞定了，但还有一个关键问题——**镜像从哪来？**

现在的流程是：
1. 开发写代码
2. CI 构建镜像，推送到镜像仓库
3. CI 更新 Git 中的 image tag
4. Argo CD 检测到变化，自动部署

但问题来了：
- CI 怎么知道要更新哪个 YAML 文件的 image tag？
- 多个应用共享同一个基础镜像（比如 nginx:alpine），基础镜像更新了，所有应用都要重新构建？
- 镜像 tag 怎么管理？用 `latest`？用 commit SHA？用语义化版本？

这就引出了下一篇的主题——**镜像全流程管理**。

下一篇，我们深入聊聊：
- CI/CD 完整工作流：从代码提交到应用上线
- 镜像 Tag 策略：latest vs semantic vs immutable
- 镜像扫描与安全：Trivy、Grype 等工具
- 镜像更新自动化：Kepler、Renovate 等方案

敬请期待！

---

*📚 本系列所有文章代码示例均可在 GitHub 仓库找到：[k8s-learning](https://github.com/example/k8s-learning)*

*💬 有疑问？欢迎在评论区讨论！*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

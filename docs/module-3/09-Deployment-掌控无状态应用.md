# 从零开始学 Kubernetes · 核心资源篇（九）

# Deployment：掌控无状态应用

> **系列导读**：这是「从零开始学 Kubernetes」核心资源篇的第一篇文章（系列第九篇）。在之前的篇章中，我们逐步搭建了 K8s 的知识体系——**第 5 篇**深入剖析了 Pod 这个最小调度单元的生命周期；**第 6 篇**理解了声明式 API 的设计哲学，学会了"告诉 K8s 你想要什么，而不是怎么做"；**第 7 篇**探索了调度器如何将 Pod 放到合适的节点上；**第 8 篇**则揭开了 K8s 网络模型的面纱，理解了 Pod 间通信的机制。
>
> 现在，是时候进入 K8s 最核心的资源对象之一了。本文聚焦 **Deployment**——它是最常用的工作负载控制器，也是你在生产环境中打交道最多的资源。理解 Deployment，就理解了 K8s 如何让无状态应用的部署、更新和回滚变得优雅而可靠。

---

## 一、开场：为什么需要 Deployment

### 1.1 一个生活化的比喻

想象你经营一家连锁奶茶店，每家分店就是一个 Pod。现在你要从"经典珍珠奶茶"升级到"黑糖珍珠奶茶"——新配方更好喝，但你不能关门升级，顾客还在排队呢。

最蠢的做法：**关掉所有店，全部换配方，再重新开业**。这期间顾客全部流失。

稍微好点的做法：**一家一家升级**。先升级 1 号店，观察一天没问题再升级 2 号店……但这需要你手动一家家盯，累死人。

最好的做法：**有个店长自动帮你管**——他会按策略自动滚动升级，出了问题自动回滚到旧配方，你想扩店他帮你开新店，某家店突然倒闭他立刻补开一家。

这个"店长"，就是 Deployment。

### 1.2 技术视角：手动管理 Pod 的痛点

没有 Deployment 之前，你可能会这样做：

```yaml
# 直接创建 3 个 Pod——千万别在生产环境这么干！
apiVersion: v1
kind: Pod
metadata:
  name: my-app-1
spec:
  containers:
  - name: app
    image: my-app:v1
---
apiVersion: v1
kind: Pod
metadata:
  name: my-app-2
spec:
  containers:
  - name: app
    image: my-app:v1
---
apiVersion: v1
kind: Pod
metadata:
  name: my-app-3
spec:
  containers:
  - name: app
    image: my-app:v1
```

痛点一目了然：

| 问题 | 描述 |
|------|------|
| **无自愈能力** | Pod 挂了不会自动重建，节点宕机后 Pod 丢失 |
| **更新困难** | 要更新镜像版本？手动删掉旧 Pod 再创建新的 |
| **无法回滚** | 新版本有 bug？你甚至不记得旧版本是什么 |
| **扩缩容手动** | 流量暴增？手动创建更多 Pod YAML 文件 |
| **无滚动更新** | 更新时要么全停要么手动一个个操作 |

ReplicaSet 解决了"自愈"和"副本数"的问题，但更新和回滚仍然不够优雅。**Deployment 在 ReplicaSet 之上加了一层声明式的版本管理**，这就是它的核心价值。

### 1.3 三者的层级关系

```
┌─────────────────────────────────────────┐
│              Deployment                  │
│  (声明式版本管理 + 滚动更新 + 回滚)       │
│                 │                        │
│                 │ 管理                    │
│                 ▼                        │
│         ┌───────────────┐                │
│         │ ReplicaSet    │                │
│         │  (副本数控制   │                │
│         │   + 自愈)     │                │
│         │      │        │                │
│         │      │ 创建    │                │
│         │      ▼        │                │
│         │   ┌─────┐     │                │
│         │   │ Pod │     │                │
│         │   └─────┘     │                │
│         └───────────────┘                │
└─────────────────────────────────────────┘
```

> 💡 **核心记忆**：Deployment 管 ReplicaSet，ReplicaSet 管 Pod。你不直接操作 ReplicaSet，Deployment 帮你搞定一切。

---

## 二、Deployment 基础：定义与核心字段

### 2.1 最小可用的 Deployment

```yaml
apiVersion: apps/v1          # API 版本，Deployment 属于 apps 组
kind: Deployment             # 资源类型
metadata:
  name: nginx-deployment     # Deployment 名称
  labels:
    app: nginx               # Deployment 自身的标签
spec:
  replicas: 3                # 期望副本数
  selector:                  # 标签选择器——Deployment 靠这个找到自己管理的 Pod
    matchLabels:
      app: nginx             # 必须匹配 template 中的 labels
  template:                  # Pod 模板——下面就是 Pod 的定义
    metadata:
      labels:
        app: nginx           # ⚠️ 必须包含 selector 中的标签
    spec:
      containers:
      - name: nginx
        image: nginx:1.25    # 容器镜像
        ports:
        - containerPort: 80
```

⚠️ **坑点**：`selector.matchLabels` 必须和 `template.metadata.labels` 匹配，否则 Deployment 创建失败。这是新手最容易踩的坑。

### 2.2 核心字段详解

```yaml
spec:
  # ── 副本数 ──
  replicas: 3                        # 期望 Pod 副本数，默认 1

  # ── 选择器 ──
  selector:
    matchLabels:                     # 精确匹配标签
      app: nginx
    matchExpressions:                # 更灵活的表达式匹配（可选）
    - key: version
      operator: In
      values: ["v1", "v2"]

  # ── 更新策略 ──
  strategy:
    type: RollingUpdate              # RollingUpdate 或 Recreate
    rollingUpdate:
      maxSurge: 25%                  # 滚动更新时最多多创建的 Pod 数
      maxUnavailable: 25%            # 滚动更新时最多不可用的 Pod 数

  # ── 修订历史 ──
  revisionHistoryLimit: 10           # 保留的历史 ReplicaSet 数量，默认 10

  # ── 进度超时 ──
  progressDeadlineSeconds: 600       # 超过此时间未完成更新则报告失败

  # ── 最小就绪时间 ──
  minReadySeconds: 0                 # Pod 就绪后至少等多久才认为可用
```

### 2.3 查看 Deployment 状态

```bash
# 创建 Deployment
kubectl apply -f nginx-deployment.yaml

# 查看 Deployment 列表
kubectl get deployments

# 输出示例：
# NAME               READY   UP-TO-DATE   AVAILABLE   AGE
# nginx-deployment   3/3     3            3           30s

# 查看详细信息
kubectl describe deployment nginx-deployment

# 查看 Deployment 管理的 ReplicaSet
kubectl get replicasets -l app=nginx

# 查看最终创建的 Pod
kubectl get pods -l app=nginx
```

**输出字段含义**：

| 字段 | 含义 |
|------|------|
| READY | `已就绪/期望` 副本数 |
| UP-TO-DATE | 已更新到最新模板的 Pod 数 |
| AVAILABLE | 可用的 Pod 数 |
| AGE | 创建时长 |

---

## 三、滚动更新（RollingUpdate）：最核心的能力

### 3.1 什么是滚动更新

滚动更新是 Deployment 最核心的能力。当你修改 Pod 模板（比如更新镜像版本）时，Deployment 不会一次性替换所有 Pod，而是**逐步替换**——先创建新 Pod，等新 Pod 就绪后，再销毁旧 Pod。

```
滚动更新过程示意（replicas=4, maxSurge=1, maxUnavailable=0）：

初始状态：
  ┌────┐ ┌────┐ ┌────┐ ┌────┐
  │ v1 │ │ v1 │ │ v1 │ │ v1 │     4 个 v1 Pod
  └────┘ └────┘ └────┘ └────┘

步骤 1：创建 1 个新 Pod（v2），总数变为 5
  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐
  │ v1 │ │ v1 │ │ v1 │ │ v1 │ │ v2 │     v2 启动中...
  └────┘ └────┘ └────┘ └────┘ └────┘

步骤 2：v2 就绪，删除 1 个 v1 Pod，总数回到 4
  ┌────┐ ┌────┐ ┌────┐ ┌────┐
  │ v1 │ │ v1 │ │ v1 │ │ v2 │     3 个 v1 + 1 个 v2
  └────┘ └────┘ └────┘ └────┘

步骤 3-8：重复上述过程...

最终状态：
  ┌────┐ ┌────┐ ┌────┐ ┌────┐
  │ v2 │ │ v2 │ │ v2 │ │ v2 │     全部更新完成
  └────┘ └────┘ └────┘ └────┘
```

### 3.2 触发滚动更新

**只有修改 Pod 模板（spec.template）才会触发滚动更新**。以下修改会触发：

```bash
# 方式 1：修改 YAML 后重新 apply
kubectl apply -f nginx-deployment.yaml

# 方式 2：直接设置镜像
kubectl set image deployment/nginx-deployment nginx=nginx:1.26

# 方式 3：编辑 Deployment
kubectl edit deployment nginx-deployment
```

以下修改 **不会** 触发滚动更新：
- 修改 `replicas`（只是扩缩容）
- 修改 `selector`（实际上也不建议修改）
- 修改 Deployment 自身的 labels/annotations

### 3.3 观察滚动更新过程

```bash
# 实时观察更新状态
kubectl rollout status deployment/nginx-deployment

# 输出：
# Waiting for deployment "nginx-deployment" rollout to finish: 1 out of 3 new replicas have been updated...
# Waiting for deployment "nginx-deployment" rollout to finish: 1 out of 3 new replicas have been updated...
# Waiting for deployment "nginx-deployment" rollout to finish: 1 old replicas are pending termination...
# deployment "nginx-deployment" successfully rolled out
```

```bash
# 查看 ReplicaSet 变化——新旧版本并存
kubectl get replicasets -l app=nginx

# NAME                          DESIRED   CURRENT   READY   AGE
# nginx-deployment-7fb96c4d6b   3         3         3       10s   ← 新 RS（v2）
# nginx-deployment-6b874d65f9   0         0         0       5m    ← 旧 RS（v1，缩容到 0）
```

> 💡 **关键洞察**：Deployment 不是直接修改 Pod，而是**创建新的 ReplicaSet、缩容旧的 ReplicaSet**。每次更新都产生一个新的 ReplicaSet，这就是版本管理的基础。

### 3.4 maxSurge 和 maxUnavailable 详解

这两个参数精确控制滚动更新的节奏：

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 25%          # 可以超出期望副本数的最大值
    maxUnavailable: 25%    # 可以不可用的最大 Pod 数
```

| 参数 | 含义 | 默认值 | 取值 |
|------|------|--------|------|
| maxSurge | 更新过程中，允许超出 replicas 的最大 Pod 数 | 25% | 整数或百分比 |
| maxUnavailable | 更新过程中，允许不可用的最大 Pod 数 | 25% | 整数或百分比 |

**以 replicas=4 为例的各种组合**：

```
场景 A：maxSurge=1, maxUnavailable=0（最稳妥）
  • 最多 5 个 Pod（4+1），至少 4 个可用
  • 先扩再缩，零停机
  • 缺点：需要额外资源

场景 B：maxSurge=0, maxUnavailable=1（最省资源）
  • 最多 4 个 Pod，最少 3 个可用
  • 先缩再扩，不占额外资源
  • 缺点：短暂少一个 Pod 的处理能力

场景 C：maxSurge=2, maxUnavailable=2（最快）
  • 最多 6 个 Pod，最少 2 个可用
  • 2 个 2 个地替换，速度翻倍
  • 缺点：资源消耗大 + 风险高
```

> ⚠️ **坑点**：`maxSurge=0` 且 `maxUnavailable=0` 是非法配置。至少要有一个大于 0。

---

## 四、回滚机制：出错时的救命稻草

### 4.1 为什么需要回滚

凌晨 3 点，你发布了新版本，然后监控疯狂报警——新版本有严重 bug。这时候你需要**快速回退到上一个稳定版本**。

如果没有 Deployment，你只能翻 git 历史找旧镜像标签，手动改 YAML，重新部署。有了 Deployment，一条命令搞定。

### 4.2 查看更新历史

```bash
# 查看 rollout 历史
kubectl rollout history deployment/nginx-deployment

# 输出：
# REVISION  CHANGE-CAUSE
# 1         kubectl apply --filename=nginx-deployment.yaml --record=true
# 2         kubectl set image deployment/nginx-deployment nginx=nginx:1.26
# 3         kubectl set image deployment/nginx-deployment nginx=nginx:broken
```

> 💡 **CHANGE-CAUSE** 的来源：使用 `--record` 标志（已废弃，不推荐）或在 annotations 中手动记录。

**推荐做法——用 annotation 记录变更原因**：

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx-deployment
  annotations:
    kubernetes.io/change-cause: "升级到 nginx:1.26 以修复安全漏洞 CVE-2024-xxxx"
```

或者通过命令行：

```bash
kubectl annotate deployment/nginx-deployment \
  kubernetes.io/change-cause="升级到 nginx:1.26 以修复安全漏洞"
```

### 4.3 查看特定版本的详情

```bash
kubectl rollout history deployment/nginx-deployment --revision=2
```

### 4.4 回滚到上一版本

```bash
# 回滚到上一个版本
kubectl rollout undo deployment/nginx-deployment

# 输出：deployment "nginx-deployment" rolled back
```

### 4.5 回滚到指定版本

```bash
# 回滚到特定 revision
kubectl rollout undo deployment/nginx-deployment --to-revision=1
```

### 4.6 回滚的本质

```
回滚前：
  RS-v3 (revision=3)  ← 当前，replicas=3，有问题
  RS-v2 (revision=2)     replicas=0
  RS-v1 (revision=1)     replicas=0

执行 kubectl rollout undo（回滚到 v2）：
  RS-v3              replicas=0  ← 缩容到 0
  RS-v2              replicas=3  ← 扩容到 3

本质：把旧 ReplicaSet 扩回来，把新的缩回去
```

> 💡 **关键理解**：回滚不是"反向更新"，而是**复用之前保留的 ReplicaSet**。这就是为什么 Deployment 要保留旧的 ReplicaSet。

### 4.7 revisionHistoryLimit

```yaml
spec:
  revisionHistoryLimit: 10   # 保留多少个旧 ReplicaSet，默认 10
```

- 设为 `0`：不保留历史，无法回滚（不推荐）
- 设为 `1`：只能回滚到上一个版本
- 设为 `10`：默认值，可以回滚到最近 10 个版本

> ⚠️ **坑点**：`revisionHistoryLimit` 不是保留 revision 编号的数量，而是保留**非当前 ReplicaSet 的数量**。超过限制的旧 ReplicaSet 会被删除，对应的 revision 就无法回滚了。

---

## 五、暂停与恢复：精准控制更新节奏

### 5.1 使用场景

你想修改 Deployment 的多个字段（镜像、资源限制、环境变量等），但不希望每改一次就触发一次滚动更新。这时可以**先暂停，改完所有配置，再恢复**。

### 5.2 操作流程

```bash
# 1. 暂停 Deployment
kubectl rollout pause deployment/nginx-deployment

# 2. 进行多处修改（不会触发更新）
kubectl set image deployment/nginx-deployment nginx=nginx:1.26
kubectl set resources deployment/nginx-deployment \
  -c=nginx --requests=cpu=100m,memory=128Mi --limits=cpu=500m,memory=512Mi

# 3. 确认所有修改完成后，恢复
kubectl rollout resume deployment/nginx-deployment

# 4. 此时才触发一次滚动更新（一次性应用所有变更）
```

### 5.3 暂停状态的行为

```
暂停期间：
  • 修改 Pod 模板不会触发滚动更新
  • 可以多次修改
  • 扩缩容（改 replicas）仍然有效
  • 扩缩容不会"恢复" Deployment，它仍然是暂停状态

恢复后：
  • 所有挂起的变更一次性触发滚动更新
  • 只产生一个新 ReplicaSet（不是每个修改一个）
```

> ⚠️ **坑点**：暂停后千万别忘了恢复！否则后续所有更新都不会生效。可以用 `kubectl rollout status` 检查。

---

## 六、扩缩容：副本数控制

### 6.1 手动扩缩容

```bash
# 方式 1：命令行
kubectl scale deployment/nginx-deployment --replicas=5

# 方式 2：修改 YAML 后 apply
# 方式 3：kubectl edit 直接编辑
```

扩缩容 **不产生新的 ReplicaSet**，只是修改当前 ReplicaSet 的副本数。

### 6.2 HPA 自动扩缩容

Horizontal Pod Autoscaler 根据 CPU/内存使用率或自定义指标自动调整副本数。

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: nginx-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: nginx-deployment
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70    # CPU 使用率超过 70% 就扩容
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80    # 内存使用率超过 80% 就扩容
```

> ⚠️ **坑点**：HPA 需要 Pod 设置了 `resources.requests`，否则无法计算使用率。忘记设置 requests 是 HPA 不工作的最常见原因。

### 6.3 扩缩容 vs 滚动更新

| 操作 | 是否创建新 RS | 触发条件 |
|------|-------------|---------|
| 扩缩容 | ❌ | 修改 `spec.replicas` |
| 滚动更新 | ✅ | 修改 `spec.template` |
| 暂停中扩缩容 | ❌ | 暂停不影响扩缩容 |

---

## 七、Deployment vs ReplicaSet vs Pod：关系梳理

### 7.1 层级关系图

```
kubectl apply -f deployment.yaml

    Deployment (用户创建)
    │
    ├── spec.selector ──→ 匹配 Pod 标签
    ├── spec.replicas ──→ 期望副本数
    ├── spec.strategy ──→ 更新策略
    │
    ├── 管理 ReplicaSet #1 (v1, 自动创建)
    │   ├── Pod-xxxxx (v1)
    │   ├── Pod-xxxxx (v1)
    │   └── Pod-xxxxx (v1)
    │
    ├── 更新后管理 ReplicaSet #2 (v2, 新创建)
    │   ├── Pod-yyyyy (v2)
    │   ├── Pod-yyyyy (v2)
    │   └── Pod-yyyyy (v2)
    │
    └── 保留 ReplicaSet #1 (v1, 缩容到 0，等待回滚)
        (empty)
```

### 7.2 职责对比

| 能力 | Pod | ReplicaSet | Deployment |
|------|-----|------------|------------|
| 运行容器 | ✅ | ✅ | ✅ (间接) |
| 副本数管理 | ❌ | ✅ | ✅ |
| 自愈（Pod 重启） | ❌ | ✅ | ✅ |
| 滚动更新 | ❌ | ❌ | ✅ |
| 回滚 | ❌ | ❌ | ✅ |
| 版本管理 | ❌ | ❌ | ✅ |
| 暂停/恢复更新 | ❌ | ❌ | ✅ |

### 7.3 为什么不直接用 ReplicaSet

ReplicaSet 的 `spec.selector` 一旦创建就**不可变更**（除了通过 Deployment）。这意味着你不能通过修改 ReplicaSet 的 selector 来做版本选择。Deployment 通过创建新 ReplicaSet（带新 selector hash）来规避这个限制。

```
每次更新 Pod 模板时：

Deployment 自动生成新的 pod-template-hash 标签：
  ReplicaSet v1: template-hash=6b874d65f9
  ReplicaSet v2: template-hash=7fb96c4d6b

这确保每个 ReplicaSet 只管理自己版本的 Pod。
```

> 💡 **不要直接操作 Deployment 创建的 ReplicaSet**。它们由 Deployment 管理，手动修改会被 Deployment 控制器覆盖。

---

## 八、高级策略

### 8.1 Recreate 策略

```yaml
spec:
  strategy:
    type: Recreate    # 先杀掉所有旧 Pod，再创建新 Pod
```

**使用场景**：

- 数据库 Schema 迁移（新旧版本不能同时运行）
- 单机应用（同一时刻只能运行一个实例）
- 使用本地存储且不支持并发访问的场景

```
Recreate 更新过程：

初始：┌────┐ ┌────┐ ┌────┐
      │ v1 │ │ v1 │ │ v1 │
      └────┘ └────┘ └────┘

删除全部： 
      （空）

创建全部：
      ┌────┐ ┌────┐ ┌────┐
      │ v2 │ │ v2 │ │ v2 │
      └────┘ └────┘ └────┘

⚠️ 有停机时间！从"删除全部"到"创建全部就绪"之间，服务不可用。
```

### 8.2 RollingUpdate vs Recreate 对比

| 维度 | RollingUpdate | Recreate |
|------|--------------|----------|
| 停机时间 | 零（理论上） | 有 |
| 资源消耗 | 更高（新旧并存） | 正常 |
| 回滚能力 | ✅ | ✅ |
| 适用场景 | Web 服务、API | 数据库迁移、独占资源 |
| 更新速度 | 较慢 | 较快 |

### 8.3 Proportional Scaling（比例缩放）

当滚动更新正在进行时，如果你修改了 `replicas`，Deployment 会**按比例**在新的和旧的 ReplicaSet 之间分配 Pod。

```
滚动更新进行中（3 个 v1 → 3 个 v2）：
  RS-v1: 2 个 Pod（正在缩容）
  RS-v2: 2 个 Pod（正在扩容）
  总共：4 个 Pod

此时将 replicas 改为 9：
  RS-v1 分得：9 × (2/4) = 4.5 → 5 个
  RS-v2 分得：9 × (2/4) = 4.5 → 4 个

然后继续滚动更新，逐步将 RS-v1 缩容到 0，RS-v2 扩容到 9。
```

### 8.4 金丝雀发布（Canary Deployment）

Deployment 本身不直接支持金丝雀发布，但可以通过**创建两个 Deployment** 来实现：

```yaml
# 主 Deployment（稳定版本，承担 90% 流量）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app-stable
spec:
  replicas: 9
  selector:
    matchLabels:
      app: my-app
      track: stable
  template:
    metadata:
      labels:
        app: my-app
        track: stable
    spec:
      containers:
      - name: app
        image: my-app:v1
---
# 金丝雀 Deployment（新版本，承担 10% 流量）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app-canary
spec:
  replicas: 1
  selector:
    matchLabels:
      app: my-app
      track: canary
  template:
    metadata:
      labels:
        app: my-app
        track: canary
    spec:
      containers:
      - name: app
        image: my-app:v2
```

```
                    ┌──────────────┐
                    │   Service    │
                    │ selector:    │
                    │  app: my-app │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
     ┌────────┴──┐   ┌────┴─────┐  ... ×9
     │ Pod (v1)  │   │ Pod (v1) │
     │  stable   │   │  stable  │
     └───────────┘   └──────────┘
              │
     ┌────────┴──┐
     │ Pod (v2)  │  ← 金丝雀，只有 1 个
     │  canary   │
     └───────────┘

流量分配：v1 → 90%，v2 → 10%
```

> 💡 Service 的 selector 只匹配 `app: my-app`，不区分 track，所以流量按 Pod 数量比例分配。

金丝雀观察没问题后，将 canary 的 replicas 扩大到 10，stable 缩小到 0，完成全量发布。

### 8.5 蓝绿部署变体

```bash
# 蓝环境（当前版本）
kubectl apply -f deployment-blue.yaml    # replicas: 10, image: v1

# 绿环境（新版本）——先部署但 Service 不指向它
kubectl apply -f deployment-green.yaml   # replicas: 10, image: v2

# 验证绿环境没问题后，切换 Service
kubectl patch service my-app -p '{"spec":{"selector":{"version":"green"}}}'

# 如果有问题，切回蓝
kubectl patch service my-app -p '{"spec":{"selector":{"version":"blue"}}}'
```

---

## 九、生产最佳实践

### 9.1 资源请求和限制

```yaml
spec:
  template:
    spec:
      containers:
      - name: app
        image: my-app:v1
        resources:
          requests:          # 调度依据，必须设置
            cpu: 100m        # 100 millicores = 0.1 核
            memory: 128Mi
          limits:            # 硬限制，超过会被 OOMKill
            cpu: 500m
            memory: 512Mi
```

> ⚠️ **坑点**：不设 `requests` 的 Pod 会被调度到任意节点，且 HPA 无法工作。生产环境**必须设置**。

### 9.2 健康检查

```yaml
spec:
  template:
    spec:
      containers:
      - name: app
        image: my-app:v1
        # 存活探针——失败则重启容器
        livenessProbe:
          httpGet:
            path: /healthz
            port: 8080
          initialDelaySeconds: 15   # 容器启动后等 15 秒再探测
          periodSeconds: 10         # 每 10 秒探测一次
          failureThreshold: 3       # 连续 3 次失败则重启

        # 就绪探针——失败则从 Service 摘除
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 5
          failureThreshold: 3

        # 启动探针——先于 liveness 执行，保护慢启动应用
        startupProbe:
          httpGet:
            path: /healthz
            port: 8080
          failureThreshold: 30      # 最多等 30 × 10s = 5 分钟
          periodSeconds: 10
```

> 💡 **readinessProbe 与滚动更新的关系**：新 Pod 的 readinessProbe 通过后才会被 Service 转发流量，旧 Pod 才会被删除。如果 readinessProbe 没通过，滚动更新会**卡住**。

### 9.3 PDB（Pod Disruption Budget）

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: nginx-pdb
spec:
  minAvailable: 2         # 或者用 maxUnavailable: 1
  selector:
    matchLabels:
      app: nginx
```

PDB 确保自愿中断（如节点维护、集群缩容）不会同时干掉太多 Pod。

### 9.4 优雅终止

```yaml
spec:
  template:
    spec:
      terminationGracePeriodSeconds: 30   # 给容器 30 秒优雅关闭
      containers:
      - name: app
        lifecycle:
          preStop:
            exec:
              command: ["/bin/sh", "-c", "sleep 5"]  # 等 Service 规则更新
```

> 💡 **为什么需要 preStop sleep**：Pod 被标记为终止后，从 Endpoints 中移除和 iptables 规则更新有延迟。sleep 5 秒确保不再有新流量进来后才真正停止。

### 9.5 更新策略建议

```yaml
spec:
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1          # 小集群用固定值更可控
      maxUnavailable: 0    # 追求零停机
  minReadySeconds: 10      # Pod 就绪后再等 10 秒，防止"假就绪"
  revisionHistoryLimit: 5  # 保留 5 个版本足够回滚
  progressDeadlineSeconds: 300  # 5 分钟未完成更新则报告失败
```

### 9.6 镜像拉取策略

```yaml
spec:
  template:
    spec:
      containers:
      - name: app
        image: my-app:v1
        imagePullPolicy: IfNotPresent  # 本地有就不拉
      imagePullSecrets:                # 私有镜像仓库凭证
      - name: registry-secret
```

> ⚠️ **坑点**：镜像标签不要用 `latest`。`latest` 的 `imagePullPolicy` 默认是 `Always`，每次 Pod 创建都拉取，且无法区分版本。

---

## 十、常见坑点与排障

### 10.1 更新卡住

**症状**：`kubectl rollout status` 一直等待，Deployment 的 READY 数量不增长。

```bash
# 查看 Deployment 事件
kubectl describe deployment nginx-deployment

# 常见原因排查表
```

| 原因 | 排查方法 | 解决方案 |
|------|---------|---------|
| 镜像拉取失败 | `kubectl get pods` 看 ImagePullBackOff | 检查镜像名/标签、imagePullSecrets |
| 资源不足 | `kubectl describe pod <name>` 看 Events | 增加节点或降低 requests |
| readinessProbe 失败 | `kubectl describe pod <name>` 看 Events | 修正探针配置或检查应用日志 |
| PDB 阻止 | `kubectl get pdb` | 调整 PDB 配置 |

```bash
# 紧急：如果卡住想强制重置
kubectl rollout restart deployment/nginx-deployment
```

### 10.2 镜像拉取失败

```bash
# 错误状态：ImagePullBackOff / ErrImagePull
kubectl get pods
# NAME                                READY   STATUS             RESTARTS   AGE
# nginx-deployment-7fb96c4d6b-abcde   0/1     ImagePullBackOff   0          2m

# 查看详情
kubectl describe pod nginx-deployment-7fb96c4d6b-abcde
# Events:
#   Failed to pull image "nginx:1.999": rpc error: code = NotFound
```

**常见原因**：
- 镜像标签拼写错误
- 私有仓库未配置 imagePullSecrets
- 镜像不存在或架构不匹配（如 arm 镜像跑在 amd64 节点）

### 10.3 readinessProbe 导致滚动更新失败

```yaml
# ⚠️ 错误示例：探针太严格
readinessProbe:
  httpGet:
    path: /health
    port: 8080
  initialDelaySeconds: 0    # 容器一启动就探测
  periodSeconds: 1          # 每秒探测
  failureThreshold: 1       # 1 次失败就不就绪
```

新 Pod 启动需要时间（加载配置、连接数据库等），如果 readinessProbe 太严格，新 Pod 永远无法就绪，旧 Pod 永远不会被替换，更新卡死。

**建议**：

```yaml
readinessProbe:
  httpGet:
    path: /health
    port: 8080
  initialDelaySeconds: 10   # 给应用足够的启动时间
  periodSeconds: 5
  failureThreshold: 3       # 允许偶尔失败
  successThreshold: 1       # 成功 1 次就认为就绪
```

### 10.4 标签选择器冲突

```bash
# 错误：两个 Deployment 选了相同的 Pod
# Deployment A: selector matchLabels { app: nginx }
# Deployment B: selector matchLabels { app: nginx }

# 结果：两个 RS 争抢相同的 Pod，行为不可预测
```

> ⚠️ 确保每个 Deployment 的 selector 能**唯一**选中自己的 Pod。建议加上 `version` 或 `release` 标签。

### 10.5 rollback 超出历史限制

```bash
kubectl rollout undo deployment/nginx-deployment --to-revision=1
# Error: revision 1 not found

# 原因：revisionHistoryLimit 太小或设为 0
kubectl get deployment nginx-deployment -o jsonpath='{.spec.revisionHistoryLimit}'
```

### 10.6 排障命令速查

```bash
# 查看 Deployment 状态
kubectl rollout status deployment/<name>

# 查看更新历史
kubectl rollout history deployment/<name>

# 查看事件
kubectl describe deployment/<name>

# 查看 ReplicaSet 状态
kubectl get rs -l app=<label>

# 查看 Pod 状态和事件
kubectl describe pod <pod-name>

# 查看 Pod 日志
kubectl logs <pod-name> --previous   # 查看上次崩溃的日志

# 查看 Deployment 详细配置
kubectl get deployment <name> -o yaml

# 强制重启所有 Pod
kubectl rollout restart deployment/<name>
```

---

## 总结

Deployment 是 K8s 中最常用的工作负载资源，它通过管理 ReplicaSet 来实现：

| 能力 | 关键命令/配置 |
|------|-------------|
| 声明式管理 | `kubectl apply -f deployment.yaml` |
| 滚动更新 | 修改 `spec.template`，自动触发 |
| 回滚 | `kubectl rollout undo` |
| 暂停/恢复 | `kubectl rollout pause/resume` |
| 扩缩容 | `kubectl scale` / HPA |
| 版本管理 | `revisionHistoryLimit` + `rollout history` |

**核心记忆口诀**：

> Deployment 管 ReplicaSet，ReplicaSet 管 Pod。
> 改模板触发更新，改副本只扩缩。
> 出了问题能回滚，暂停改完再恢复。

---

**下一篇预告**：我们将深入探讨 **StatefulSet**——当你需要管理有状态应用（数据库、消息队列）时，Deployment 就不够用了。StatefulSet 如何保证 Pod 的稳定标识和有序部署？我们下篇见。

---

*本文是「从零开始学 Kubernetes」核心资源篇系列文章的一部分。如有疑问或建议，欢迎交流讨论。*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

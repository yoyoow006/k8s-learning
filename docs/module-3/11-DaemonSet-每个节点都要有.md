# 从零开始学 Kubernetes（十一）：DaemonSet——每个节点都要有的「物业巡逻员」

> 前情回顾：上一篇我们聊了 **StatefulSet**，搞定了有状态应用这个硬骨头——MySQL 主从、ZooKeeper 集群这些需要稳定网络标识和持久化存储的服务，StatefulSet 都能优雅地管理。现在我们把目光转向另一个场景：**有些服务，不是要跑一个副本或 N 个副本，而是要在每一个节点上都跑一个**。

这就引出了今天的主角——**DaemonSet**。

---

## 为什么要学 DaemonSet？

想象一下，你管理着一栋 30 层的大楼。有些员工是项目组的，派到哪层楼办公由 HR（Scheduler）说了就行；有些员工是物业巡逻员，**每层楼必须有一个**，不然那层楼的安全就没人管。

- **Deployment** 管的是「项目组员工」——我要 5 个副本，你帮我调度到合适的节点就行；
- **StatefulSet** 管的是「核心骨干」——我要 3 个有固定工号的员工，给他们配专属办公室（PVC）；
- **DaemonSet** 管的是「物业巡逻员」——**有几层楼就派几个人，每层一个，缺一不可**。

这就是 DaemonSet 的核心逻辑：**确保集群中每个（或特定）节点上都运行一个 Pod 副本**。节点加入集群时，自动给它安排一个；节点移除时，对应的 Pod 自动回收。省心、自动化、不遗漏。

---

# Block 1：DaemonSet 是什么？解决什么问题？

## 1.1 定义与核心特征

DaemonSet 是 Kubernetes 中的一种工作负载控制器（Workload Controller），它的核心职责就一句话：

> **确保每个符合条件的 Node 上都运行且仅运行一个 Pod 副本。**

拆开来看，它有几个关键特征：

| 特征 | 说明 |
|------|------|
| **节点级部署** | 每个 Node 一个 Pod，不多不少 |
| **自动响应节点变化** | 新节点加入自动部署，节点移除自动清理 |
| **跳过默认调度器** | DaemonSet Controller 直接绑定节点，不经 Scheduler |
| **不维护副本数** | 副本数 = 匹配节点数，没有 `replicas` 字段 |
| **保证型调度** | 优先级高于普通 Pod，默认能容忍一些污点 |

## 1.2 与 Deployment/StatefulSet 的本质区别

很多初学者会问：「我能不能用 Deployment 配合 nodeSelector 来实现每个节点一个 Pod？」

理论上可以——在每个节点打上唯一标签，然后为每个标签创建一个 Deployment。但这太蠢了，手动维护成本爆炸。更重要的是，**节点动态增减时 Deployment 毫无感知**，而 DaemonSet 天生处理这种情况。

| 维度 | Deployment | StatefulSet | DaemonSet |
|------|-----------|-------------|-----------|
| **副本管理** | 指定 replicas 数量 | 指定 replicas 数量 | 自动 = 节点数 |
| **调度方式** | Scheduler 调度 | Scheduler 调度 | Controller 直接绑定 |
| **Pod 身份** | 完全相同 | 有序号、稳定标识 | 与节点绑定 |
| **扩缩容** | 手动/HPA | 手动/手动扩容 | 随节点数自动变化 |
| **典型用途** | 无状态 Web 服务 | 数据库、MQ 集群 | 系统守护进程 |
| **节点关系** | 不关心跑在哪个节点 | 不关心跑在哪个节点 | 严格绑定到节点 |

**一句话总结：** Deployment 管「多少个」，StatefulSet 管「谁是谁」，DaemonSet 管「每个节点都有」。

## 1.3 典型使用场景

DaemonSet 在生产环境中的出场率极高，几乎每个 K8s 集群都少不了它。我敢打赌，你随便找一个运行中的 K8s 集群，跑一条 `kubectl get daemonset -A`，看到的 DaemonSet 数量不会少于 2 个。`kube-proxy` 和 CNI 插件几乎是标配。

为什么 DaemonSet 这么常见？因为 Kubernetes 的设计哲学是「不可变基础设施 + 声明式管理」——每个节点作为一个计算单元，需要一组统一的基础设施服务来支撑。这些服务不是为某个业务应用服务的，而是为整个节点服务的。这正是 DaemonSet 的主场。

常见的几大类场景：

### 场景一：节点日志收集

这是最经典的 DaemonSet 用例。每个节点上运行一个日志收集 Agent，把容器日志汇聚到中心化的日志系统。

为什么必须用 DaemonSet 而不是其他方式？

在 Kubernetes 中，容器的标准输出和标准错误日志会被 kubelet 收集并存储在节点的本地文件系统中（通常是 `/var/log/containers/` 和 `/var/log/pods/` 目录）。这些日志文件是节点级别的资源——它们不在容器内，也不在 Pod 的 Volume 中，而是在宿主机上。

所以，要收集这些日志，就必须在每个节点上有一个进程来读取这些本地文件。这恰恰是 DaemonSet 的用武之地。

常见的日志收集 Agent：

- **Fluentd**：Kubernetes 生态首选，CNCF 毕业项目，插件丰富，支持几乎所有后端
- **Filebeat**：Elastic 家的轻量级采集器，和 Elasticsearch/Kibana 深度集成
- **Fluent Bit**：Fluentd 的轻量版，C 语言写的，资源占用极低，适合大规模集群
- **Vector**：Datadog 开源的日志/指标收集器，Rust 写的，性能出色

```
为什么用 DaemonSet？
→ 容器日志存在节点本地（/var/log/containers/）
→ 每个节点都要有人去读这些日志
→ 新节点加入时不手动配置就漏日志
→ Fluentd/Filebeat 等属于节点级基础设施
```

### 场景二：监控 Agent

每个节点上跑一个监控采集器，收集 CPU、内存、磁盘、网络等指标。监控是运维的眼睛——没有监控的集群就像没有仪表盘的汽车，你根本不知道系统是什么状态。

和日志收集类似，硬件和 OS 级别的指标（CPU 温度、磁盘 I/O、网络带宽等）也是节点级别的数据。你不可能从一个 Pod 内部获取到宿主机的完整硬件信息，所以必须在每个节点上运行一个监控 Agent。

常见的监控 Agent：

- **Prometheus Node Exporter**：暴露节点硬件和 OS 指标，Prometheus 生态的标配
- **Datadog Agent**：商业监控方案，开箱即用
- **Telegraf**：InfluxData 出品的采集器，支持多种输入和输出
- **CloudWatch Agent**：AWS 环境下的选择

监控 Agent 通常需要使用 `hostNetwork`、`hostPID` 等特权来获取完整的系统信息。这在后面的实战示例中会详细展示。

### 场景三：网络插件（CNI）

Kubernetes 的网络模型要求每个节点上都有 CNI 组件来处理网络路由和策略。

- **Calico**：每个节点一个 `calico-node`
- **Flannel**：每个节点一个 `flannel` 守护进程
- **Cilium**：基于 eBPF 的网络方案，每个节点一个 Agent

> 💡 **重要提示**：你部署 K8s 集群后，看到的第一个 DaemonSet 很可能就是网络插件！跑一下 `kubectl get daemonset -n kube-system`，你会看到熟悉的身影。

### 场景四：存储守护进程

分布式存储方案需要在每个节点上运行一个客户端守护进程。

- **Ceph**：每个节点一个 `ceph` 客户端
- **GlusterFS**：每个节点一个 `glusterfs` DaemonSet
- **CSI Node Driver**：每种存储的 CSI 驱动都有 Node 部分

### 场景五：安全 Agent

安全合规要求每个节点都要有运行时安全监控。

- **Falco**：CNCF 的运行时安全工具，监控系统调用
- **Sysdig**：容器安全监控
- **Aqua Security**：容器安全平台

---

# Block 2：DaemonSet 的工作原理

## 2.1 调度机制：不走寻常路

这是 DaemonSet 最有意思的地方——**它不经过 Kubernetes 的默认调度器（kube-scheduler）**。

普通 Pod 的调度流程：
```
用户创建 Pod → Scheduler 评估节点 → 打分排名 → 绑定到最优节点
```

DaemonSet Pod 的调度流程：
```
DaemonSet Controller 监控节点 → 发现匹配节点 → 直接创建绑定节点的 Pod
```

为什么要跳过 Scheduler？因为 DaemonSet 的需求很明确——**符合条件的节点每个都要一个**。不需要打分排名，不需要考虑资源是否最优，直接放上去就行。

> ⚠️ 准确地说，K8s 1.12 之前 DaemonSet 确实是跳过 Scheduler 的。1.12 之后引入了 `ScheduleDaemonSetPods` 特性（默认开启），DaemonSet Pod 会被交给 Scheduler 处理，但 Scheduler 会为其添加 `.spec.nodeName` 而非走正常的打分流程。对用户来说效果一样——最终每个匹配节点一个 Pod。

## 2.2 DaemonSet Controller 的内部工作循环

了解 DaemonSet Controller 的工作循环，能帮你理解很多"为什么"的问题。

DaemonSet Controller 是 `kube-controller-manager` 的一部分，它的核心循环大约是这样的：

```text
每次 Reconcile 循环：
━━━━━━━━━━━━━━━━━━━

1. 读取 DaemonSet 的 spec
   ├── 获取 selector（标签选择器）
   ├── 获取 template（Pod 模板）
   └── 获取 updateStrategy（更新策略）

2. 列出所有节点
   └── 根据 nodeSelector / nodeAffinity 过滤出匹配的节点列表

3. 列出当前 DaemonSet 管理的所有 Pod
   └── 按 nodeName 分组

4. 对每个匹配的节点
   ├── 如果该节点没有 Pod → 创建一个
   ├── 如果该节点有多余的 Pod → 删除多余的
   └── 如果该节点的 Pod 模板过时 → 根据 updateStrategy 决定是否更新

5. 清理不匹配节点上的 Pod
   └── 节点不再匹配选择条件 → 删除该节点上的 Pod
```

这个循环大约每几秒执行一次，确保集群状态始终向「每个匹配节点一个 Pod」收敛。

### 关键 Reconcile 触发条件

以下事件会触发 DaemonSet Controller 的 Reconcile：

| 事件类型 | 具体示例 |
|---------|---------|
| Node 变化 | 新节点加入、节点标签变更、节点被删除 |
| Pod 变化 | DaemonSet 管理的 Pod 被删除、状态变化 |
| DaemonSet 变更 | 用户修改了 Pod 模板、更新策略 |

举个例子，当你给一个新节点打了 `disktype=ssd` 的标签，如果你的 DaemonSet 配了 `nodeSelector: disktype: ssd`，Controller 下一次循环就会发现这个新匹配的节点没有 Pod，然后立刻创建一个。整个过程不需要你手动干预。

DaemonSet Controller 的工作循环：

```text
┌─────────────────────────────────────────────────┐
│              DaemonSet Controller                 │
│                                                   │
│  1. Watch 所有 Node 的变化                         │
│  2. 对每个 Node，检查是否匹配 DaemonSet 的选择条件    │
│     - spec.selector (Pod 标签选择器)                │
│     - spec.template.spec.nodeSelector             │
│     - spec.template.spec.affinity.nodeAffinity    │
│  3. 匹配 → 确保该 Node 上有且仅有 1 个 Pod          │
│  4. 不匹配 → 清理该 Node 上的 DaemonSet Pod        │
└─────────────────────────────────────────────────┘
```

来一张更直观的流程图：

```text
                  ┌──────────────┐
                  │  Node 加入集群 │
                  └──────┬───────┘
                         │
                         ▼
              ┌─────────────────────┐
              │ DaemonSet Controller │
              │   检查是否匹配条件    │
              └──────────┬──────────┘
                         │
                ┌────────┴────────┐
                │                 │
           匹配 ✓             不匹配 ✗
                │                 │
                ▼                 ▼
         ┌──────────┐     ┌───────────┐
         │ 创建 Pod  │     │  不做处理   │
         │ 绑定该节点 │     │           │
         └──────────┘     └───────────┘
```

## 2.3 DaemonSet 的默认容忍度

DaemonSet 有一个很重要的特性：**默认会为 Pod 添加一些容忍度（Tolerations）**，让它们能在某些被标记为「不可调度」的节点上运行。

默认添加的容忍度：

| Effect | Key | Operator | Value | Toleration Seconds |
|--------|-----|----------|-------|-------------------|
| NoExecute | `node.kubernetes.io/not-ready` | Exists | - | 300 |
| NoExecute | `node.kubernetes.io/unreachable` | Exists | - | 300 |
| NoSchedule | `node.kubernetes.io/disk-pressure` | Exists | - | - |
| NoSchedule | `node.kubernetes.io/memory-pressure` | Exists | - | - |
| NoSchedule | `node.kubernetes.io/unschedulable` | Exists | - | - |
| NoSchedule | `node.kubernetes.io/network-unavailable` | Exists | - | - |

这意味着什么？当节点出现磁盘压力、内存压力、网络不可用等问题时，普通 Pod 不会被调度过去，但 **DaemonSet Pod 默认能容忍这些条件**。毕竟，监控 Agent 和日志收集器恰恰需要在节点出问题时还能运行，不然你怎么排查问题呢？

> 💡 300 秒的容忍意味着：如果节点 NotReady 超过 5 分钟，DaemonSet Pod 也会被驱逐。你可以通过在 YAML 中显式设置容忍度来覆盖这个行为。

## 2.4 与 Deployment 调度的深度对比

让我们用一张图把两种调度方式说清楚：

```text
┌─────────────────── Deployment 调度 ───────────────────┐
│                                                         │
│  replicas: 3                                            │
│                                                         │
│  ┌─────┐   ┌─────┐   ┌─────┐                           │
│  │Pod-A│   │Pod-B│   │Pod-C│   ← Scheduler 决定放哪    │
│  └──┬──┘   └──┬──┘   └──┬──┘                           │
│     │         │         │                               │
│  ┌──┴──┐  ┌──┴──┐  ┌──┴──┐                            │
│  │Node1│  │Node2│  │Node3│  ← 可能不均匀分布            │
│  └─────┘  └─────┘  └─────┘                            │
│                                                         │
│  Node4 加入集群 → 无事发生（replicas 仍然是 3）         │
└─────────────────────────────────────────────────────────┘

┌─────────────────── DaemonSet 调度 ─────────────────────┐
│                                                         │
│  自动感知节点数量                                        │
│                                                         │
│  ┌─────┐   ┌─────┐   ┌─────┐                           │
│  │Pod-1│   │Pod-2│   │Pod-3│   ← Controller 直接绑定   │
│  └──┬──┘   └──┬──┘   └──┬──┘                           │
│     │         │         │                               │
│  ┌──┴──┐  ┌──┴──┐  ┌──┴──┐                            │
│  │Node1│  │Node2│  │Node3│  ← 每个节点恰好一个          │
│  └─────┘  └─────┘  └─────┘                            │
│                                                         │
│  Node4 加入集群 → 自动创建 Pod-4 绑定到 Node4           │
│                                                         │
│  ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐                │
│  │Pod-1│   │Pod-2│   │Pod-3│   │Pod-4│  ← 4 个节点     │
│  └──┬──┘   └──┬──┘   └──┬──┘   └──┬──┘                │
│     │         │         │         │                     │
│  ┌──┴──┐  ┌──┴──┐  ┌──┴──┐  ┌──┴──┐                  │
│  │Node1│  │Node2│  │Node3│  │Node4│                    │
│  └─────┘  └─────┘  └─────┘  └─────┘                  │
└─────────────────────────────────────────────────────────┘
```

---

# Block 3：DaemonSet YAML 全解析

## 3.1 完整 YAML 示例

下面是一个生产级 DaemonSet 示例——用 Fluentd 收集每个节点的容器日志：

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: fluentd
  namespace: kube-system        # 系统组件通常放在 kube-system 命名空间
  labels:
    k8s-app: fluentd-logging
    version: v1.16
spec:
  selector:
    matchLabels:
      k8s-app: fluentd-logging  # 必须匹配 template 中的 labels
  updateStrategy:
    type: RollingUpdate         # 滚动更新策略
    rollingUpdate:
      maxUnavailable: 1         # 最多 1 个节点同时不可用
  revisionHistoryLimit: 10      # 保留 10 个历史版本用于回滚
  template:
    metadata:
      labels:
        k8s-app: fluentd-logging  # 匹配 selector
    spec:
      tolerations:              # 容忍度：让 Pod 能在 master 节点上运行
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
      - key: node-role.kubernetes.io/master
        operator: Exists
        effect: NoSchedule
      containers:
      - name: fluentd
        image: fluent/fluentd:v1.16-1
        resources:
          limits:
            memory: 500Mi
            cpu: 500m
          requests:
            memory: 200Mi
            cpu: 100m
        volumeMounts:
        - name: varlog           # 挂载节点日志目录
          mountPath: /var/log
        - name: containers       # 挂载容器日志目录
          mountPath: /var/lib/docker/containers
          readOnly: true
        - name: config
          mountPath: /fluentd/etc/fluent.conf
          subPath: fluent.conf   # 用 subPath 挂载单个文件
      terminationGracePeriodSeconds: 30
      volumes:
      - name: varlog
        hostPath:                # 使用节点本地路径
          path: /var/log
      - name: containers
        hostPath:
          path: /var/lib/docker/containers
      - name: config
        configMap:
          name: fluentd-config   # 从 ConfigMap 读取配置
```

## 3.2 逐字段解读

让我们把关键字段掰开揉碎了看。逐字段的深度理解对排查问题非常有帮助，很多时候一个配置不当就会导致 DaemonSet 行为异常。

### `metadata` 区域

```yaml
metadata:
  name: fluentd               # DaemonSet 名称，同一 namespace 内唯一
  namespace: kube-system      # 命名空间
  labels:                      # DaemonSet 自身的标签，方便筛选
    k8s-app: fluentd-logging
    version: v1.16
```

几个注意点：
- `name` 创建后可以修改，但 `selector` 不行，所以起名要慎重
- `namespace` 决定了 DaemonSet 的作用域——它只能感知同一 namespace 下的节点变化
- `labels` 虽然不是必须的，但强烈建议打上。不然以后用 `kubectl get daemonset -l app=xxx` 筛选时就抓瞎了

### `spec.selector`

```yaml
selector:
  matchLabels:
    k8s-app: fluentd-logging
```

- **必须**使用 `matchLabels` 或 `matchExpressions`
- 一旦创建，**不可更改**（这是 DaemonSet 的不可变字段）
- 必须与 `template.metadata.labels` 匹配，否则创建失败
- K8s 的验证逻辑：selector 选中的标签必须是 template labels 的子集

> ⚠️ K8s 1.8 之后，DaemonSet 的 selector 是必填字段，且创建后不可变。这和 Deployment 的行为一致。如果你试图修改 selector，API Server 会直接报错。

### `spec.template`

```yaml
template:
  metadata:
    labels:
      k8s-app: fluentd-logging
  spec:
    # ... Pod 模板
```

Pod 模板，和 Deployment、StatefulSet 的 `template` 字段结构完全一样。唯一不同的是——**不需要也不允许设置 `replicas`**，因为副本数由节点数决定。

这里面有个容易踩的坑：`template.metadata.labels` 必须和 `selector.matchLabels` 完全匹配。如果对不上，创建时就会报错：

```text
error: error when creating "fluentd.yaml": DaemonSet.apps "fluentd" is invalid: 
spec.template.metadata.labels: Invalid value: map[string]string{...}: 
`selector` does not match template `labels`
```

另外，DaemonSet 的 Pod 模板中**不能设置 `spec.nodeName`**。为什么？因为 DaemonSet Controller 自己要决定 Pod 放到哪个节点。如果你手动指定了 nodeName，就等于抢了 Controller 的活，它会很生气地拒绝你的创建请求。

### `spec.updateStrategy`

```yaml
updateStrategy:
  type: RollingUpdate         # 或 OnDelete
  rollingUpdate:
    maxUnavailable: 1         # 整数或百分比（如 "50%"）
```

更新策略，控制修改 Pod 模板后如何滚动更新。后面 Block 5 会详细讲。

### `spec.revisionHistoryLimit`

```yaml
revisionHistoryLimit: 10
```

保留的历史版本数量，用于回滚。默认值是 10。设为 0 的话就无法回滚了（不建议）。

### `spec.minReadySeconds`

```yaml
minReadySeconds: 30
```

Pod 就绪后等待多少秒才认为它真正可用。这个在滚动更新时很重要——防止新 Pod 刚启动就被认为可用，然后继续更新下一个节点。

## 3.3 关键配置参数汇总

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `updateStrategy.type` | RollingUpdate | 更新策略类型 |
| `updateStrategy.rollingUpdate.maxUnavailable` | 1 | 滚动更新时最大不可用数 |
| `revisionHistoryLimit` | 10 | 历史版本保留数 |
| `minReadySeconds` | 0 | Pod 最小就绪等待时间 |
| `template.spec.terminationGracePeriodSeconds` | 30 | 优雅终止等待时间 |

---

# Block 4：节点选择——精准控制部署位置

默认情况下，DaemonSet 会在集群的**每一个节点**上部署 Pod。但在实际生产中，我们经常需要更精细的控制——比如只在 GPU 节点上部署监控，只在 Worker 节点上部署日志收集。

DaemonSet 提供了三种节点选择机制，从简单到灵活：

## 4.1 nodeSelector——最简单的节点选择

`nodeSelector` 是最基础的方式，通过键值对精确匹配节点标签。

**第一步：给节点打标签**

```bash
# 查看所有节点
kubectl get nodes

# 给特定节点打标签
kubectl label nodes node-1 disktype=ssd
kubectl label nodes node-2 disktype=ssd
kubectl label nodes node-3 disktype=hdd

# 验证标签
kubectl get nodes --show-labels | grep disktype
```

**第二步：在 DaemonSet 中使用 nodeSelector**

```yaml
spec:
  template:
    spec:
      nodeSelector:
        disktype: ssd    # 只部署到有 disktype=ssd 标签的节点
      containers:
      - name: ssd-monitor
        image: ssd-monitor:latest
```

**nodeSelector 的特点：**

| 优点 | 缺点 |
|------|------|
| 简单直观 | 只支持 AND 逻辑（多个条件都要满足） |
| 适合固定标签 | 不支持「优先选择」等软性条件 |
| 学习成本低 | 无法表达复杂的选择逻辑 |

## 4.2 nodeAffinity——进阶节点选择

`nodeAffinity` 是 `nodeSelector` 的加强版，支持更丰富的表达式。

### RequiredDuringScheduling（硬性要求）

```yaml
spec:
  template:
    spec:
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
            - matchExpressions:
              - key: node-role.kubernetes.io/worker
                operator: Exists            # 节点有这个标签就行
            - matchExpressions:
              - key: zone
                operator: In                # zone 标签值在列表中
                values:
                - us-east-1a
                - us-east-1b
```

> 💡 名字虽然很长，但逻辑很简单：`requiredDuringScheduling` = 必须满足，`IgnoredDuringExecution` = 已经在运行的 Pod 不受影响（节点标签变了不会驱逐 Pod）。

### PreferredDuringScheduling（软性偏好）

```yaml
spec:
  template:
    spec:
      affinity:
        nodeAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 80              # 权重 1-100
            preference:
              matchExpressions:
              - key: zone
                operator: In
                values:
                - us-east-1a       # 优先部署到 us-east-1a
          - weight: 20
            preference:
              matchExpressions:
              - key: zone
                operator: In
                values:
                - us-east-1b       # 其次选 us-east-1b
```

### 支持的 Operator

| Operator | 说明 | 示例 |
|----------|------|------|
| `In` | 标签值在给定列表中 | `zone In [a, b]` |
| `NotIn` | 标签值不在给定列表中 | `env NotIn [test]` |
| `Exists` | 标签存在（不关心值） | `gpu Exists` |
| `DoesNotExist` | 标签不存在 | `special DoesNotExist` |
| `Gt` | 标签值大于给定值（数值比较） | `priority Gt 5` |
| `Lt` | 标签值小于给定值（数值比较） | `priority Lt 10` |

## 4.3 Tolerations——处理污点节点

节点可以有 **Taints（污点）**，用来排斥 Pod。DaemonSet 的 Pod 需要添加 **Tolerations（容忍度）** 来「无视」这些污点。

### 常见的节点污点

```bash
# 查看节点污点
kubectl describe node node-1 | grep Taints

# 输出示例：
# Taints: node-role.kubernetes.io/control-plane:NoSchedule
```

### 典型容忍度配置

```yaml
spec:
  template:
    spec:
      tolerations:
      # 容忍 master 节点的污点（让 DaemonSet Pod 也能跑在 master 上）
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule

      # 容忍节点不可调度的污点
      - key: node.kubernetes.io/unschedulable
        operator: Exists
        effect: NoSchedule

      # 容忍磁盘压力（带过期时间）
      - key: node.kubernetes.io/disk-pressure
        operator: Exists
        effect: NoSchedule
        tolerationSeconds: 300    # 5 分钟后如果问题还在就放弃
```

### Taint Effect 的三种类型

| Effect | 说明 | 行为 |
|--------|------|------|
| `NoSchedule` | 不调度 | 新 Pod 不会放到这个节点，已有 Pod 不受影响 |
| `PreferNoSchedule` | 尽量不调度 | 软性约束，实在没地方了也能调度过来 |
| `NoExecute` | 不调度 + 驱逐 | 新 Pod 不会调度，已有的 Pod 会被驱逐（除非有容忍度） |

## 4.4 实战示例：只在 GPU 节点部署 NVIDIA 监控

完整示例：部署一个 NVIDIA GPU 监控 DaemonSet，只在有 GPU 的节点上运行。

```bash
# 第一步：给 GPU 节点打标签
kubectl label nodes gpu-node-1 gpu=nvidia
kubectl label nodes gpu-node-2 gpu=nvidia

# 第二步：确认标签
kubectl get nodes -l gpu=nvidia
```

```yaml
# nvidia-monitor-daemonset.yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: nvidia-device-plugin
  namespace: kube-system
  labels:
    k8s-app: nvidia-device-plugin
spec:
  selector:
    matchLabels:
      k8s-app: nvidia-device-plugin
  updateStrategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1
  template:
    metadata:
      labels:
        k8s-app: nvidia-device-plugin
    spec:
      # 方法一：用 nodeSelector 简单选择
      nodeSelector:
        gpu: nvidia

      # 方法二（更灵活）：用 nodeAffinity
      # affinity:
      #   nodeAffinity:
      #     requiredDuringSchedulingIgnoredDuringExecution:
      #       nodeSelectorTerms:
      #       - matchExpressions:
      #         - key: gpu
      #           operator: In
      #           values:
      #           - nvidia
      #           - amd

      tolerations:
      - key: nvidia.com/gpu
        operator: Exists
        effect: NoSchedule

      containers:
      - name: nvidia-device-plugin
        image: nvcr.io/nvidia/k8s-device-plugin:v0.14.0
        securityContext:
          allowPrivilegeEscalation: false
          capabilities:
            drop: ["ALL"]
        volumeMounts:
        - name: device-plugin
          mountPath: /var/lib/kubelet/device-plugins
      volumes:
      - name: device-plugin
        hostPath:
          path: /var/lib/kubelet/device-plugins
```

```bash
# 部署
kubectl apply -f nvidia-monitor-daemonset.yaml

# 验证——应该只在 GPU 节点上有 Pod
kubectl get pods -n kube-system -l k8s-app=nvidia-device-plugin -o wide

# 输出示例：
# NAME                              READY   STATUS    RESTARTS   AGE   IP            NODE
# nvidia-device-plugin-abc12        1/1     Running   0          30s   10.244.1.10   gpu-node-1
# nvidia-device-plugin-def34        1/1     Running   0          30s   10.244.2.10   gpu-node-2
# 注意：普通节点上没有！
```

---

# Block 5：更新策略详解

当你修改了 DaemonSet 的 Pod 模板（比如换了镜像版本），K8s 需要一种策略来把所有节点上的旧 Pod 替换成新的。DaemonSet 提供了两种更新策略。

## 5.1 RollingUpdate——滚动更新（默认）

这是默认策略，也是生产环境最常用的。

```yaml
updateStrategy:
  type: RollingUpdate
  rollingUpdate:
    maxUnavailable: 1    # 每次最多 1 个节点的 Pod 处于不可用状态
```

### 滚动更新流程图解

```text
初始状态（3 个节点，当前版本 v1）：
┌─────────┐  ┌─────────┐  ┌─────────┐
│ Node-A   │  │ Node-B   │  │ Node-C   │
│ Pod (v1) │  │ Pod (v1) │  │ Pod (v1) │
└─────────┘  └─────────┘  └─────────┘

Step 1：更新 Node-A 的 Pod
┌─────────┐  ┌─────────┐  ┌─────────┐
│ Node-A   │  │ Node-B   │  │ Node-C   │
│ Pod (v2) │  │ Pod (v1) │  │ Pod (v1) │
│ ↑ 新建    │  │           │  │           │
└─────────┘  └─────────┘  └─────────┘

Step 2：Node-A 的 v2 Pod 就绪后，更新 Node-B
┌─────────┐  ┌─────────┐  ┌─────────┐
│ Node-A   │  │ Node-B   │  │ Node-C   │
│ Pod (v2) │  │ Pod (v2) │  │ Pod (v1) │
│ ✓ 就绪    │  │ ↑ 新建    │  │           │
└─────────┘  └─────────┘  └─────────┘

Step 3：Node-B 的 v2 Pod 就绪后，更新 Node-C
┌─────────┐  ┌─────────┐  ┌─────────┐
│ Node-A   │  │ Node-B   │  │ Node-C   │
│ Pod (v2) │  │ Pod (v2) │  │ Pod (v2) │
│ ✓ 就绪    │  │ ✓ 就绪    │  │ ↑ 新建    │
└─────────┘  └─────────┘  └─────────┘

最终：所有节点都是 v2 ✅
```

### maxUnavailable 参数的影响

`maxUnavailable` 控制更新期间最多有多少个节点的 Pod 可以同时不可用。这个值可以是整数或百分比：

```yaml
# 整数
maxUnavailable: 1       # 每次 1 个节点
maxUnavailable: 3       # 每次 3 个节点

# 百分比（向上取整）
maxUnavailable: "50%"   # 10 个节点的话每次 5 个
maxUnavailable: "10%"   # 10 个节点的话每次 1 个
```

**如何选择？**

| 场景 | 建议 maxUnavailable | 理由 |
|------|---------------------|------|
| 日志收集（Fluentd） | 1 | 日志不能断，一个一个来 |
| 监控 Agent（Node Exporter） | 2-3 | 短暂缺失可接受 |
| 网络插件（Calico） | 1 | 网络不能断 |
| 安全 Agent（Falco） | 1 | 安全不能有盲区 |
| 测试环境 | 节点数（全部同时更新） | 快速验证 |

## 5.2 OnDelete——手动控制更新

```yaml
updateStrategy:
  type: OnDelete    # 修改模板后不自动更新，手动删除 Pod 才触发
```

选择 `OnDelete` 时，修改 DaemonSet 的 Pod 模板**不会自动触发更新**。只有当你手动删除某个节点上的 Pod 后，新创建的 Pod 才会用新模板。

### OnDelete 的使用场景

1. **维护窗口更新**：只在特定时间窗口更新
2. **逐节点验证**：先更新一个节点验证没问题，再逐个更新其他
3. **网络插件升级**：网络插件升级风险高，必须一个一个来
4. **合规要求**：某些场景要求变更前有审批流程

### 实战演练：手动滚动更新

```bash
# 1. 更新 DaemonSet 镜像（OnDelete 模式）
kubectl set image daemonset/fluentd fluentd=fluent/fluentd:v1.17-1 -n kube-system

# 此时什么都不会发生！OnDelete 模式下不会自动更新 Pod

# 2. 查看当前状态——所有 Pod 还是旧版本
kubectl get pods -n kube-system -l k8s-app=fluentd-logging -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.nodeName}{"\t"}{.spec.containers[0].image}{"\n"}{end}'

# 3. 手动删除一个节点上的 Pod 来触发更新
kubectl delete pod fluentd-abc12 -n kube-system

# 4. 观察——新 Pod 使用新镜像
kubectl get pods -n kube-system -l k8s-app=fluentd-logging -o wide

# 5. 确认没问题后，逐个删除其他节点的 Pod
kubectl delete pod fluentd-def34 -n kube-system
# ... 重复直到所有节点更新完成
```

## 5.3 金丝雀发布技巧

虽然 DaemonSet 没有像 StatefulSet 那样的 `partition` 字段，但我们仍然可以通过一些技巧实现类似金丝雀发布的效果。

**方法一：利用 maxUnavailable + 逐步验证**

```bash
# 设置 maxUnavailable 为 1，然后更新镜像
kubectl patch daemonset fluentd -n kube-system -p '{"spec":{"updateStrategy":{"rollingUpdate":{"maxUnavailable":1}}}}'

# 更新镜像
kubectl set image daemonset/fluentd fluentd=fluent/fluentd:v1.17-1 -n kube-system

# 观察第一个节点更新后的状态
kubectl rollout status daemonset/fluentd -n kube-system --timeout=60s

# 如果有问题，立即回滚
kubectl rollout undo daemonset/fluentd -n kube-system
```

**方法二：使用 nodeSelector 分阶段发布**

```yaml
# 阶段一：只部署到 canary 节点
spec:
  template:
    spec:
      nodeSelector:
        deploy-group: canary    # 先只部署到标记为 canary 的节点

# 验证没问题后，扩大范围
spec:
  template:
    spec:
      nodeSelector:
        deploy-group: canary    # 改为匹配更多节点
      # 或者直接移除 nodeSelector，部署到所有节点
```

## 5.4 实战演练：更新 DaemonSet 版本

完整的滚动更新操作流程：

```bash
# 1. 查看当前 DaemonSet 状态
kubectl get daemonset fluentd -n kube-system

# 输出：
# NAME      DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR   AGE
# fluentd   5         5         5       5            5           <none>          30d

# 2. 更新镜像版本
kubectl set image daemonset/fluentd fluentd=fluent/fluentd:v1.17-1 -n kube-system

# 输出：
# daemonset.apps/fluentd image updated

# 3. 查看滚动更新状态
kubectl rollout status daemonset/fluentd -n kube-system

# 输出：
# daemon set "fluentd" successfully rolled out

# 4. 查看更新详情
kubectl describe daemonset fluentd -n kube-system | grep -A5 "Update Strategy"

# 5. 查看历史版本
kubectl rollout history daemonset/fluentd -n kube-system

# 输出：
# daemonset.apps/fluentd
# REVISION  CHANGE-CAUSE
# 1         <none>
# 2         kubectl set image daemonset/fluentd fluentd=fluent/fluentd:v1.17-1

# 6. 如果有问题，回滚
kubectl rollout undo daemonset/fluentd -n kube-system

# 或者回滚到指定版本
kubectl rollout undo daemonset/fluentd --to-revision=1 -n kube-system
```

---

# Block 6：常见 DaemonSet 实战场景

## 场景一：部署 Prometheus Node Exporter

Node Exporter 是 Prometheus 生态中最基础的监控组件，每个节点都要跑一个来采集硬件和 OS 指标。

```yaml
# node-exporter-daemonset.yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-exporter
  namespace: monitoring
  labels:
    app: node-exporter
spec:
  selector:
    matchLabels:
      app: node-exporter
  updateStrategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1
  template:
    metadata:
      labels:
        app: node-exporter
    spec:
      hostNetwork: true          # 使用主机网络，直接暴露端口
      hostPID: true              # 访问主机进程信息
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule       # 在 master 上也运行
      containers:
      - name: node-exporter
        image: prom/node-exporter:v1.7.0
        args:
        - --path.procfs=/host/proc
        - --path.sysfs=/host/sys
        - --path.rootfs=/host/root
        - --collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)
        ports:
        - name: metrics
          containerPort: 9100
          hostPort: 9100         # 在主机上暴露 9100 端口
        resources:
          requests:
            cpu: 50m
            memory: 64Mi
          limits:
            cpu: 200m
            memory: 128Mi
        volumeMounts:
        - name: proc
          mountPath: /host/proc
          readOnly: true
        - name: sys
          mountPath: /host/sys
          readOnly: true
        - name: root
          mountPath: /host/root
          readOnly: true
      volumes:
      - name: proc
        hostPath:
          path: /proc
      - name: sys
        hostPath:
          path: /sys
      - name: root
        hostPath:
          path: /
```

```bash
# 创建命名空间
kubectl create namespace monitoring

# 部署
kubectl apply -f node-exporter-daemonset.yaml

# 验证
kubectl get daemonset -n monitoring
# NAME             DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE
# node-exporter    5         5         5       5            5

# 查看每个节点上的 Pod
kubectl get pods -n monitoring -o wide
# NAME                   READY   STATUS    NODE
# node-exporter-abc12    1/1     Running   node-1
# node-exporter-def34    1/1     Running   node-2
# node-exporter-ghi56    1/1     Running   node-3
# node-exporter-jkl78    1/1     Running   node-4
# node-exporter-mno90    1/1     Running   node-5

# 测试指标接口
curl http://node-1:9100/metrics | head -20
# 输出各种 node_ 开头的指标
```

## 场景二：部署 Fluentd 日志收集

Fluentd 是 Kubernetes 最常用的日志收集方案之一，负责把每个节点上的容器日志发送到 Elasticsearch、S3 或其他存储后端。

```yaml
# fluentd-daemonset.yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: fluentd
  namespace: kube-system
  labels:
    k8s-app: fluentd-logging
spec:
  selector:
    matchLabels:
      k8s-app: fluentd-logging
  updateStrategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1
  template:
    metadata:
      labels:
        k8s-app: fluentd-logging
    spec:
      serviceAccountName: fluentd
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
      containers:
      - name: fluentd
        image: fluent/fluentd-kubernetes-daemonset:v1-debian-elasticsearch
        env:
        - name: FLUENT_ELASTICSEARCH_HOST
          value: "elasticsearch.logging.svc.cluster.local"
        - name: FLUENT_ELASTICSEARCH_PORT
          value: "9200"
        - name: FLUENT_ELASTICSEARCH_SCHEME
          value: "http"
        - name: FLUENTD_SYSTEMD_CONF
          value: "disable"
        resources:
          requests:
            cpu: 100m
            memory: 200Mi
          limits:
            cpu: 500m
            memory: 500Mi
        volumeMounts:
        - name: varlog
          mountPath: /var/log
        - name: containers
          mountPath: /var/lib/docker/containers
          readOnly: true
        - name: pos-files
          mountPath: /var/log/fluentd-pos
      volumes:
      - name: varlog
        hostPath:
          path: /var/log
      - name: containers
        hostPath:
          path: /var/lib/docker/containers
      - name: pos-files
        hostPath:
          path: /var/log/fluentd-pos
          type: DirectoryOrCreate
```

```bash
# 部署
kubectl apply -f fluentd-daemonset.yaml

# 验证 DaemonSet 状态
kubectl get daemonset fluentd -n kube-system

# 查看 Pod 日志
kubectl logs -n kube-system -l k8s-app=fluentd-logging --tail=20

# 确认日志正在被收集
kubectl exec -n kube-system fluentd-abc12 -- ls /var/log/containers/ | head -10
```

## 场景三：部署 Calico 网络插件

Calico 是 K8s 最流行的 CNI 插件之一。它的核心组件 `calico-node` 就是以 DaemonSet 方式运行的。

```yaml
# calico-node-daemonset.yaml（简化版，展示关键配置）
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: calico-node
  namespace: kube-system
  labels:
    k8s-app: calico-node
spec:
  selector:
    matchLabels:
      k8s-app: calico-node
  updateStrategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1    # 网络插件必须一个一个更新！
  template:
    metadata:
      labels:
        k8s-app: calico-node
    spec:
      hostNetwork: true     # CNI 插件必须用主机网络
      hostPID: true
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
      - key: node.kubernetes.io/not-ready
        operator: Exists
        effect: NoExecute    # 节点 NotReady 也不驱逐
      - key: node.kubernetes.io/unreachable
        operator: Exists
        effect: NoExecute
      serviceAccountName: calico-node
      priorityClassName: system-node-critical  # 最高优先级！
      containers:
      - name: calico-node
        image: calico/node:v3.26.0
        env:
        - name: DATASTORE_TYPE
          value: "kubernetes"
        - name: FELIX_LOGSEVERITYSCREEN
          value: "info"
        - name: CALICO_NETWORKING_BACKEND
          value: "bird"
        - name: IP
          value: "autodetect"
        - name: CALICO_IPV4POOL_IPIP
          value: "Always"
        securityContext:
          privileged: true   # 网络插件需要特权模式
        resources:
          requests:
            cpu: 250m
            memory: 128Mi
        volumeMounts:
        - name: lib-modules
          mountPath: /lib/modules
          readOnly: true
        - name: var-run-calico
          mountPath: /var/run/calico
        - name: var-lib-calico
          mountPath: /var/lib/calico
      volumes:
      - name: lib-modules
        hostPath:
          path: /lib/modules
      - name: var-run-calico
        hostPath:
          path: /var/run/calico
          type: DirectoryOrCreate
      - name: var-lib-calico
        hostPath:
          path: /var/lib/calico
          type: DirectoryOrCreate
```

> ⚠️ **网络插件升级是高风险操作！** Calico 的 `maxUnavailable` 必须设为 1，确保同一时间只有一个节点的网络中断。而且强烈建议使用 `OnDelete` 策略手动逐节点更新。

```bash
# 查看集群中已有的 DaemonSet（通常网络插件已经在了）
kubectl get daemonset -n kube-system

# 输出示例：
# NAME          DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE
# calico-node   5         5         5       5            5
# kube-proxy    5         5         5       5            5

# 注意：kube-proxy 也是 DaemonSet！
```

---

# Block 7：排障与运维

## 7.1 DaemonSet Pod 不上线的排查思路

当 DaemonSet Pod 没有出现在某个节点上，这是运维中最常见的问题之一。排查 DaemonSet 问题和排查 Deployment 有很大不同，因为 DaemonSet 的调度机制不一样。下面是经过实战总结的系统化排查流程：

```text
排查 DaemonSet Pod 不上线的流程
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1：检查 DaemonSet 状态
  kubectl get daemonset <name> -n <namespace>
  → DESIRED 和 CURRENT 是否一致？
  → DESIRED > CURRENT = 有节点没成功创建 Pod
  → NUMBER READY < DESIRED = 有 Pod 不健康

Step 2：检查节点是否匹配选择条件
  kubectl describe node <node-name> | grep -A10 Labels
  → 节点标签是否匹配 nodeSelector/nodeAffinity？
  → 很多时候问题就出在：给节点打了标签，但 key 或 value 有拼写错误

Step 3：检查节点是否有未容忍的污点
  kubectl describe node <node-name> | grep Taints
  → 是否有没被 DaemonSet tolerations 覆盖的污点？
  → 特别注意 NoExecute 类型的污点

Step 4：检查节点状态
  kubectl get node <node-name>
  → 节点是否 Ready？
  → 如果节点 NotReady，检查 kubelet 是否正常运行

Step 5：检查 Pod 事件
  kubectl describe pod <pod-name> -n <namespace>
  → 看 Events 部分，有没有调度失败的记录？
  → 常见错误：Insufficient cpu/memory、MatchNodeSelector

Step 6：检查资源限制
  kubectl describe node <node-name> | grep -A5 "Allocated resources"
  → 节点资源是否足够？
  → 注意：DaemonSet Pod 也需要 request 资源
```

### 一个真实的排查案例

有一次线上某个节点突然没有日志了。排查过程是这样的：

```bash
# 1. 发现问题：DESIRED=5，但 READY=4
kubectl get daemonset fluentd -n kube-system
# NAME      DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE
# fluentd   5         5         4       5            4

# 2. 找到有问题的 Pod
kubectl get pods -n kube-system -l k8s-app=fluentd-logging -o wide
# 发现 node-3 上的 Pod 是 CrashLoopBackOff 状态

# 3. 查看日志
kubectl logs fluentd-xyz99 -n kube-system --previous
# 发现是配置文件格式错误导致的启动失败

# 4. 修复 ConfigMap
kubectl edit configmap fluentd-config -n kube-system

# 5. Pod 自动重启并恢复正常
# （因为 CrashLoopBackOff 会不断重试）
```

### 常见问题及解决方案

| 症状 | 可能原因 | 解决方案 |
|------|---------|---------|
| DESIRED > CURRENT | Pod 创建失败 | `kubectl describe pod` 看 Events |
| Pod 卡在 Pending | 资源不足/污点排斥 | 检查节点资源和 Taints |
| Pod 在某些节点不存在 | nodeSelector 不匹配 | 检查节点标签 |
| Pod 不断 CrashLoopBackOff | 容器启动失败 | `kubectl logs` 查看日志 |
| 更新卡住 | maxUnavailable 限制 | 检查 rollout 状态 |

### 具体排查命令

```bash
# 1. 查看 DaemonSet 整体状态
kubectl get daemonset fluentd -n kube-system -o wide

# 2. 查看 DaemonSet 事件
kubectl describe daemonset fluentd -n kube-system | tail -30

# 3. 列出所有 Pod 及其节点分布
kubectl get pods -n kube-system -l k8s-app=fluentd-logging -o wide

# 4. 找出哪些节点没有 Pod
# 对比节点列表和 Pod 节点列表
kubectl get nodes --no-headers | awk '{print $1}' | sort > /tmp/nodes.txt
kubectl get pods -n kube-system -l k8s-app=fluentd-logging -o jsonpath='{.items[*].spec.nodeName}' | tr ' ' '\n' | sort > /tmp/pod-nodes.txt
diff /tmp/nodes.txt /tmp/pod-nodes.txt

# 5. 查看特定 Pod 的事件
kubectl describe pod -n kube-system -l k8s-app=fluentd-logging --field-selector spec.nodeName=missing-node

# 6. 查看 Pod 日志
kubectl logs -n kube-system -l k8s-app=fluentd-logging --tail=50
```

## 7.2 kubectl rollout 管理

```bash
# 查看滚动更新状态
kubectl rollout status daemonset/fluentd -n kube-system

# 查看更新历史
kubectl rollout history daemonset/fluentd -n kube-system

# 查看特定版本的详情
kubectl rollout history daemonset/fluentd --revision=2 -n kube-system

# 回滚到上一版本
kubectl rollout undo daemonset/fluentd -n kube-system

# 回滚到指定版本
kubectl rollout undo daemonset/fluentd --to-revision=1 -n kube-system

# 暂停滚动更新（DaemonSet 不支持 rollout pause！）
# ⚠️ 注意：DaemonSet 没有 rollout pause 命令
# 要暂停更新，需要把 updateStrategy 改为 OnDelete
kubectl patch daemonset fluentd -n kube-system -p '{"spec":{"updateStrategy":{"type":"OnDelete"}}}'
```

## 7.3 强制删除和清理

```bash
# 删除整个 DaemonSet（会先删除所有 Pod）
kubectl delete daemonset fluentd -n kube-system

# 删除 DaemonSet 但保留 Pod（不被管理了，变成孤儿 Pod）
kubectl delete daemonset fluentd -n kube-system --cascade=orphan

# 强制删除卡住的 Pod（慎用！）
kubectl delete pod fluentd-abc12 -n kube-system --force --grace-period=0
```

## 7.4 DaemonSet 与 Pod 的关系

一个很重要的特性：**DaemonSet 管理的 Pod 如果被手动删除，DaemonSet Controller 会立即重建它**。

```bash
# 删除一个 Pod
kubectl delete pod fluentd-abc12 -n kube-system

# 立即查看——新 Pod 已经创建了
kubectl get pods -n kube-system -l k8s-app=fluentd-logging

# 输出：
# NAME                    READY   STATUS        RESTARTS   AGE
# fluentd-abc12           1/1     Terminating   0          5d     ← 正在删除
# fluentd-xyz99           1/1     Running       0          2s     ← 自动新建！
```

这个行为确保了「每个节点一个 Pod」的保证。但也有例外：

- 如果节点被 `cordon`（标记为不可调度），DaemonSet 仍然会在上面维护 Pod
- 如果节点被删除（从集群中移除），对应的 Pod 会自动被清理
- 如果 DaemonSet 本身被删除，所有关联的 Pod 也会被删除（除非用了 `--cascade=orphan`）

---

# Block 8：DaemonSet vs 其他工作负载

## 8.1 全面对比表格

这是整个系列的「工作负载家族」大对比，建议收藏：

| 特性 | DaemonSet | Deployment | StatefulSet | Job | CronJob |
|------|-----------|-----------|-------------|-----|---------|
| **副本数** | = 节点数 | 手动指定 | 手动指定 | 1（可并行） | 按 Schedule |
| **Pod 身份** | 无序 | 无序 | 有序号 | 无序 | 无序 |
| **调度方式** | 绑定节点 | Scheduler | Scheduler | Scheduler | Scheduler |
| **扩缩容** | 自动随节点 | 手动/HPA | 手动 | N/A | N/A |
| **更新策略** | Rolling/OnDelete | Rolling/Recreate | Rolling/OnDelete | N/A | N/A |
| **持久化** | 不直接管理 | 不直接管理 | PVC 模板 | 支持 | 支持 |
| **典型用途** | 系统守护进程 | Web 服务 | 数据库集群 | 批处理 | 定时任务 |
| **Pod 名称** | 随机后缀 | 随机后缀 | 有序后缀 | 随机后缀 | 随机后缀 |
| **删除行为** | 删除所有 Pod | 删除所有 Pod | 可保留 PVC | 记录完成状态 | 保留历史 Job |
| **需要 Service** | 通常需要 | 是 | 是（headless） | 通常不需要 | 通常不需要 |

## 8.2 决策树：什么时候用 DaemonSet？

```text
你需要部署一个工作负载，该怎么选？
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

是否每个节点都需要运行？
  │
  ├── 是 → 需要自动感知节点变化？
  │         │
  │         ├── 是 → ✅ DaemonSet
  │         │
  │         └── 否 → 节点数固定且少？
  │                   │
  │                   ├── 是 → 可以用 Deployment + nodeSelector
  │                   └── 否 → ✅ DaemonSet（更省心）
  │
  └── 否 → 需要稳定网络标识或持久化？
            │
            ├── 是 → ✅ StatefulSet
            │
            └── 否 → 是定时执行的任务？
                      │
                      ├── 是 → ✅ CronJob
                      │
                      └── 否 → 是一次性任务？
                                │
                                ├── 是 → ✅ Job
                                └── 否 → ✅ Deployment（最通用）
```

## 8.3 更具体的选择指南

| 你的需求 | 选择 | 理由 |
|---------|------|------|
| 每个节点收集日志 | DaemonSet | 新节点自动部署 |
| 运行 Web 前端 | Deployment | 无状态，需要 HPA |
| 运行 MySQL 集群 | StatefulSet | 需要稳定标识和持久化 |
| 每个节点监控硬件 | DaemonSet | 系统级 Agent |
| 每晚跑数据清洗 | CronJob | 定时执行 |
| 一次性数据迁移 | Job | 跑完就结束 |
| GPU 节点运行设备插件 | DaemonSet + nodeSelector | 只在特定节点 |
| Redis 集群 | StatefulSet | 有状态，需要稳定标识 |

---

# Block 9：生产最佳实践

## 9.1 资源限制——给 DaemonSet Pod 留够资源

DaemonSet Pod 运行在每个节点上，如果不设置资源限制，可能占用过多资源影响业务 Pod。反之，设置不当又可能导致节点资源不够。

```yaml
resources:
  requests:                # 调度时的最低保证
    cpu: 100m              # 0.1 核
    memory: 128Mi
  limits:                  # 硬上限，超过会被 OOMKill
    cpu: 500m              # 0.5 核
    memory: 512Mi
```

**最佳实践建议：**

| 组件类型 | CPU Request | CPU Limit | Memory Request | Memory Limit |
|---------|-------------|-----------|----------------|--------------|
| 日志收集（Fluentd） | 100m | 500m | 200Mi | 500Mi |
| 监控 Agent（Node Exporter） | 50m | 200m | 64Mi | 128Mi |
| 网络插件（Calico） | 250m | 1000m | 128Mi | 512Mi |
| 安全 Agent（Falco） | 100m | 500m | 128Mi | 512Mi |

> 💡 **关键原则**：Request 要保守，Limit 要留余量。DaemonSet Pod 是基础设施，不应该和业务 Pod 争抢资源，但也要保证在负载突增时不会 OOM。

**高级技巧：使用 LimitRange 自动设置默认值**

```yaml
# 在 namespace 级别设置默认资源限制
apiVersion: v1
kind: LimitRange
metadata:
  name: daemonset-defaults
  namespace: kube-system
spec:
  limits:
  - type: Container
    default:           # 默认 limits
      cpu: "500m"
      memory: "256Mi"
    defaultRequest:    # 默认 requests
      cpu: "100m"
      memory: "64Mi"
```

## 9.2 优先级和抢占——保证 DaemonSet 不被挤掉

生产环境中，DaemonSet 通常是基础设施组件，它们的优先级应该高于普通业务 Pod。

```yaml
spec:
  template:
    spec:
      priorityClassName: system-node-critical  # 最高优先级
```

K8s 内置的优先级类别：

| PriorityClassName | 值 | 用途 |
|-------------------|-----|------|
| `system-cluster-critical` | 2000000000 | 集群级关键组件（etcd、API Server） |
| `system-node-critical` | 2000001000 | 节点级关键组件（CNI、kube-proxy） |
| 自定义 | 用户定义 | 其他重要但非关键组件 |

当节点资源不足时，低优先级的 Pod 会被驱逐（Preemption），给高优先级的 DaemonSet Pod 腾地方。

```yaml
# 自定义一个高优先级（但不是最高）
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: high-priority-daemon
value: 1000000
globalDefault: false
description: "用于监控和日志收集等重要的 DaemonSet"
---
# 然后在 DaemonSet 中使用
spec:
  template:
    spec:
      priorityClassName: high-priority-daemon
```

## 9.3 安全上下文——最小权限原则

DaemonSet Pod 经常需要访问节点资源，但这不代表要给全部权限。遵循最小权限原则：

```yaml
securityContext:
  # 容器级别
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true       # 只读根文件系统
  runAsNonRoot: true                 # 以非 root 运行
  runAsUser: 1000
  capabilities:
    drop: ["ALL"]                    # 丢弃所有 Linux capabilities
    # 只有确实需要时才添加：
    # add: ["NET_ADMIN"]             # 网络插件需要
```

**不同组件的典型权限需求：**

| 组件 | 需要的权限 | 说明 |
|------|-----------|------|
| Node Exporter | `hostNetwork`, `hostPID` | 读取主机网络和进程信息 |
| Fluentd | 挂载 /var/log | 只需要读日志目录 |
| Calico | `privileged`, `NET_ADMIN` | 修改网络路由表 |
| Falco | `privileged`, 挂载 /dev | 监控系统调用 |

**不要一刀切给 `privileged: true`**，除非真的需要（比如网络插件）。大部分场景下，精确的 capabilities 就够了。

## 9.4 日志级别和监控——监控你的监控

 ironic 的是，监控组件本身也需要被监控。确保你的 DaemonSet 有适当的日志级别和健康检查。

```yaml
containers:
- name: fluentd
  image: fluent/fluentd:v1.16-1
  args: ["-vv"]   # 设置日志级别为 verbose
  env:
  - name: FLUENTD_LOG_LEVEL
    value: "info"  # 生产环境用 info，调试时用 debug

  # 健康检查——必须配置！
  livenessProbe:
    httpGet:
      path: /api/plugins.json
      port: 24220
    initialDelaySeconds: 30
    periodSeconds: 30
    failureThreshold: 3

  readinessProbe:
    httpGet:
      path: /api/plugins.json
      port: 24220
    initialDelaySeconds: 10
    periodSeconds: 10
```

**监控 DaemonSet 的关键指标：**

```bash
# 1. DaemonSet 状态
kubectl get daemonset -A

# 2. 关注 DESIRED vs READY 的差异
# DESIRED > READY = 有 Pod 不健康
# DESIRED > UP-TO-DATE = 有 Pod 版本旧

# 3. 查看所有不正常的 Pod
kubectl get pods -A --field-selector=status.phase!=Running | grep -E "NAME|daemonset"

# 4. 监控 DaemonSet 的 Kubernetes 指标（Prometheus）
# kube_daemonset_status_desired_number_scheduled
# kube_daemonset_status_current_number_scheduled
# kube_daemonset_status_number_ready
# kube_daemonset_status_number_unavailable
```

## 9.5 镜像版本管理

```yaml
# ❌ 不要用 latest
image: fluent/fluentd:latest

# ✅ 使用精确版本号
image: fluent/fluentd:v1.16.3-1.0

# ✅ 或者使用 digest（最安全，防篡改）
image: fluent/fluentd@sha256:abc123def456...
```

**建议：**

1. **永远不用 `latest`**——你不知道跑的是哪个版本，回滚也没方向
2. **用完整的版本号**——方便追踪和回滚
3. **配置私有镜像仓库**——生产环境不要依赖 Docker Hub
4. **定期更新**——安全补丁不能忘，但要测试

```yaml
# 配置 imagePullPolicy
image: fluent/fluentd:v1.16.3-1.0
imagePullPolicy: IfNotPresent    # 本地有就用本地的
# Always: 每次都拉取（适合用 latest 的场景，但不推荐）
# Never: 从不拉取，必须本地有
```

## 9.6 使用 hostNetwork 的注意事项

很多 DaemonSet 需要使用 `hostNetwork: true`（比如 Node Exporter、Calico），这样 Pod 直接使用主机的网络命名空间，绕过 kube-proxy。但这带来了一些额外的问题：

```yaml
spec:
  template:
    spec:
      hostNetwork: true     # 使用主机网络
      dnsPolicy: ClusterFirstWithHostNet  # 重要！否则 DNS 解析会出问题
```

如果只设置了 `hostNetwork: true` 但没改 `dnsPolicy`，Pod 会使用主机的 `/etc/resolv.conf`，导致无法解析集群内部的 Service 名称（如 `elasticsearch.logging.svc.cluster.local`）。

**`dnsPolicy` 的选择：**

| dnsPolicy | 适用场景 |
|-----------|---------|
| `ClusterFirst` | 默认值，优先用集群 DNS |
| `ClusterFirstWithHostNet` | hostNetwork 时的正确选择 |
| `Default` | 继承节点 DNS 配置 |
| `None` | 自定义 DNS 配置 |

## 9.7 使用 PodSecurityPolicy（PSP）或 Pod Security Standards

K8s 1.25+ 中 PSP 已被移除，替换为 Pod Security Standards（PSS）。如果你的集群启用了 Pod Security Admission，DaemonSet 需要符合对应 namespace 的安全级别。

```yaml
# 在 namespace 上设置 security profile
apiVersion: v1
kind: Namespace
metadata:
  name: kube-system
  labels:
    pod-security.kubernetes.io/enforce: privileged    # kube-system 需要特权
    pod-security.kubernetes.io/audit: privileged
    pod-security.kubernetes.io/warn: privileged
```

对于监控 namespace，可以用更严格的级别：

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
  labels:
    pod-security.kubernetes.io/enforce: baseline      # 基础级别
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

| 级别 | 允许 | 适用场景 |
|------|------|----------|
| **Privileged** | 几乎一切 | kube-system、CNI 插件 |
| **Baseline** | 基本安全 | 监控 Agent、日志收集 |
| **Restricted** | 严格限制 | 业务应用 |

## 9.8 节点维护期间的 DaemonSet 处理

当你需要对节点进行维护（升级内核、更换硬件等）时，需要正确处理 DaemonSet Pod：

```bash
# Step 1：标记节点为不可调度
kubectl cordon node-1
# 此时新的 Pod 不会被调度到 node-1
# 但 DaemonSet Pod 仍然会在 node-1 上运行

# Step 2：驱逐节点上的 Pod
kubectl drain node-1 --ignore-daemonsets --delete-emptydir-data
# --ignore-daemonsets 是必须的！
# 因为 DaemonSet Pod 被删除后会被自动重建
# 如果不忽略，drain 会一直等待

# Step 3：进行维护操作
ssh node-1 'sudo apt update && sudo apt upgrade -y'
ssh node-1 'sudo reboot'

# Step 4：等待节点恢复 Ready
kubectl get nodes -w

# Step 5：解除 cordon
kubectl uncordon node-1
# DaemonSet Pod 会自动在恢复的节点上重新运行
```

> ⚠️ `kubectl drain` 如果不加 `--ignore-daemonsets`，会报错提示有 DaemonSet 管理的 Pod 无法驱逐。这是因为 DaemonSet Pod 删除后会被立刻重建。所以 drain 节点时**必须**加这个参数。

## 9.9 多集群/多环境管理建议

在管理多个 K8s 集群或多个环境时，DaemonSet 的管理也有一些最佳实践：

**使用 Kustomize 管理不同环境的差异：**

```yaml
# base/daemonset.yaml —— 基础配置
# overlays/production/daemonset-patch.yaml —— 生产环境 overlay
# overlays/staging/daemonset-patch.yaml —— 测试环境 overlay
```

```yaml
# overlays/production/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../../base
patches:
  - target:
      kind: DaemonSet
      name: fluentd
    patch: |
      - op: replace
        path: /spec/template/spec/containers/0/resources/limits/memory
        value: 1Gi
      - op: replace
        path: /spec/template/spec/containers/0/image
        value: registry.internal/fluentd:v1.16.3-1.0
```

这种做法可以确保开发/测试/生产环境使用不同的配置，同时保持基础配置的一致性。

---

# 总结

## 核心知识点回顾

| 知识点 | 核心内容 |
|--------|---------|
| **本质** | 确保每个（匹配的）节点上运行一个 Pod |
| **调度** | 不经过 Scheduler（或特殊处理），直接绑定节点 |
| **选择机制** | nodeSelector / nodeAffinity / tolerations |
| **更新策略** | RollingUpdate（默认）/ OnDelete |
| **默认容忍** | 自动容忍常见节点问题（磁盘压力等） |
| **不设 replicas** | 副本数 = 匹配节点数 |
| **典型场景** | 日志、监控、网络插件、存储、安全 |
| **优先级** | 推荐使用 `system-node-critical` |

## 记忆口诀

来一段顺口溜帮大家记住 DaemonSet 的核心特性：

```
DaemonSet，每节点一 Pod，
日志监控网络，全靠它撑住。

不设副本不操心，节点多了自动增，
节点少了自动减，维护零负担。

nodeSelector 定位置，toleration 过污点，
RollingUpdate 慢慢换，OnDelete 手动管。

资源限制要设好，优先级要定得高，
安全权限最小化，生产稳定乐逍遥。

Deployment 管「多少个」，
StatefulSet 管「谁是谁」，
DaemonSet 管「每个都有」，
三大负载各有招！
```

## 下篇预告

好了，到这一篇为止，Kubernetes 的**核心工作负载**我们都搞定了——Deployment、StatefulSet、DaemonSet 三剑客。但还有一个问题没解决：**配置怎么管理？**

你的应用需要数据库连接字符串、API Key、功能开关……这些敏感或非敏感的配置项总不能硬编码在镜像里吧？

下一篇我们聊聊 **ConfigMap & Secret——K8s 的配置管理双剑客**，看看怎么优雅地把配置从代码中分离出来，以及如何安全地管理密码和证书。

---

> 📢 **「从零开始学 Kubernetes」系列持续更新中，关注不迷路！**


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

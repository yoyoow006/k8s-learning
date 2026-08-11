# 声明式 API 与控制循环：K8s 的大脑运行机制

> 本文是「从零开始学 Kubernetes」系列第 6 篇，也是「基础篇」（模块二）的第三篇。前 5 篇我们建立了认知、掌握了核心概念、亲手搭了集群、深入剖析了架构、吃透了 Pod。今天，我们要进入 K8s 设计哲学的核心地带——**声明式 API 与控制循环**。理解了这两个概念，你就真正理解了 K8s 为什么能成为云原生时代的操作系统。

---

## 一、开场：为什么 K8s 要"声明式"？

### 1.1 点餐的艺术

想象你去一家西餐厅吃饭。

**命令式点餐**（Imperative）：

> "厨师，先预热烤箱到 200 度，然后取 300 克牛排，撒盐和黑胡椒，热锅倒橄榄油，每面煎 2 分钟，放进烤箱烤 8 分钟，拿出来静置 3 分钟，切片，摆盘，浇黑椒汁，端上来。"

**声明式点餐**（Declarative）：

> "我要一份五分熟的黑椒牛排。"

两种方式的区别显而易见：命令式告诉厨师**怎么做**，声明式告诉厨师**我要什么**。至于怎么从"生的牛排"变成"五分熟的黑椒牛排"，那是厨师的事——厨师有自己的标准流程，不需要你操心。

K8s 就是那个厨师。你只需要告诉它"我要 3 个 Nginx 副本"，至于怎么从 0 变成 3、中间某个 Pod 挂了怎么恢复、节点宕机了怎么迁移——**K8s 自己搞定**。

### 1.2 命令式的痛点

在 K8s 出现之前，我们怎么部署应用？大概是这样的：

```bash
# Ansible 命令式部署
- name: Pull latest image
  shell: docker pull myapp:v2
- name: Stop old container
  shell: docker stop myapp-v1 && docker rm myapp-v1
- name: Start new container
  shell: docker run -d --name myapp-v2 -p 8080:80 myapp:v2
```

看起来没毛病？但真实生产环境会给你无数"惊喜"：

| 痛点 | 场景 | 后果 |
|------|------|------|
| **非幂等** | 脚本跑一半网络断了，重跑不知道从哪继续 | 要么加大量 `if` 判断，要么手动清理 |
| **状态漂移** | 有人 SSH 上去手动改了配置，容器里跑了不该跑的进程 | 配置漂移，集群变成"雪花服务器" |
| **配置碎片化** | 每个环境一套 Shell 脚本，dev/staging/prod 各写各的 | 环境不一致，"我电脑上能跑" |
| **无法自愈** | 凌晨 3 点容器崩了，没人跑脚本恢复 | 业务中断到天亮 |
| **无法审计** | 谁在什么时候做了什么变更？不知道 | 出了问题无法回溯 |

这些痛点的根源是：**命令式关注的是过程，而不是结果**。每一步操作都是一次性的、脆弱的、不可重复的。

### 1.3 K8s 选择声明式的深层原因

K8s 选择声明式 API，不仅仅是"更好用"这么简单。背后是分布式系统设计的一个根本洞察：

> **在分布式系统中，"命令"是不可靠的，只有"状态"是可靠的。**

网络可能断、节点可能挂、消息可能丢。如果你发一个命令说"启动这个容器"，中间网络断了，你不知道容器到底启没启动。但如果你声明"应该有 3 个副本"，K8s 会持续观察——如果只有 2 个，就再创建 1 个；如果有 4 个，就删掉 1 个；如果节点挂了导致全部丢失，就在其他节点重建。

**声明式 + 控制循环 = 分布式系统的一致性保证**。这不是设计偏好，而是工程必然。

---

## 二、声明式 vs 命令式：彻底搞懂

### 2.1 命令式操作（Imperative）

命令式操作直接告诉 K8s **做什么**：

```bash
# 创建资源
kubectl create -f deployment.yaml

# 替换资源（完全覆盖）
kubectl replace -f deployment.yaml

# 直接编辑
kubectl edit deployment nginx

# 扩缩容
kubectl scale deployment nginx --replicas=5

# 删除
kubectl delete deployment nginx
```

命令式的特点：
- 每个操作是**一次性的**
- 重复执行会报错（`create` 两次报 `AlreadyExists`）
- 操作之间有顺序依赖
- **无法 diff**——你不知道当前状态和期望状态差了什么

### 2.2 声明式操作（Declarative）

声明式操作只告诉 K8s **期望的状态**：

```bash
# 声明期望状态（K8s 自动计算 diff 并应用）
kubectl apply -f deployment.yaml

# 查看将要应用的变更（不实际执行）
kubectl diff -f deployment.yaml
```

声明式的特点：
- **幂等的**——同样的 YAML `apply` 一万次结果都一样
- **可 diff**——K8s 自己对比当前状态和期望状态
- **可版本控制**——YAML 文件直接放 Git，这就是 GitOps 的基础
- **并发安全**——多个人同时 `apply` 不会冲突

### 2.3 本质区别：一图搞懂

```
┌─────────────────── 命令式 ───────────────────┐
│                                                │
│   用户 ──→ "创建 Pod" ──→ K8s API Server       │
│   用户 ──→ "扩到 5 个" ──→ K8s API Server      │
│   用户 ──→ "更新镜像" ──→ K8s API Server        │
│                                                │
│   每步都需要用户决策和干预                        │
│   像遥控器：按一下动一下                          │
└────────────────────────────────────────────────┘

┌─────────────────── 声明式 ───────────────────┐
│                                                │
│   用户 ──→ YAML (期望状态) ──→ K8s API Server  │
│                                    │           │
│                          ┌─────────▼───────┐  │
│                          │   控制循环        │  │
│                          │  自动对比 diff    │  │
│                          │  自动执行 action  │  │
│                          └─────────────────┘  │
│                                                │
│   用户只描述"想要什么"，K8s 自动决定"怎么做"      │
│   像恒温器：设定 26 度，空调自己决定制冷/制热      │
└────────────────────────────────────────────────┘
```

### 2.4 实战对比：同一个 Deployment

先准备一个 Deployment：

```yaml
# nginx-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx-deploy
spec:
  replicas: 3
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      containers:
      - name: nginx
        image: nginx:1.25
        ports:
        - containerPort: 80
```

**命令式流程**：

```bash
# 第一次：创建
kubectl create -f nginx-deployment.yaml
# deployment.apps/nginx-deploy created

# 修改 YAML 把镜像改成 nginx:1.26

# 第二次：更新（不能用 create，必须用 replace）
kubectl replace -f nginx-deployment.yaml
# deployment.apps/nginx-deploy replaced

# 如果中间有人 kubectl edit 改过，replace 会用你的 YAML 完全覆盖
# 他的修改全丢了！
```

**声明式流程**：

```bash
# 第一次：创建（如果不存在）
kubectl apply -f nginx-deployment.yaml
# deployment.apps/nginx-deploy created

# 修改 YAML 把镜像改成 nginx:1.26

# 第二次：智能更新（自动 diff）
kubectl apply -f nginx-deployment.yaml
# deployment.apps/nginx-deploy configured

# 如果中间有人 kubectl edit 改过（比如加了 annotation）
# apply 会保留他的修改，只更新你改的部分！
```

> ⚠️ **生产环境强烈建议统一使用 `kubectl apply`**，混用 `create/replace/apply` 会导致 `last-applied-configuration` annotation 丢失，行为不可预测。

### 2.5 `kubectl apply` 的底层原理

`kubectl apply` 不是魔法，它的工作原理分两步：

#### 第一步：客户端对比（Client-Side Apply，传统方式）

```
1. 读取本地 YAML 文件（期望状态）
2. 从 K8s API 读取当前资源对象
3. 从 annotation `kubectl.kubernetes.io/last-applied-configuration` 读取上次 apply 的状态
4. 三方对比：当前状态 vs 上次 apply vs 本次 apply
5. 计算出需要变更的字段
6. 发送 PATCH 请求到 API Server
```

```
┌─────────────────────────────────────────────────────────┐
│              kubectl apply 工作流程                       │
│                                                          │
│   本地 YAML          last-applied          当前资源       │
│   (本次期望)         (上次期望)            (实际状态)     │
│       │                  │                    │           │
│       └────────┬─────────┘                    │           │
│                │                              │           │
│         三方 Diff 计算                          │           │
│                │                              │           │
│       ┌────────▼────────┐                     │           │
│       │  变更的字段列表   │                     │           │
│       └────────┬────────┘                     │           │
│                │                              │           │
│       ┌────────▼──────────────────────────────▼──┐       │
│       │   PATCH 请求（只更新变化的字段）            │       │
│       └──────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────┘
```

#### 第二步：服务端对比（Server-Side Apply，推荐方式）

K8s 1.18+ 引入了 Server-Side Apply（SSA），把 diff 计算从客户端移到了服务端：

```bash
# 启用 Server-Side Apply
kubectl apply -f nginx-deployment.yaml --server-side
```

SSA 的优势：
- **字段所有权管理**——多个 controller/用户可以管理同一个资源的不同字段，互不冲突
- **不再依赖 annotation**——不往资源里塞巨大的 `last-applied-configuration`
- **并发安全**——多个 `apply` 同时执行也不会互相覆盖

> 💡 **总结**：Client-Side Apply 是 `kubectl` 在本地算 diff，Server-Side Apply 是 API Server 在服务端算 diff。**新项目推荐 SSA**，省心且更安全。

---

## 三、控制循环（Control Loop）：K8s 的心脏

### 3.1 恒温器类比

你家空调是怎么工作的？

1. 你在遥控器上设定 **26 度**（Desired State，期望状态）
2. 空调里的温度传感器检测当前室温是 **30 度**（Current State，当前状态）
3. 空调的控制器计算差值：30 - 26 = **+4 度**（Diff，偏差）
4. 控制器决定：**开制冷**（Action，执行动作）
5. 一段时间后，室温降到 **26 度**，偏差为 0，空调降低功率或待机
6. 如果有人开窗导致室温又升到 **28 度**，偏差再次出现，空调自动恢复制冷

这个过程会**无限循环**，所以叫"控制循环"。关键特征：
- **持续运行**——不是一次性的，而是一直在监控
- **基于偏差驱动**——没有偏差就不动，有偏差就纠正
- **自愈能力**——不管是什么原因导致的状态偏移，都会被纠正

K8s 中的每个 Controller 都是这样一个"恒温器"。

### 3.2 Reconcile（协调循环）：K8s 最核心的模式

K8s 的控制循环有一个专业名字：**Reconcile Loop**（协调循环）。它的伪代码极其简单：

```go
// 伪代码：每个 Controller 的核心逻辑
func Reconcile(resource) {
    // 1. 读取期望状态（Spec）
    desired := resource.Spec
    
    // 2. 观察当前状态（Status）
    current := observe(resource)
    
    // 3. 计算差异
    diff := desired - current
    
    // 4. 执行动作，消除差异
    if diff != nil {
        takeAction(diff)
    }
    
    // 5. 更新状态
    updateStatus(resource)
}
```

就这么简单。**所有** K8s Controller——Deployment Controller、ReplicaSet Controller、StatefulSet Controller、Job Controller——本质上都在跑这个循环。

### 3.3 期望状态 → 当前状态 → 差异 → 动作

```
┌─────────────────────────────────────────────────────────────┐
│                    控制循环工作流程                            │
│                                                              │
│   ┌──────────┐                                               │
│   │ 期望状态  │  replicas: 3, image: nginx:1.26              │
│   │  (Spec)  │  （用户通过 YAML 声明）                        │
│   └────┬─────┘                                               │
│        │                                                     │
│        ▼                                                     │
│   ┌──────────┐     ┌──────────────┐                          │
│   │  对比 Diff │◄────│  当前状态     │                        │
│   │          │     │  (Status)    │                          │
│   └────┬─────┘     │  running: 2  │                          │
│        │           │  image: 1.25 │                          │
│        ▼           └──────────────┘                          │
│   ┌──────────────────────────┐                               │
│   │       执行动作 (Action)    │                              │
│   │                          │                               │
│   │  • 创建 1 个新 Pod        │  ← replicas 不够              │
│   │  • 滚动更新镜像版本       │  ← image 不一致               │
│   │  • 删除多余 Pod           │  ← replicas 过多              │
│   └──────────────────────────┘                               │
│        │                                                     │
│        ▼                                                     │
│   重新观察 ──────────────→ 下一轮 Reconcile                   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 3.4 每个资源都有自己的 Controller

K8s 中内置了大量 Controller，每个负责一种资源：

| Controller | 负责资源 | 核心职责 |
|-----------|---------|---------|
| **Deployment Controller** | Deployment | 管理 ReplicaSet 的滚动更新和回滚 |
| **ReplicaSet Controller** | ReplicaSet | 维护 Pod 副本数量 |
| **Node Controller** | Node | 监控节点健康状态，处理节点故障 |
| **Job Controller** | Job | 管理一次性任务，确保成功完成 |
| **CronJob Controller** | CronJob | 定时创建 Job |
| **Endpoints Controller** | Endpoints | 维护 Service 和 Pod 的映射关系 |
| **Namespace Controller** | Namespace | 管理 Namespace 的生命周期 |
| **ServiceAccount Controller** | ServiceAccount | 为新 Namespace 创建默认 ServiceAccount |

它们全部运行在 **kube-controller-manager** 这个组件中。回顾一下第 4 篇架构文章里的那张图——kube-controller-manager 就是"大脑中的大脑"。

### 3.5 Controller 的分类

```
K8s Controller
├── 内置 Controller（kube-controller-manager）
│   ├── Deployment Controller
│   ├── ReplicaSet Controller
│   ├── StatefulSet Controller
│   ├── DaemonSet Controller
│   ├── Job / CronJob Controller
│   ├── Node Controller
│   ├── Namespace Controller
│   └── ... （约 30+ 个内置 Controller）
│
└── 自定义 Controller（Operator 模式）
    ├── Prometheus Operator
    ├── Strimzi（Kafka Operator）
    ├── TiDB Operator
    ├── RabbitMQ Cluster Operator
    └── ... （社区贡献，数百个）
```

内置 Controller 满足通用需求，自定义 Controller（Operator）满足特定领域的需求。后文会详细讲 Operator。

---

## 四、深入 Reconcile：从观察到执行

### 4.1 Watch 机制：K8s 的"千里眼"

Reconcile 要工作，首先得能"看到"状态变化。K8s 使用了一套高效的监听机制：

```
┌─────────────────────────────────────────────────────────────┐
│                  List-Watch 机制                              │
│                                                              │
│   Controller                      API Server                 │
│      │                                │                      │
│      │──── LIST (全量获取) ──────────►│                      │
│      │◄─── 返回所有 Pod ─────────────│                      │
│      │                                │                      │
│      │──── WATCH (增量监听) ─────────►│                      │
│      │                                │                      │
│      │     ┌── ADD event ────────────►│                      │
│      │◄────┤                          │                      │
│      │     ├── UPDATE event ─────────►│                      │
│      │◄────┤                          │                      │
│      │     ├── DELETE event ─────────►│                      │
│      │◄────┘                          │                      │
│      │                                │                      │
│      │  （Watch 长连接，持续推送变更）    │                      │
└─────────────────────────────────────────────────────────────┘
```

这个机制分两步：

1. **List（全量）**——Controller 启动时，先调用 API 获取所有资源的完整列表
2. **Watch（增量）**——然后建立长连接，监听后续的变更事件（ADD / UPDATE / DELETE）

这样做的好处是：不需要轮询。API Server 主动推送变更，效率极高。

### 4.2 Informer 和 DeltaFIFO：Controller 的数据管道

Controller 内部的数据流是这样的：

```
API Server
    │
    │  List + Watch
    ▼
┌──────────────────────────────────────────────┐
│              Reflector                        │
│  负责 List-Watch，把事件转换为对象              │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│              DeltaFIFO                        │
│  一个增量队列，存储变更事件                      │
│  (ADD/UPDATE/DELETE + 对象)                    │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│              Informer                         │
│  从 DeltaFIFO 消费事件，维护本地缓存             │
│  (Store: resource → runtime.Object)           │
│  同时触发事件回调函数                            │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│         Controller Reconcile 逻辑              │
│  OnAdd / OnUpdate / OnDelete 回调              │
│  → 将对象加入工作队列（WorkQueue）              │
│  → Worker 从队列取出 → 执行 Reconcile          │
└──────────────────────────────────────────────┘
```

关键组件解释：

- **Reflector**：List-Watch 的封装器，负责从 API Server 获取数据
- **DeltaFIFO**：增量队列，保证事件有序、不丢
- **Informer**：事件分发器 + 本地缓存，避免反复请求 API Server
- **WorkQueue**：速率受限的工作队列，Worker 从这里取任务执行 Reconcile

> 💡 **为什么需要本地缓存？** 如果每次 Reconcile 都要调 API Server 查状态，API Server 会成为性能瓶颈。Informer 的本地缓存让 Controller 可以在内存中快速查询，只在状态变化时才触发 Reconcile。

### 4.3 一个 Deployment 创建的完整 Reconcile 链路

当你 `kubectl apply -f nginx-deployment.yaml` 时，背后发生了什么？

```
用户          kubectl        API Server      etcd          Deployment       ReplicaSet       Pod
  │              │              │            │            Controller        Controller     创建
  │              │              │            │               │                │            │
  │  apply YAML  │              │            │               │                │            │
  │─────────────►│   POST       │            │               │                │            │
  │              │─────────────►│   写入     │               │                │            │
  │              │              │───────────►│               │                │            │
  │              │              │            │               │                │            │
  │              │              │   Watch 事件触发             │                │            │
  │              │              │            │               │                │            │
  │              │              │◄───────────│  ADD event    │                │            │
  │              │              │───────────────────────────►│                │            │
  │              │              │            │               │                │            │
  │              │              │            │   Reconcile:  │                │            │
  │              │              │            │   创建 RS     │                │            │
  │              │              │            │               │──────────────►│            │
  │              │              │            │               │   POST RS     │            │
  │              │              │◄───────────────────────────────────────────│            │
  │              │              │──► etcd 写入                               │            │
  │              │              │            │               │                │            │
  │              │              │            │               │   Watch 事件触发              │
  │              │              │            │               │                │            │
  │              │              │◄───────────│               │   ADD event    │            │
  │              │              │───────────────────────────────────────────►│            │
  │              │              │            │               │                │            │
  │              │              │            │               │   Reconcile:   │            │
  │              │              │            │               │   创建 Pod     │            │
  │              │              │            │               │                │──────────►│
  │              │              │            │               │                │  POST Pod │
  │              │              │◄───────────│               │                │            │
  │              │              │──► etcd 写入                               │            │
  │              │              │            │               │                │            │
  │              │              │            │               │                │  调度器分配 │
  │              │              │            │               │                │  节点      │
  │              │              │            │               │                │            │
  │              │              │            │               │                │  kubelet   │
  │              │              │            │               │                │  拉镜像    │
  │              │              │            │               │                │  启动容器  │
  │              │              │            │               │                │            │
  │  ✓ 3 个 Nginx Pod Running   │            │               │                │            │
```

整个流程拆解：

1. **kubectl** 读取 YAML → 发送 POST 请求到 API Server
2. **API Server** 验证、准入控制 → 写入 etcd
3. **Deployment Controller** 收到 Watch 事件 → Reconcile → 创建 ReplicaSet
4. **ReplicaSet Controller** 收到 Watch 事件 → Reconcile → 创建 3 个 Pod
5. **Scheduler** 为 Pod 分配节点
6. **Kubelet** 拉镜像、启动容器
7. Pod 变为 Running → Status 更新 → 各级 Controller 确认状态一致 → Reconcile 完成

一个简单的 `kubectl apply`，背后是多个 Controller 层层接力完成的工作！

### 4.4 Level-Triggered vs Edge-Triggered

这是理解 K8s 控制循环的一个关键概念。

**Edge-Triggered（边缘触发）**：只在状态变化的瞬间触发。如果事件被错过了，就永远不会被处理。

```
状态变化：  ──▼──────────────▼─────
事件触发：    ↑               ↑
          收到事件         收到事件
          （错过了就没了）
```

**Level-Triggered（电平触发）**：只要状态不一致，就持续触发。即使错过了一次事件，下一轮循环仍然会发现差异并处理。

```
期望：    ────────────────────────────
实际：    ──▼───────────▲─────────────
          不一致        恢复
触发：    ████████████░░░░░░░░░░░░░░░
          持续触发直到   不再触发
          状态一致
```

K8s 选择的是 **Level-Triggered**。这意味着：

- 事件丢了？没关系，下次 List 全量数据时会发现差异
- Controller 重启了？没关系，启动时 List 全量数据，对比 etcd 中的期望状态
- 网络抖动了？没关系，恢复后继续 Reconcile

> 💡 **这是 K8s 高可靠性的根基之一**。Level-Triggered + 声明式 API = 不管发生什么，系统最终都会收敛到期望状态。

### 4.5 Reconcile 的幂等性设计

幂等性意味着：**同一个 Reconcile 操作，执行一次和执行多次的效果相同**。

为什么幂等性重要？因为在分布式系统中，事件可能重复：
- 网络抖动导致 Watch 重连 → 重连后 List 会重新发送所有事件
- Controller 重启 → 启动时全量 List，所有资源都触发一次 Reconcile
- 手动重试 → 同一个对象可能被 Reconcile 多次

幂等性的实现原则：

```go
// ❌ 非幂等的逻辑（不要这样做）
func Reconcile(pod) {
    // 假设 Pod 不存在，直接创建
    createPod(pod)  // 如果被调用两次，第二次会报错 AlreadyExists
}

// ✅ 幂等的逻辑（正确做法）
func Reconcile(pod) {
    // 先查询当前状态
    existing := getPod(pod.Name)
    if existing == nil {
        // 确实不存在，才创建
        createPod(pod)
    } else if existing.Spec != pod.Spec {
        // 存在但规格不一致，更新
        updatePod(pod)
    }
    // else: 状态一致，什么都不做
}
```

关键思路：**永远基于当前状态做决策，而不是基于"假设"**。这也是为什么 Reconcile 逻辑里不需要复杂的 `if-else`——它永远是"观察 → 对比 → 行动"的三步曲。

---

## 五、CRD：扩展 K8s 的能力

### 5.1 为什么 K8s 需要可扩展？

K8s 内置了 Pod、Service、Deployment 这些通用资源，但真实世界的需求远不止于此：

- **数据库团队**想要管理 MySQL 集群——主从复制、备份恢复、版本升级
- **消息队列团队**想要管理 Kafka 集群——Topic 管理、分区均衡、Broker 扩缩容
- **监控团队**想要管理 Prometheus 实例——告警规则、采集配置、存储生命周期

如果每个需求都要 K8s 官方加资源类型，那 K8s 的代码仓库会膨胀到不可维护。所以 K8s 提供了一种机制让你自己定义资源：**CRD（Custom Resource Definition）**。

> 🏗️ 类比：K8s 内置资源（Pod、Service...）是"标准件"，CRD 是"定制件"。就像乐高的标准砖块可以搭房子，但你也可以自己做一个特殊形状的砖块来满足特定需求。

### 5.2 CRD 是什么？

CRD 本质上是一份 **Schema 定义**，告诉 K8s API Server：

> "我现在有一种新资源叫 `Database`，它的结构长这样，请帮我管理它的 CRUD。"

定义了 CRD 之后，你就可以像使用 Pod、Service 一样使用自定义资源：

```bash
kubectl get databases
kubectl describe database my-mysql
kubectl apply -f my-database.yaml
```

### 5.3 CRD 定义实战：创建一个 Database 资源

#### 第一步：定义 CRD

```yaml
# crd-database.yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  # CRD 的名称必须是 <plural>.<group> 的格式
  name: databases.dev.example.com
spec:
  # API Group
  group: dev.example.com
  # API 版本
  versions:
  - name: v1alpha1
    served: true       # 是否通过 API 暴露
    storage: true      # 是否作为存储版本（只能有一个）
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            properties:
              engine:
                type: string
                enum: ["mysql", "postgresql", "redis"]
              version:
                type: string
              replicas:
                type: integer
                minimum: 1
                maximum: 10
              storage:
                type: object
                properties:
                  size:
                    type: string       # 如 "10Gi"
                  storageClassName:
                    type: string
              backup:
                type: object
                properties:
                  enabled:
                    type: boolean
                  schedule:
                    type: string       # Cron 表达式
                  retention:
                    type: string       # 如 "7d"
          status:
            type: object
            properties:
              phase:
                type: string
              readyReplicas:
                type: integer
              conditions:
                type: array
                items:
                  type: object
                  properties:
                    type:
                      type: string
                    status:
                      type: string
                    message:
                      type: string
  # 资源的作用域
  scope: Namespaced    # Namespaced 或 Cluster
  names:
    plural: databases          # 复数名：kubectl get databases
    singular: database         # 单数名
    kind: Database             # YAML 中的 kind
    shortNames:                # 简写：kubectl get db
    - db
```

#### 第二步：创建 CRD

```bash
kubectl apply -f crd-database.yaml
# customresourcedefinition.apiextensions.k8s.io/databases.dev.example.com created
```

#### 第三步：验证 CRD 已注册

```bash
kubectl get crd databases.dev.example.com
# NAME                              CREATED AT
# databases.dev.example.com         2024-01-15T10:30:00Z

# 查看支持的 API 资源
kubectl api-resources | grep database
# databases   db   dev.example.com/v1alpha1   true   Database
```

#### 第四步：使用自定义资源

```yaml
# my-database.yaml
apiVersion: dev.example.com/v1alpha1
kind: Database
metadata:
  name: my-mysql
  namespace: default
spec:
  engine: mysql
  version: "8.0"
  replicas: 3
  storage:
    size: 50Gi
    storageClassName: standard
  backup:
    enabled: true
    schedule: "0 2 * * *"       # 每天凌晨 2 点备份
    retention: "7d"
```

```bash
kubectl apply -f my-database.yaml
# database.dev.example.com/my-mysql created

kubectl get databases
# NAME        ENGINE   VERSION   REPLICAS   PHASE
# my-mysql    mysql    8.0       3          Pending

kubectl describe database my-mysql
# 可以看到完整的 Spec 和 Status
```

> ⚠️ **CRD 只是定义了数据的 Schema，不会自动创建真正的数据库！** CRD + Controller 才是完整的解决方案。光有 CRD，资源对象只是在 etcd 里存了一条数据，不会产生任何实际效果。

### 5.4 CRD + Controller = Operator 模式

Operator 模式是 CoreOS（后被 Red Hat 收购）在 2016 年提出的概念：

> **Operator = CRD（自定义资源） + Controller（自定义控制器） + 领域知识**

```
┌────────────────────────────────────────────────────────────┐
│                    Operator 模式                            │
│                                                             │
│   ┌─────────────┐          ┌───────────────────────────┐  │
│   │    CRD       │          │     Controller            │  │
│   │             │          │                           │  │
│   │  定义"什么"  │          │  实现"怎么做"              │  │
│   │             │          │                           │  │
│   │  • 资源名称  │          │  • 监听 CRD 资源变化       │  │
│   │  • 字段 Schema│         │  • 执行 Reconcile 逻辑    │  │
│   │  • 验证规则  │          │  • 创建/管理底层资源       │  │
│   │  • 打印列    │          │  • 处理故障恢复            │  │
│   └─────────────┘          └───────────────────────────┘  │
│                                                             │
│   加上领域知识：                                             │
│   • MySQL Operator 知道怎么搭建主从复制                      │
│   • Kafka Operator 知道怎么做分区重平衡                      │
│   • Prometheus Operator 知道怎么管理采集配置                 │
│                                                             │
│   = 一个特定领域的自动化运维专家                              │
└────────────────────────────────────────────────────────────┘
```

### 5.5 真实 Operator 案例

#### Prometheus Operator

```yaml
# 只需要声明"我要一个 Prometheus 实例"
apiVersion: monitoring.coreos.com/v1
kind: Prometheus
metadata:
  name: prometheus-main
spec:
  replicas: 2
  version: v2.48.0
  resources:
    requests:
      memory: 2Gi
  serviceAccountName: prometheus
  serviceMonitorSelector:
    matchLabels:
      team: frontend
  storage:
    volumeClaimTemplate:
      spec:
        resources:
          requests:
            storage: 50Gi
```

Prometheus Operator 的 Controller 看到 this resource 后，会自动：
- 创建 StatefulSet 运行 Prometheus
- 创建 ConfigMap 生成采集配置
- 创建 Service 暴露端口
- 持续监控 ServiceMonitor 变更并热重载配置

#### Strimzi（Kafka Operator）

```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: my-cluster
spec:
  kafka:
    replicas: 3
    version: 3.6.0
    storage:
      type: persistent-claim
      size: 100Gi
    listeners:
    - name: plain
      port: 9092
      type: internal
      tls: false
  zookeeper:
    replicas: 3
    storage:
      type: persistent-claim
      size: 10Gi
```

Strimzi Operator 会自动：
- 部署 Kafka Broker 集群 + ZooKeeper 集群
- 配置 Pod 反亲和性保证高可用
- 处理 Broker 扩缩容和分区重平衡
- 管理 TLS 证书和认证配置
- 监控集群健康并自动恢复故障

> 💡 **Operator 的核心价值**：把人类运维专家的经验编码成软件。以前需要 DBA 半夜爬起来处理的数据库故障，现在 Operator 自动完成。这就是"基础设施即代码"的终极形态。

---

## 六、声明式 API 的设计哲学

### 6.1 API 优先设计（API-First）

K8s 的每个功能都是从 API 开始设计的：

```
传统方式：先写代码实现功能 → 再暴露 API
K8s 方式：先设计 API（资源对象） → 再实现 Controller 逻辑
```

这意味着：
- **API 是契约**——一旦发布就不能随意变更
- **Controller 是实现细节**——可以替换、升级、甚至用不同语言重写
- **用户只和 API 交互**——不需要关心背后是哪个 Controller 在工作

### 6.2 资源对象的 Schema 验证

K8s API Server 对所有资源进行严格的 Schema 验证：

```yaml
# Deployment 的 Schema 片段
spec:
  replicas: 3           # 必须是整数
  selector:             # 必填
    matchLabels:
      app: nginx
  template:             # 必填，必须是合法的 Pod Template
    spec:
      containers:
      - name: nginx
        image: nginx    # 必填
        ports:
        - containerPort: 80  # 必须是 1-65535 的整数
```

验证分三层：

1. **Schema 验证**——字段类型、必填项、取值范围
2. **Admission Controller**——业务规则验证（如资源配额、安全策略）
3. **Webhook**——自定义验证逻辑

```bash
# 故意提交一个非法 YAML
kubectl apply -f bad-deployment.yaml
# Error from server (BadRequest): error when creating "bad-deployment.yaml":
# Deployment in version "v1" cannot be handled as a Deployment:
# json: unknown field "replica"  # 拼写错误，应该是 replicas

# 数值范围错误
# The Deployment "nginx" is invalid: spec.replicas: Invalid value: -1:
# must be greater than or equal to 0
```

### 6.3 版本管理：v1alpha1 → v1beta1 → v1

K8s 的 API 版本遵循严格的升级路径：

```
v1alpha1 → v1beta1 → v1
（实验性）  （预发布）  （稳定）
```

| 阶段 | 含义 | 兼容性承诺 |
|------|------|-----------|
| **v1alpha1** | 早期实验，随时可能变更 | ❌ 无承诺，不要用于生产 |
| **v1beta1** | 功能基本确定，API 可能微调 | ⚠️ 尽量兼容，但不保证 |
| **v1** | 稳定版本，长期维护 | ✅ 严格向后兼容 |

一个真实的版本演进案例：

```bash
# 查看 Ingress 资源的版本演进
kubectl api-resources | grep ingress
# ingressclasses   networking.k8s.io/v1       false   IngressClass
# ingresses   ing   networking.k8s.io/v1       true    Ingress

# 历史：
# K8s 1.1  → extensions/v1beta1 (Ingress 首次引入)
# K8s 1.14 → networking.k8s.io/v1beta1 (迁移到独立 API Group)
# K8s 1.19 → networking.k8s.io/v1 (GA，正式稳定)
```

> ⚠️ **版本迁移是渐进式的**。K8s 使用 Conversion Webhook 把不同版本的 API 自动转换，用户可以使用 v1beta1 提交，但 etcd 里存储的是 v1 格式。

### 6.4 Status vs Spec 的分离

每个 K8s 资源都清晰地分为两半：

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx-deploy
spec:                    # ← 期望状态（用户写入）
  replicas: 3
  selector:
    matchLabels:
      app: nginx
  template:
    spec:
      containers:
      - name: nginx
        image: nginx:1.26
status:                  # ← 实际状态（系统写入）
  replicas: 3
  updatedReplicas: 3
  readyReplicas: 3
  availableReplicas: 3
  conditions:
  - type: Progressing
    status: "True"
    reason: NewReplicaSetAvailable
  - type: Available
    status: "True"
```

关键原则：

| 维度 | Spec | Status |
|------|------|--------|
| **谁写入** | 用户（通过 YAML） | Controller（系统自动维护） |
| **含义** | 我想要什么 | 实际是什么 |
| **持久化** | 存入 etcd | 存入 etcd |
| **API 路径** | `PUT /spec` | 禁止用户直接写 `status`（通过 `/status` 子资源） |

这种分离的好处：
- **关注点分离**——用户不需要关心实现细节
- **可观测性**——通过对比 Spec 和 Status 就能知道系统是否健康
- **自动化基础**——Controller 只需要读取 Spec、更新 Status

### 6.5 为什么不用传统 RESTful CRUD？

传统 RESTful 的 CRUD：

```
POST   /pods          → 创建 Pod
GET    /pods/:id      → 读取 Pod
PUT    /pods/:id      → 更新 Pod（全量替换）
PATCH  /pods/:id      → 部分更新 Pod
DELETE /pods/:id      → 删除 Pod
```

K8s 的 API 看起来也是 RESTful 的，但有一个根本区别：**语义不同**。

| 操作 | 传统 RESTful | K8s 声明式 |
|------|-------------|-----------|
| PUT | 替换整个资源 | ❌ 不直接暴露 |
| PATCH | 部分更新字段 | 用于 `apply` 的 diff 更新 |
| POST | 创建（重复报错） | 创建（但推荐用 `apply`） |
| DELETE | 删除 | 删除（但 Controller 可能重建） |

最关键的差异：**传统 CRUD 是命令式的"你让我做什么我就做什么"，K8s API 是声明式的"你告诉我你想要什么，我来决定怎么做"**。

---

## 七、实战：手写一个完整的 CRD + 简单 Controller

终于到动手环节了！我们来用 kubebuilder 构建一个完整的 Operator——一个管理 `WebApp` 资源的 Controller，它会自动创建 Deployment + Service。

### 7.1 环境准备

```bash
# 安装 kubebuilder
curl -L -o kubebuilder https://go.kubebuilder.io/dl/latest/$(go env GOOS)/$(go env GOARCH)
chmod +x kubebuilder
mv kubebuilder /usr/local/bin/

# 验证安装
kubebuilder version
# Version: main.version{KubeBuilderVersion:"3.14.2"...

# 安装 Go（如果还没有）
# 需要 Go 1.21+
go version
```

### 7.2 初始化项目

```bash
# 创建项目目录
mkdir webapp-operator
cd webapp-operator

# 初始化 kubebuilder 项目
kubebuilder init \
  --domain example.com \
  --repo example.com/webapp-operator

# 项目结构
# .
# ├── Dockerfile
# ├── Makefile
# ├── PROJECT
# ├── cmd/
# │   └── main.go          # 入口文件
# ├── config/
# │   ├── crd/             # CRD 的 YAML 清单
# │   ├── rbac/            # RBAC 权限配置
# │   ├── manager/         # Controller 部署配置
# │   └── samples/         # 示例资源
# ├── go.mod
# ├── go.sum
# └── hack/
```

### 7.3 创建 API（CRD + Controller）

```bash
# 创建 WebApp 资源和对应的 Controller
kubebuilder create api \
  --group apps \
  --version v1alpha1 \
  --kind WebApp

# Create Resource [y/n]
y
# Create Controller [y/n]
y
```

这会生成两个关键文件：

```
api/v1alpha1/webapp_types.go   # CRD 的 Schema 定义
internal/controller/webapp_controller.go  # Reconcile 逻辑
```

### 7.4 定义 CRD Schema

编辑 `api/v1alpha1/webapp_types.go`：

```go
package v1alpha1

import (
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
)

// WebAppSpec 定义期望状态
type WebAppSpec struct {
	// 镜像地址
	Image string `json:"image"`
	// 副本数
	// +kubebuilder:default=1
	// +kubebuilder:validation:Minimum=1
	// +kubebuilder:validation:Maximum=10
	Replicas *int32 `json:"replicas"`
	// 服务端口
	// +kubebuilder:default=80
	Port *int32 `json:"port,omitempty"`
}

// WebAppStatus 定义实际状态
type WebAppStatus struct {
	// 可用的副本数
	ReadyReplicas int32 `json:"readyReplicas,omitempty"`
	// 当前条件
	Conditions []metav1.Condition `json:"conditions,omitempty"`
}

// +kubebuilder:object:root=true
// +kubebuilder:subresource:status
// +kubebuilder:printcolumn:name="Image",type=string,JSONPath=`.spec.image`
// +kubebuilder:printcolumn:name="Replicas",type=integer,JSONPath=`.spec.replicas`
// +kubebuilder:printcolumn:name="Ready",type=integer,JSONPath=`.status.readyReplicas`

// WebApp 是自定义资源的定义
type WebApp struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`

	Spec   WebAppSpec   `json:"spec,omitempty"`
	Status WebAppStatus `json:"status,omitempty"`
}

// +kubebuilder:object:root=true

// WebAppList 是 WebApp 的列表
type WebAppList struct {
	metav1.TypeMeta `json:",inline"`
	metav1.ListMeta `json:"metadata,omitempty"`
	Items           []WebApp `json:"items"`
}

func init() {
	SchemeBuilder.Register(&WebApp{}, &WebAppList{})
}
```

> 💡 注意那些 `+kubebuilder:` 注释——它们是 kubebuilder 的 marker，用来生成 CRD 验证规则、打印列等配置。

### 7.5 实现 Reconcile 逻辑

编辑 `internal/controller/webapp_controller.go`：

```go
package controller

import (
	"context"
	"fmt"

	appsv1 "k8s.io/api/apps/v1"
	corev1 "k8s.io/api/core/v1"
	"k8s.io/apimachinery/pkg/api/errors"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/types"
	"k8s.io/apimachinery/pkg/util/intstr"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/log"

	appsv1alpha1 "example.com/webapp-operator/api/v1alpha1"
)

// WebAppReconciler 是 WebApp 的 Controller
type WebAppReconciler struct {
	client.Client
	Scheme *runtime.Scheme
}

// +kubebuilder:rbac:groups=apps.example.com,resources=webapps,verbs=get;list;watch;create;update;patch;delete
// +kubebuilder:rbac:groups=apps.example.com,resources=webapps/status,verbs=get;update;patch
// +kubebuilder:rbac:groups=apps,resources=deployments,verbs=get;list;watch;create;update;patch;delete
// +kubebuilder:rbac:groups=core,resources=services,verbs=get;list;watch;create;update;patch;delete

func (r *WebAppReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
	logger := log.FromContext(ctx)

	// 1. 获取 WebApp 资源（期望状态）
	var webapp appsv1alpha1.WebApp
	if err := r.Get(ctx, req.NamespacedName, &webapp); err != nil {
		if errors.IsNotFound(err) {
			// 资源被删除了，不需要做任何事
			logger.Info("WebApp resource not found, ignoring")
			return ctrl.Result{}, nil
		}
		return ctrl.Result{}, err
	}

	// 2. 确保 Deployment 存在
	deployment := r.constructDeployment(&webapp)
	existingDeployment := &appsv1.Deployment{}
	err := r.Get(ctx, types.NamespacedName{
		Name:      deployment.Name,
		Namespace: deployment.Namespace,
	}, existingDeployment)

	if errors.IsNotFound(err) {
		// Deployment 不存在，创建
		logger.Info("Creating Deployment", "name", deployment.Name)
		if err := r.Create(ctx, deployment); err != nil {
			logger.Error(err, "Failed to create Deployment")
			return ctrl.Result{}, err
		}
	} else if err != nil {
		return ctrl.Result{}, err
	} else {
		// Deployment 已存在，检查是否需要更新
		if *existingDeployment.Spec.Replicas != *webapp.Spec.Replicas ||
			existingDeployment.Spec.Template.Spec.Containers[0].Image != webapp.Spec.Image {
			logger.Info("Updating Deployment", "name", deployment.Name)
			existingDeployment.Spec.Replicas = webapp.Spec.Replicas
			existingDeployment.Spec.Template.Spec.Containers[0].Image = webapp.Spec.Image
			if err := r.Update(ctx, existingDeployment); err != nil {
				return ctrl.Result{}, err
			}
		}
	}

	// 3. 确保 Service 存在
	service := r.constructService(&webapp)
	existingService := &corev1.Service{}
	err = r.Get(ctx, types.NamespacedName{
		Name:      service.Name,
		Namespace: service.Namespace,
	}, existingService)

	if errors.IsNotFound(err) {
		logger.Info("Creating Service", "name", service.Name)
		if err := r.Create(ctx, service); err != nil {
			return ctrl.Result{}, err
		}
	} else if err != nil {
		return ctrl.Result{}, err
	}

	// 4. 更新 WebApp 的 Status
	if err := r.updateStatus(ctx, &webapp, existingDeployment); err != nil {
		return ctrl.Result{}, err
	}

	return ctrl.Result{}, nil
}

// 构建 Deployment 对象
func (r *WebAppReconciler) constructDeployment(webapp *appsv1alpha1.WebApp) *appsv1.Deployment {
	labels := map[string]string{
		"app":  webapp.Name,
		"kind": "webapp",
	}
	return &appsv1.Deployment{
		ObjectMeta: metav1.ObjectMeta{
			Name:      webapp.Name,
			Namespace: webapp.Namespace,
			// 设置 OwnerReference，WebApp 删除时自动清理 Deployment
			OwnerReferences: []metav1.OwnerReference{
				{
					APIVersion: webapp.APIVersion,
					Kind:       webapp.Kind,
					Name:       webapp.Name,
					UID:        webapp.UID,
					Controller: ptrTo(true),
				},
			},
		},
		Spec: appsv1.DeploymentSpec{
			Replicas: webapp.Spec.Replicas,
			Selector: &metav1.LabelSelector{
				MatchLabels: labels,
			},
			Template: corev1.PodTemplateSpec{
				ObjectMeta: metav1.ObjectMeta{Labels: labels},
				Spec: corev1.PodSpec{
					Containers: []corev1.Container{{
						Name:  "web",
						Image: webapp.Spec.Image,
						Ports: []corev1.ContainerPort{{
							ContainerPort: *webapp.Spec.Port,
						}},
					}},
				},
			},
		},
	}
}

// 构建 Service 对象
func (r *WebAppReconciler) constructService(webapp *appsv1alpha1.WebApp) *corev1.Service {
	labels := map[string]string{
		"app":  webapp.Name,
		"kind": "webapp",
	}
	return &corev1.Service{
		ObjectMeta: metav1.ObjectMeta{
			Name:      webapp.Name + "-svc",
			Namespace: webapp.Namespace,
			OwnerReferences: []metav1.OwnerReference{
				{
					APIVersion: webapp.APIVersion,
					Kind:       webapp.Kind,
					Name:       webapp.Name,
					UID:        webapp.UID,
					Controller: ptrTo(true),
				},
			},
		},
		Spec: corev1.ServiceSpec{
			Selector: labels,
			Ports: []corev1.ServicePort{{
				Port:       80,
				TargetPort: intstr.FromInt(int(*webapp.Spec.Port)),
			}},
		},
	}
}

// 更新 Status
func (r *WebAppReconciler) updateStatus(ctx context.Context, webapp *appsv1alpha1.WebApp, deploy *appsv1.Deployment) error {
	readyReplicas := int32(0)
	if deploy.Status.ReadyReplicas > 0 {
		readyReplicas = deploy.Status.ReadyReplicas
	}

	if webapp.Status.ReadyReplicas != readyReplicas {
		webapp.Status.ReadyReplicas = readyReplicas
		return r.Status().Update(ctx, webapp)
	}
	return nil
}

func ptrTo(b bool) *bool { return &b }

// SetupWithManager 注册 Controller
func (r *WebAppReconciler) SetupWithManager(mgr ctrl.Manager) error {
	return ctrl.NewControllerManagedBy(mgr).
		For(&appsv1alpha1.WebApp{}).
		Owns(&appsv1.Deployment{}).   // 监听拥有的 Deployment 变化
		Owns(&corev1.Service{}).       // 监听拥有的 Service 变化
		Complete(r)
}
```

### 7.6 生成 CRD 并安装

```bash
# 生成 CRD 清单
make manifests

# 生成的文件在 config/crd/bases/apps.example.com_webapps.yaml

# 安装 CRD 到集群
make install

# 验证 CRD 已注册
kubectl get crd webapps.apps.example.com
```

### 7.7 创建示例 WebApp

```yaml
# config/samples/apps_v1alpha1_webapp.yaml
apiVersion: apps.example.com/v1alpha1
kind: WebApp
metadata:
  labels:
    app.kubernetes.io/name: webapp-operator
  name: my-webapp
spec:
  image: nginx:1.26
  replicas: 3
  port: 80
```

```bash
# 运行 Controller（本地调试模式）
make run

# 在另一个终端创建 WebApp
kubectl apply -f config/samples/apps_v1alpha1_webapp.yaml

# 查看 WebApp
kubectl get webapps
# NAME         IMAGE        REPLICAS   READY
# my-webapp    nginx:1.26   3          3

# Controller 自动创建了 Deployment 和 Service！
kubectl get deployment
# NAME         READY   UP-TO-DATE   AVAILABLE   AGE
# my-webapp    3/3     3            3           1m

kubectl get svc
# NAME              TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)   AGE
# my-webapp-svc     ClusterIP   10.96.142.28    <none>        80/TCP    1m

# 试试修改镜像版本
kubectl patch webapp my-webapp --type=merge -p '{"spec":{"image":"nginx:1.27"}}'
# webapp.apps.example.com/my-webapp patched

# Controller 自动检测到变化，触发 Deployment 滚动更新！
kubectl rollout status deployment/my-webapp
# deployment "my-webapp" successfully rolled out
```

### 7.8 关键代码解读

回顾一下我们写的 Reconcile 逻辑，它完美体现了声明式 + 控制循环的思想：

```go
func (r *WebAppReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
    // 1. 读取期望状态（Spec）
    webapp := getWebApp()
    
    // 2. 观察当前状态
    deployment := getExistingDeployment()
    service := getExistingService()
    
    // 3. 对比差异，执行动作
    if deployment == nil {
        createDeployment()    // 不存在 → 创建
    } else if deployment != desired {
        updateDeployment()    // 不一致 → 更新
    }
    // else: 一致 → 什么都不做
    
    // 4. 更新 Status
    updateStatus()
}
```

**幂等性**体现在哪？
- 多次调用 `Reconcile`，结果都一样——Deployment 和 Service 最终都是期望的状态
- 不需要担心"重复创建"——先 `Get` 检查存在性，不存在才 `Create`

**OwnerReference** 的作用：
- 设置了 `OwnerReference` 后，WebApp 被删除时，K8s 自动删除关联的 Deployment 和 Service（垃圾回收机制）
- Deployment/Service 发生变化时，也会触发 WebApp 的 Reconcile（因为 `Owns()` 注册了监听）

### 7.9 部署到集群（生产模式）

本地调试没问题后，可以构建镜像部署到集群：

```bash
# 构建 Docker 镜像
make docker-build docker-push IMG=your-registry/webapp-operator:v1

# 部署到集群
make deploy IMG=your-registry/webapp-operator:v1

# 查看 Controller 的 Pod
kubectl get pods -n webapp-operator-system
# NAME                                               READY   STATUS    RESTARTS   AGE
# webapp-operator-controller-manager-xxxxxxxx-xxxxx   2/2     Running   0          1m
```

---

## 八、总结与展望

### 8.1 核心概念回顾

让我们用一张图把整篇文章的核心概念串起来：

```
┌──────────────────────────────────────────────────────────────────┐
│                                                                   │
│   用户编写 YAML（期望状态）                                        │
│         │                                                         │
│         ▼                                                         │
│   ┌─────────────┐     ┌──────────────┐     ┌─────────────┐      │
│   │ kubectl     │────►│ API Server   │────►│    etcd      │      │
│   │   apply     │     │  (验证+存储)  │     │  (持久化)    │      │
│   └─────────────┘     └──────┬───────┘     └─────────────┘      │
│                              │                                    │
│                     Watch 事件推送                                 │
│                              │                                    │
│         ┌────────────────────┼────────────────────┐              │
│         ▼                    ▼                    ▼              │
│   ┌───────────┐       ┌───────────┐       ┌───────────┐        │
│   │Deployment │       │ReplicaSet │       │   自定义   │        │
│   │Controller │       │Controller │       │ Controller │        │
│   └─────┬─────┘       └─────┬─────┘       └─────┬─────┘        │
│         │                   │                    │               │
│         ▼                   ▼                    ▼               │
│      Reconcile           Reconcile           Reconcile          │
│    (对比+执行)          (对比+执行)          (对比+执行)          │
│         │                   │                    │               │
│         └───────────────────┴────────────────────┘              │
│                             │                                     │
│                             ▼                                     │
│                   集群最终收敛到期望状态                            │
│                                                                   │
│   声明式 API + 控制循环 = K8s 的核心竞争力                         │
│                                                                   │
└──────────────────────────────────────────────────────────────────┘
```

### 8.2 五个核心要点

1. **声明式 API**：你告诉 K8s "我要什么"，不是"做什么"。YAML 是期望状态的契约。

2. **控制循环（Reconcile）**：持续对比期望状态和当前状态，自动消除差异。恒温器模型。

3. **Level-Triggered**：基于状态而非事件驱动。即使错过事件，系统最终也能收敛到正确状态。

4. **CRD + Controller = Operator**：K8s 的可扩展机制。定义自己的资源类型 + 实现自己的控制逻辑 = 特定领域的自动化运维。

5. **Spec / Status 分离**：用户写 Spec，系统写 Status。关注点分离，清晰明了。

### 8.3 为什么这套机制如此强大？

| 传统运维 | K8s 声明式 |
|---------|-----------|
| 写脚本启动服务 | 写 YAML 声明期望 |
| 服务挂了，等告警，手动处理 | Controller 自动检测、自动恢复 |
| 配置漂移靠巡检发现 | 持续 Reconcile 保证状态一致 |
| 扩缩容靠人判断 | 修改 replicas 数值即可 |
| 升级靠手动操作 | 滚动更新全自动 |
| 运维知识在人的脑子里 | 运维知识编码在 Operator 里 |

### 8.4 下一篇预告

理解了声明式 API 和控制循环，你已经掌握了 K8s 设计哲学的核心。接下来，我们要看看 K8s 如何利用这套机制实现更高级的自动化——**调度与编排**：

- **Scheduler 的工作原理**——Pod 是如何被分配到节点的？
- **亲和性与反亲和性**——如何让 Pod 调度到你想要的节点？
- **污点与容忍**——如何把某些节点"保护"起来？
- **自动扩缩容（HPA/VPA/CA）**——流量暴增时如何自动扩容？

下一篇：**自动化编排与调度**，我们不见不散。

---

> 📚 **延伸阅读**
> - [K8s 官方文档：声明式管理](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/)
> - [K8s 官方文档：自定义资源](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)
> - [Operator 框架](https://operatorframework.io/)
> - [Kubebuilder 书籍](https://book.kubebuilder.io/)
> - [Level-Triggered 和 Reconcile 的设计原理](https://hackernoon.com/level-triggered-logic-in-kubernetes-controllers-94f0a1e2f572)


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

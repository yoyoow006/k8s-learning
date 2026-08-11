# Pod：K8s 调度的最小单元

> 本文是「从零开始学 Kubernetes」系列第 5 篇，也是「基础篇」的第二篇。前 4 篇我们建立了认知、掌握了核心概念、亲手搭了集群、深入剖析了 K8s 架构。今天，我们要聚焦 K8s 中最核心、最常用、也最需要理解透彻的资源对象——**Pod**。

---

## 一、开场：为什么不是容器？

如果你接触过 Docker，第一个疑问大概率是：

> **K8s 不就是管理容器的吗？为什么最小的调度单元不是容器，而是 Pod？**

这个问题太好了。在 Docker 里，你直接 `docker run` 一个容器，简单直接——一个容器跑一个进程，干干净净。为什么 K8s 要画蛇添足，多搞出一个 Pod 层？

答案藏在真实世界的应用架构里。

### 1.1 单个容器不够用

想想一个典型的微服务应用，除了你的业务代码之外，通常还需要什么？

- **日志收集 agent**（Fluentd、Filebeat）——把容器日志转发到 ELK
- **网络代理**（Envoy、Istio sidecar）——做服务网格的流量管理
- **配置热更新 agent**——监听 ConfigMap 变更，重载应用配置

这些辅助进程和你的主业务进程有个共同特征：**它们需要紧密协作，共享同一个网络命名空间，甚至在同一个生命周期内启停**。

> 🏢 类比：容器是"单个员工"，Pod 是"项目小组"。有些项目一个人就能搞定（单容器 Pod），但很多项目需要多个角色紧密协作——主程写代码、测试跑测试、运维管部署。他们坐在一起、用同一个内网、同步上下班。K8s 调度的是"项目小组"（Pod），而不是单独的"员工"（容器）。

### 1.2 Pod 解决了什么问题

如果没有 Pod，K8s 只能调度单个容器。那就意味着：

- **日志 agent 和应用分在不同节点** → 日志收集延迟、跨节点传输
- **网络代理和应用分在不同节点** → 每次请求都要跨节点转发，延迟翻倍
- **进程间的启停无法同步** → 应用已经起来了，日志 agent 还没启动，启动日志丢失

Pod 把这些紧密耦合的容器打包在一起，当作**一个原子单元**调度到同一台节点上，共享网络、共享存储、同步生命周期。

> 💡 **一句话总结**：Pod 是 K8s 对"一组需要紧密协作的进程"的抽象。单个进程也行（单容器 Pod），多个进程也行（多容器 Pod）。但调度和管理的粒度，始终是 Pod。

---

## 二、Pod 基础：是什么，为什么

### 2.1 Pod 的定义

Pod 是 K8s 中**最小的调度单元**（也是 API 中的原子操作单位）。一个 Pod 可以包含一个或多个容器，这些容器：

- **共享同一个 IP 地址**（对外表现为一个网络实体）
- **共享同一个网络端口空间**（容器间通过 localhost 通信）
- **可以共享存储卷**（Volume）
- **在同一个节点上运行**（不会跨节点拆分）
- **同步启停**（Pod 的生命周期控制所有容器的生命周期）

### 2.2 Pod vs 容器：对比表

| 维度 | 容器（Docker） | Pod（K8s） |
|------|---------------|-----------|
| **调度单位** | 容器本身 | Pod（包含一个或多个容器） |
| **网络** | 容器间需 `--link` 或自定义网络 | Pod 内容器共享 IP，localhost 直通 |
| **存储** | 需手动挂载 -v | Pod 内容器可共享 Volume |
| **生命周期** | 独立 | Pod 内容器同步启停 |
| **地址** | 各自独立 IP | Pod 共享一个 Cluster IP |
| **抽象层次** | 进程级 | 应用级（一组进程） |

### 2.3 一个最简单的 Pod

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: nginx-pod
  labels:
    app: web
    tier: frontend
spec:
  containers:
  - name: nginx
    image: nginx:1.25
    ports:
    - containerPort: 80
    resources:
      requests:
        cpu: "100m"
        memory: "128Mi"
      limits:
        cpu: "500m"
        memory: "256Mi"
```

创建和查看：

```bash
kubectl apply -f nginx-pod.yaml
kubectl get pods
kubectl describe pod nginx-pod
kubectl logs nginx-pod
```

### 2.4 多容器 Pod 的结构

```
┌─────────────────── Pod ───────────────────┐
│                                            │
│  ┌──────────────────────────────────────┐  │
│  │  Pause 容器（infra，自动创建）        │  │
│  │  - 持有 network namespace             │  │
│  │  - 持有 IPC namespace                 │  │
│  │  - image: registry.k8s.io/pause:3.9  │  │
│  └──────────────────────────────────────┘  │
│                                            │
│  ┌──────────────────────────────────────┐  │
│  │  主容器（你的应用）                   │  │
│  │  - image: my-app:v1                  │  │
│  │  - 监听 8080 端口                    │  │
│  └──────────────┬───────────────────────┘  │
│                 │                           │
│  ┌──────────────▼───────────────────────┐  │
│  │  Sidecar 容器（日志收集）             │  │
│  │  - image: fluentd:v1.16              │  │
│  │  - 从共享 Volume 读日志              │  │
│  └──────────────────────────────────────┘  │
│                                            │
│  ┌──────────────────────────────────────┐  │
│  │  共享 Volume (emptyDir)               │  │
│  │  - /var/log/app → 两个容器都能访问    │  │
│  └──────────────────────────────────────┘  │
└────────────────────────────────────────────┘
```

---

## 三、Pod 内部结构

### 3.1 Pause 容器（infra 容器）

每个 Pod 启动时，K8s 会**自动**创建一个 Pause 容器（也叫 infra 容器），镜像是 `registry.k8s.io/pause:3.9`。

这个容器做的事情极其简单：**它什么都不干，只是持有 Pod 的 network namespace 和 IPC namespace**。

为什么需要它？

因为 Docker 容器通常有自己独立的 network namespace。要让多个容器共享网络，需要有一个"锚点"容器先创建 network namespace，其他容器通过 `--net=container:<pause-container-id>` 加入这个 namespace。

```
1.  kubelet 创建 Pause 容器 → 创建新的 network namespace
2.  kubelet 创建主容器 → --net=container:pause → 加入同一 namespace
3.  kubelet 创建 Sidecar → --net=container:pause → 加入同一 namespace
4.  三个容器共享同一个 IP 地址、同一个端口空间
```

> 💡 Pause 容器几乎不消耗资源（约 1MB 内存），但它是一切的基础——没有它，容器们无法共享网络。

### 3.2 共享了什么

| Namespace | 共享内容 | 实际意义 |
|-----------|---------|---------|
| **Network** | IP 地址、端口、网络栈 | 容器间通过 `localhost:<port>` 直接通信 |
| **IPC** | 信号量、System V 共享内存 | 进程间通信（如共享内存队列） |
| **UTS** | 主机名（hostname） | Pod 内容器 hostname 一致 |

### 3.3 没共享什么

| Namespace | 不共享 | 影响 |
|-----------|--------|------|
| **PID** | 进程 ID 空间独立 | 默认看不到其他容器的进程（除非设置 `shareProcessNamespace: true`） |
| **Mount** | 文件系统挂载独立 | 容器间看不到对方的文件系统（除非挂载同一 Volume） |
| **User** | 用户 ID 空间独立 | 容器可以有不同的运行用户 |

> 💡 设置 `shareProcessNamespace: true` 后，容器间可以看到彼此的进程。这在某些 Sidecar 场景很有用——比如 Sidecar 需要监控主容器的进程状态。

### 3.4 通信方式

Pod 内容器之间的通信有两种方式：

**方式一：共享网络（localhost）**

```yaml
# 主容器监听 8080，Sidecar 通过 localhost:8080 访问
containers:
- name: app
  image: my-app:v1
  ports:
  - containerPort: 8080
- name: sidecar
  image: my-sidecar:v1
  env:
  - name: APP_URL
    value: "http://localhost:8080"
```

**方式二：共享 Volume**

```yaml
containers:
- name: app
  image: my-app:v1
  volumeMounts:
  - name: shared-data
    mountPath: /var/data
- name: sidecar
  image: my-sidecar:v1
  volumeMounts:
  - name: shared-data
    mountPath: /var/data
    readOnly: true
volumes:
- name: shared-data
  emptyDir: {}
```

---

## 四、Pod 生命周期

Pod 从创建到销毁，经历一系列状态转换。理解这个生命周期，是排查问题的关键。

### 4.1 状态转换图

```
                    创建 Pod
                       │
                       ▼
                   ┌────────┐
                   │Pending │ ← 等待调度 / 等待镜像拉取
                   └───┬────┘
                       │ 调度成功，镜像拉取完成
                       ▼
                   ┌────────┐
        ┌─────────→│Running │ ← 至少一个容器正常运行
        │          └──┬─────┘
        │             │
        │    ┌────────┼────────┐
        │    ▼        ▼        ▼
        │ Succeeded  Failed  CrashLoopBackOff
        │ (正常退出) (异常)   (反复崩溃)
        │    │        │        │
        │    └────────┼────────┘
        │             ▼
        │         优雅终止
        │             │
        └─────────────┘
```

### 4.2 各阶段详解

**Pending（等待中）**

Pod 已被 K8s 接受（YAML 存入 etcd），但还没有完成调度或容器没有启动完成。常见原因：

- 没有足够的节点资源 → `0/X nodes available`
- nodeSelector/亲和性条件不满足
- 镜像正在拉取中

> ⚠️ 如果一个 Pod 长时间 Pending，`kubectl describe pod <name>` 看 Events 部分会告诉你原因。

**Running（运行中）**

至少有一个主容器正在运行。Pod 的 `ready` 字段表示所有容器的 readinessProbe 是否通过。`1/1` 表示就绪，`0/1` 表示未就绪。

**Succeeded（成功）**

所有容器正常退出（exit code 0），且不会重启。这是 **Job/CronJob** 的正常终态。

**Failed（失败）**

所有容器终止，且至少一个容器异常退出。

**Unknown（未知）**

节点与 API Server 通信中断，通常是节点故障。

### 4.3 容器生命周期钩子

K8s 支持在容器生命周期的关键节点执行自定义命令：

```yaml
lifecycle:
  postStart:
    exec:
      command: ["/bin/sh", "-c", "echo 'Container started' >> /var/log/startup.log"]
  preStop:
    exec:
      command: ["/bin/sh", "-c", "nginx -s quit && sleep 10"]
```

| 钩子 | 触发时机 | 典型用途 |
|------|---------|---------|
| **postStart** | 容器创建后**立即**执行 | 初始化配置、注册服务 |
| **preStop** | 容器被终止前执行 | 优雅关闭（关闭连接、完成请求） |

> ⚠️ **注意**：postStart 和容器的 ENTRYPOINT **并行执行**，不是等 ENTRYPOINT 完成后才执行。如果 postStart 执行时间过长，容器可能还没准备好就被认为 Ready 了。

### 4.4 优雅终止（Graceful Shutdown）

Pod 被删除时不会立即消失，而是走一个规范的终止流程：

```
步骤 1: kubectl delete pod（或 Deployment 滚动更新触发）
           │
           ▼
步骤 2: API Server 标记 Pod 为 "Terminating"
           │
           ▼
步骤 3: kubelet 检测到 Terminating 状态
           │
           ▼
步骤 4: kubelet 向 Pod 内每个容器发送 SIGTERM 信号
           │
           ▼
步骤 5: 等待 terminationGracePeriodSeconds（默认 30 秒）
           │
           ├─── 容器正常退出（exit 0）→ 进入步骤 7
           │
           └─── 30 秒超时 → 进入步骤 6
                           │
                           ▼
步骤 6: kubelet 发送 SIGKILL 强制终止
           │
           ▼
步骤 7: kubelet 清理资源（Volume 卸载、网络清理）
           │
           ▼
步骤 8: API Server 删除 Pod 对象 → Pod 消失
```

> ⚠️ **常见坑**：Java/Spring Boot 应用没有正确处理 SIGTERM，30 秒后强杀。确保应用能捕获 SIGTERM 执行优雅关闭，必要时增大 `terminationGracePeriodSeconds`。

```yaml
spec:
  terminationGracePeriodSeconds: 60  # 给 Java 应用更多时间
```

---

## 五、Init Container：启动前的准备工作

### 5.1 什么是 Init Container

Init Container 在**主容器启动之前**运行。关键特点：

- **按定义顺序执行**（第一个成功后才执行第二个）
- **全部成功后**主容器才启动
- 失败会阻塞 Pod 启动
- 可以使用和主容器**不同的镜像**

> 🏢 类比：Init Container 就像"项目启动前的准备工作"——检查服务器是否就绪、等待数据库可用、下载配置文件。这些事做完了，主程序才能开始跑。

### 5.2 典型场景

**场景一：等待依赖服务就绪**

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
spec:
  initContainers:
  - name: wait-for-db
    image: busybox:1.36
    command: ['sh', '-c',
      'until nc -z mysql-service 3306; do
        echo "Waiting for MySQL...";
        sleep 2;
      done;
      echo "MySQL is ready!"']
  - name: wait-for-redis
    image: busybox:1.36
    command: ['sh', '-c',
      'until nc -z redis-service 6379; do
        echo "Waiting for Redis...";
        sleep 2;
      done;
      echo "Redis is ready!"']
  containers:
  - name: app
    image: my-app:v1
    ports:
    - containerPort: 8080
```

执行顺序：`wait-for-db` → 成功 → `wait-for-redis` → 成功 → `app` 启动。

**场景二：初始化数据库**

```yaml
initContainers:
- name: db-init
  image: my-app-db-init:v1
  env:
  - name: DB_HOST
    value: "mysql-service"
  - name: DB_USER
    valueFrom:
      secretKeyRef:
        name: db-credentials
        key: username
```

**场景三：下载配置文件**

```yaml
initContainers:
- name: download-config
  image: busybox:1.36
  command: ['sh', '-c',
    'wget -O /config/app.conf https://config-server.example.com/app.conf']
  volumeMounts:
  - name: config-volume
    mountPath: /config
```

### 5.3 Init Container 排查

Pod 卡在 `Init:0/1` 或 `Init:1/2` 说明 Init Container 还在执行或失败了。

```bash
kubectl logs <pod-name> -c wait-for-db    # 查看日志
kubectl describe pod <pod-name>           # 查看事件
```

---

## 六、Sidecar 模式

### 6.1 什么是 Sidecar

在同一个 Pod 中，主容器之外运行辅助容器，紧密协作完成功能。

> 🏢 类比：Sidecar 就像项目组里的"辅助岗位"——主程写业务代码，运维收集日志，大家坐在一起、共享工具（Volume）、随时沟通（localhost）。

### 6.2 经典场景

**场景一：日志收集**

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app-with-logging
spec:
  containers:
  - name: app
    image: my-app:v1
    volumeMounts:
    - name: log-volume
      mountPath: /var/log/app
  - name: fluentd
    image: fluent/fluentd:v1.16-1
    volumeMounts:
    - name: log-volume
      mountPath: /var/log/app
      readOnly: true
  volumes:
  - name: log-volume
    emptyDir: {}
```

主容器写日志，Fluentd 读取并转发到 Elasticsearch。

**场景二：服务网格代理（Istio）**

Istio 自动注入 Envoy Sidecar，拦截所有入站和出站流量，实现负载均衡、流量管理、mTLS 加密、遥测。

**场景三：健康检查 Sidecar**

老应用没有 `/healthz` 接口，用 Sidecar 补：

```yaml
containers:
- name: app
  image: my-app:v1  # 没有 /healthz 接口的老应用
- name: health-checker
  image: busybox:1.36
  command: ['sh', '-c',
    'while true; do
      if nc -z localhost 8080; then echo "OK" > /tmp/health;
      else echo "FAIL" > /tmp/health; fi;
      sleep 5;
    done']
  livenessProbe:
    exec:
      command: ['cat', '/tmp/health']
```

**场景四：配置热更新**

ConfigMap 变更后自动重载应用配置。

### 6.3 Sidecar 设计原则

| 原则 | 说明 |
|------|------|
| **职责单一** | 一个 Sidecar 只做一件事 |
| **不侵入主容器** | 通过网络或 Volume 交互 |
| **资源控制** | 独立设置 resources，避免抢占主容器资源 |
| **优雅关闭** | Sidecar 要在主容器之后关闭 |

---

## 七、资源限制（Resources）

### 7.1 Requests vs Limits

> 🏢 类比：资源限制就是"工位预算"。告诉 HR（Scheduler）你至少需要多大工位（requests），最多能用多大（limits）。

| 参数 | 含义 | 谁使用它 |
|------|------|---------|
| **requests.cpu** | 保证的最低 CPU 量 | **Scheduler** 做调度决策 |
| **requests.memory** | 保证的最低内存量 | **Scheduler** 做调度决策 |
| **limits.cpu** | CPU 使用上限 | **kubelet** 执行 CFS 限速 |
| **limits.memory** | 内存使用上限 | **内核** OOM Killer 执行限制 |

**CPU 行为**：超了 limits 会被限速，**不会被杀**。
**Memory 行为**：超了 limits 容器被 **OOM Kill**。

### 7.2 单位换算

| 资源 | 单位 | 示例 |
|------|------|------|
| CPU | 1 核 = 1000m | `500m` = 0.5 核 |
| Memory | Mi（二进制 MB），Gi | `256Mi` = 256MB，`1Gi` = 1GB |

> ⚠️ 注意：`Mi`（MiB，二进制）和 `M`（MB，十进制）不同。K8s 推荐用 `Mi`/`Gi`。

### 7.3 完整示例

```yaml
resources:
  requests:
    cpu: "250m"       # 调度时保证 0.25 核
    memory: "256Mi"   # 调度时保证 256MB
  limits:
    cpu: "1000m"      # 最多 1 核（超了限速）
    memory: "512Mi"    # 最多 512MB（超了 OOM Kill）
```

### 7.4 QoS 分类

当节点资源紧张时，QoS 等级低的 Pod **优先被驱逐**。

| QoS 等级 | 条件 | 驱逐顺序 |
|---------|------|---------|
| **Guaranteed** | requests = limits（都设置了） | **最后被驱逐** |
| **Burstable** | requests ≠ limits，或只设了 requests | 中间 |
| **BestEffort** | 什么都没设 | **最先被驱逐** |

> ⚠️ **生产建议**：核心服务 → Guaranteed，普通服务 → Burstable，**永远不要** BestEffort。

### 7.5 OOM 处理

容器内存超过 limits.memory → OOM Kill → 自动重启。

```bash
kubectl describe pod <pod-name>    # 看 Last State: OOMKilled
kubectl logs <pod-name> --previous  # 看崩溃前日志
```

解决：增大 limits、优化内存、调整 JVM `-Xmx`。

---

## 八、健康检查（Probe）

### 8.1 三种 Probe

| Probe | 问题 | 失败后果 |
|-------|------|---------|
| **livenessProbe** | 容器还活着吗？ | → **重启容器** |
| **readinessProbe** | 能接收流量吗？ | → 从 Service **摘除** |
| **startupProbe** | 启动完成了吗？ | → **继续等待**（不触发 liveness） |

> 🏢 类比：liveness = 考勤打卡，readiness = 在线状态，startup = 入职培训。

### 8.2 三种检查方式

| 方式 | 适用场景 |
|------|---------|
| **httpGet** | Web 应用（`/healthz`） |
| **tcpSocket** | 非 HTTP 服务（数据库、Redis） |
| **exec** | 通用（检查文件、运行脚本） |

### 8.3 完整配置

```yaml
livenessProbe:
  httpGet:
    path: /healthz
    port: 8080
  initialDelaySeconds: 15
  periodSeconds: 10
  failureThreshold: 3    # 连续失败 3 次 → 重启

readinessProbe:
  httpGet:
    path: /ready
    port: 8080
  initialDelaySeconds: 5
  periodSeconds: 5
  failureThreshold: 3

startupProbe:
  httpGet:
    path: /healthz
    port: 8080
  periodSeconds: 10
  failureThreshold: 30    # 最多等 30 × 10 = 300 秒
```

### 8.4 startupProbe 的价值

Java 应用启动需要 2-3 分钟。liveness 设短了误杀，设长了不灵敏。startupProbe 专门解决此问题——**在它成功之前，liveness 不会生效**。

### 8.5 常见参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| **initialDelaySeconds** | 0 | 首次检查前等待 |
| **periodSeconds** | 10 | 检查间隔 |
| **timeoutSeconds** | 1 | 单次检查超时 |
| **successThreshold** | 1 | 连续成功 N 次算健康 |
| **failureThreshold** | 3 | 连续失败 N 次算不健康 |

---

## 九、Pod 调度与亲和性

### 9.1 nodeSelector：最简单

```yaml
spec:
  nodeSelector:
    disktype: ssd
```

Pod 只调度到标签包含 `disktype=ssd` 的节点。

### 9.2 Node Affinity：更灵活

```yaml
affinity:
  nodeAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:
      nodeSelectorTerms:
      - matchExpressions:
        - key: disktype
          operator: In
          values: ["ssd", "nvme"]
    preferredDuringSchedulingIgnoredDuringExecution:
    - weight: 80
      preference:
        matchExpressions:
        - key: zone
          operator: In
          values: ["cn-east-1"]
```

Required = 必须满足，Preferred = 尽量满足（权重打分）。

### 9.3 Pod 亲和性与反亲和性

```yaml
affinity:
  podAntiAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:
    - labelSelector:
        matchLabels:
          app: web
      topologyKey: kubernetes.io/hostname
```

> 💡 **常见用法**：同一应用副本分散到不同节点，避免单节点故障。

### 9.4 Affinity 术语速查

| 术语 | 含义 |
|------|------|
| **requiredDuringScheduling** | 调度时必须满足 |
| **IgnoredDuringExecution** | 运行后不强制（节点标签变了也不驱逐） |
| **Required** | 硬性条件，不满足不调度 |
| **Preferred** | 软性条件，尽量满足 |
| **topologyKey** | 拓扑键，定义"什么级别"的亲和性（hostname、zone、region） |

---

## 十、环境变量与配置注入

### 10.1 env：直接设置

```yaml
env:
- name: DATABASE_HOST
  value: "mysql-service"
- name: POD_NAME
  valueFrom:
    fieldRef:
      fieldPath: metadata.name
- name: POD_IP
  valueFrom:
    fieldRef:
      fieldPath: status.podIP
- name: NODE_NAME
  valueFrom:
    fieldRef:
      fieldPath: spec.nodeName
```

### 10.2 ConfigMap：配置文件

```yaml
# 创建 ConfigMap
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  APP_ENV: "production"
  APP_PORT: "8080"
  log_level: "info"
---
# Pod 中引用
envFrom:
- configMapRef:
    name: app-config

# 或者挂载为文件
volumeMounts:
- name: config-volume
  mountPath: /etc/config
volumes:
- name: config-volume
  configMap:
    name: app-config
```

### 10.3 Secret：敏感信息

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db-credentials
type: Opaque
data:
  username: YWRtaW4=     # base64(admin)
  password: cGFzc3dvcmQ=  # base64(password)
---
# Pod 中引用
env:
- name: DB_USER
  valueFrom:
    secretKeyRef:
      name: db-credentials
      key: username
- name: DB_PASS
  valueFrom:
    secretKeyRef:
      name: db-credentials
      key: password
```

> ⚠️ Secret 在 etcd 中是 **Base64 编码，不是加密**！生产环境应启用 etcd 加密或使用外部方案（Vault、Sealed Secrets）。

### 10.4 ConfigMap vs Secret

| 维度 | ConfigMap | Secret |
|------|-----------|--------|
| **用途** | 非敏感配置 | 敏感信息（密码、证书、Token） |
| **存储** | 明文存储 | Base64 编码（非加密） |
| **大小限制** | 1MB | 1MB |
| **etcd 加密** | 通常不需要 | 建议开启 |
| **查看** | `kubectl get cm` 直接看 | 需要 decode |

---

## 十一、Pod 常见坑点排查

| 错误状态 | 原因 | 解决方法 |
|---------|------|---------|
| **CrashLoopBackOff** | 容器启动后反复崩溃 | `kubectl logs --previous` 看上次崩溃日志 |
| **ImagePullBackOff** | 镜像拉取失败 | 检查镜像名/Tag、仓库权限、网络 |
| **OOMKilled** | 内存超限被杀 | 增大 limits.memory 或优化应用 |
| **Pending（0/X nodes）** | 没有节点满足调度条件 | 检查资源、亲和性、污点 |
| **ContainerCreating** | 镜像过大或 Init 未完成 | `kubectl describe` 查看事件 |
| **ErrImagePull** | 镜像不存在或权限不足 | 检查 image 和 imagePullSecrets |
| **RunContainerError** | 配置错误（Volume、端口冲突） | `kubectl describe` 看详细错误 |

**标准排查流程**：

```
1.  kubectl get pods                          # 看状态
2.  kubectl describe pod <name>               # 看 Events（最后一屏最重要）
3.  kubectl logs <name>                       # 看当前日志
4.  kubectl logs <name> --previous            # 看上次崩溃日志
5.  kubectl get events --sort-by=.metadata.creationTimestamp  # 集群事件
```

### 11.1 CrashLoopBackOff 深入

`CrashLoopBackOff` 不是"Crash"也不是"BackOff"，而是两者的组合：

```
容器启动 → 崩溃 → 退避等待 → 再启动 → 再崩溃 → 退避等待更久 → ...
```

退避时间：10s → 20s → 40s → 80s → 160s → 300s（最大 5 分钟）。

**常见原因**：
- 应用代码错误（空指针、配置缺失）
- 依赖服务不可用（数据库连不上）
- 健康检查失败（livenessProbe 误判）
- 环境变量缺失（ConfigMap/Secret 没有挂载）

### 11.2 ImagePullBackOff 深入

镜像拉取失败可能的原因：

| 原因 | 检查方法 |
|------|---------|
| 镜像名/Tag 拼错 | `kubectl describe pod` 看 Image |
| 私有仓库未认证 | 检查 imagePullSecrets |
| 镜像不存在 | docker pull 手动测试 |
| 网络问题 | 节点能否访问镜像仓库 |
| 镜像过大 | 考虑缩小基础镜像或使用镜像缓存 |

---

## 十二、小结 + 下篇预告

### Pod 核心知识速查

| 概念 | 一句话总结 |
|------|----------|
| **Pod** | K8s 最小调度单元，一个或多个容器的集合 |
| **Pause 容器** | 持有共享 network/IPC namespace，Pod 的"骨架" |
| **Init Container** | 主容器启动前按顺序执行的初始化任务 |
| **Sidecar** | Pod 内辅助容器，协作完成一个功能 |
| **Requests** | 调度依据，"最低需要" |
| **Limits** | 执行上限，"最多能用" |
| **QoS** | Guaranteed > Burstable > BestEffort |
| **livenessProbe** | 容器挂了？→ 重启 |
| **readinessProbe** | 能接流量？→ 摘除/恢复 |
| **startupProbe** | 启动完成了吗？→ 启动阶段保护 |
| **Graceful Shutdown** | SIGTERM → 等待 → SIGKILL，应用要配合 |

### 关键记忆点

1. **Pod 是 K8s 调度的最小单位**，不是容器。Pod 可以包含一个或多个容器
2. **Pause 容器**让 Pod 内容器共享网络栈，容器间通过 localhost 直通
3. **Init Container** 在主容器前按顺序执行，全部成功才启动主容器
4. **Sidecar** 模式是最重要的容器设计模式：日志收集、代理注入、健康检查
5. **资源限制必设**：requests 决定调度，limits 决定上限。不设 limits = 开空头支票
6. **QoS 三级**：Guaranteed（最安全）> Burstable（常用）> BestEffort（别用）
7. **健康检查三件套**：liveness（活着）、readiness（可服务）、startup（启动保护）
8. **优雅终止**要应用配合处理 SIGTERM，否则 30 秒后强杀
9. **ConfigMap 存配置，Secret 存敏感信息**——但 Secret 的 Base64 不是加密

### 下篇预告

下一篇深入 **声明式 API 与控制循环**——理解 K8s 最核心的设计哲学。

- 为什么 `kubectl apply` 后一切自动运转？
- 控制循环（Control Loop）是怎么工作的？
- Reconcile 模式到底解决了什么问题？
- Kubernetes 如何实现"自愈"？

> 📢 「从零开始学 Kubernetes」系列持续更新中，关注不迷路！

---

*作者：小王 | 「从零开始学 Kubernetes」系列第 5 篇*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

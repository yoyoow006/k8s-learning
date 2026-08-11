# Volume 基础：emptyDir/hostPath/nfs

> 前情回顾：上一篇我们聊了 **ConfigMap 与 Secret**——配置管理的双剑客。我们深入了解了如何将配置与代码分离、敏感与非敏感配置隔离、四种注入方式（env、envFrom、Volume、SubPath）、热更新机制，以及生产环境的多环境配置管理实践。配置的问题解决了，但还有一个更基础的问题没解决——**应用运行时产生的数据往哪放？**

容器一重启，数据全没了？Pod 一迁移，文件找不到了？日志文件怎么收集？临时缓存怎么处理？多容器之间怎么共享数据？这些都是 Kubernetes 新手最先遇到的存储痛点。

今天，我们要聊一个更贴近每个应用运行时需求的话题——**Volume 基础**。

Kubernetes 提供了 20 多种 Volume 类型，但真正理解了最基础的三种——**emptyDir、hostPath、NFS**，你就能应对大部分日常开发场景。它们是 Kubernetes 存储世界的「三板斧」：临时共享、本地调试、跨节点持久。

本篇会讲透这三种 Volume 的原理、用法、陷阱和最佳实践，帮你建立 Kubernetes 存储的坚实基础。

---

# Block 1：为什么需要 Volume？

## 1.1 容器文件系统的本质

要理解为什么需要 Volume，首先得理解容器文件系统的工作原理。

### 容器镜像的分层结构

Docker 镜像采用**分层存储**（Layered Storage）架构：

```text
┌──────────────────────────────────────┐
│         容器可写层（Writable Layer）   │  ← 你的写入在这里
├──────────────────────────────────────┤
│         镜像层 N（只读）                │
├──────────────────────────────────────┤
│         镜像层 N-1（只读）              │
├──────────────────────────────────────┤
│         ...                          │
├──────────────────────────────────────┤
│         镜像层 1（只读）                │
├──────────────────────────────────────┤
│         镜像层 0（只读）                │  ← 基础镜像
└──────────────────────────────────────┘
```

关键点：
- **镜像层是只读的**：每层都是不可变的（immutable）
- **可写层是临时的**：容器销毁时，可写层也随之消失
- **Union File System**：通过联合文件系统（如 OverlayFS）将这些层合并为一个统一的视图

### 容器生命周期的数据困境

让我们看一个经典场景：

```bash
# 在 Pod 里创建一个文件
kubectl exec my-pod -- sh -c "echo 'important data' > /tmp/data.txt"

# 验证文件存在
kubectl exec my-pod -- cat /tmp/data.txt
# 输出：important data

# 模拟 Pod 重启（删除后由 Deployment/ReplicaSet 重建）
kubectl delete pod my-pod

# 等新 Pod 启动后
kubectl exec my-pod -- cat /tmp/data.txt
# 输出：cat: /tmp/data.txt: No such file or directory
```

**文件消失了！** 这就是容器文件系统的临时性本质。

### 更严重的场景：Pod 迁移

```text
初始状态：
Pod A 运行在 node-1 上
数据写入 node-1 的容器可写层

node-1 故障或维护：
├── Pod A 被驱逐
├── Pod A 被重新调度到 node-2
└── 数据还在 node-1 上，node-2 上完全没有！
```

这就是 Kubernetes 调度的**数据绑定问题**：Pod 可以在任何节点上运行，但容器可写层的数据与节点绑定。

## 1.2 临时性带来的三大痛点

### 痛点一：应用状态丢失

很多应用会写入运行时状态：

- Web 服务器写入访问日志
- 应用生成临时文件
- 缓存数据（如 Redis 的 RDB/AOF 文件）
- 上传的文件（如用户头像、附件）

容器重启，这些状态全没了——应用可能需要重新初始化，用户体验极差。

### 痛点二：多容器无法共享数据

一个 Pod 内可能有多个容器协作：

- **主容器**：运行业务应用，生成日志
- **Sidecar 容器**：Fluent Bit/Logstash，负责收集日志

两个容器怎么共享日志文件？容器文件系统是隔离的，即使是同一个 Pod 的容器也无法直接访问对方的文件系统。

### 痛点三：无法实现真正的持久化

对于有状态应用（Stateful Application）：
- 数据库（MySQL、PostgreSQL）
- 消息队列（Kafka、RabbitMQ）
- 存储服务（MinIO、Ceph）

数据就是生命。容器重启=数据清零是不可接受的。

## 1.3 Kubernetes 的存储解决思路

Kubernetes 的解决方案是：**将存储与容器生命周期解耦**。

```text
传统容器：
┌────────────┐         ┌────────────┐
│  容器镜像   │  ←→    │ 容器可写层  │  ← 数据在这里，随容器销毁
└────────────┘         └────────────┘

Kubernetes Volume：
┌────────────┐         ┌────────────┐         ┌────────────┐
│  容器镜像   │  ←→    │   Volume   │  ←→    │  外部存储    │  ← 数据在这里
└────────────┘         └────────────┘         └────────────┘
                            ↑
                            │
                       独立于容器生命周期
```

Volume 的核心特征：
- **生命周期独立**：Volume 不随容器重启而消失
- **可共享**：同一 Pod 内多个容器可以共享同一个 Volume
- **多种后端**：支持临时存储、本地磁盘、网络存储、云存储等

### Volume vs Docker Volume

Kubernetes Volume 和 Docker Volume 虽然名字相似，但概念不同：

| 维度 | Docker Volume | Kubernetes Volume |
|------|--------------|-------------------|
| **作用域** | 容器级别 | Pod 级别 |
| **共享性** | 需要显式配置 | Pod 内容器天然共享 |
| **生命周期** | 可独立于容器存在 | 随 Pod 删除（大部分类型） |
| **类型数量** | ~10 种 | 30+ 种 |
| **动态管理** | 手动创建 | 支持 PV/PVC 动态分配 |

> 💡 **记住一句话**：Kubernetes Volume 是 Pod 级别的存储抽象，让 Pod 内的所有容器能够访问共享的存储资源。

## 1.4 Volume 的基本概念

在 Kubernetes 中，Volume 是 Pod 定义的一部分：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: volume-demo
spec:
  containers:
  - name: app
    image: nginx
    volumeMounts:              # 容器如何挂载 Volume
    - name: my-volume          # 引用下面的 Volume 名称
      mountPath: /data         # 容器内的挂载路径
      readOnly: true           # 可选：只读模式
  volumes:                     # Volume 定义（Pod 级别）
  - name: my-volume            # Volume 名称，供 volumeMounts 引用
    emptyDir: {}               # Volume 类型，这里是 emptyDir
```

关键概念：
- **`volumes`**：在 Pod 级别定义，声明使用哪些存储资源
- **`volumeMounts`**：在容器级别定义，指定如何将 Volume 挂载到容器文件系统
- **`name`**：作为 `volumes` 和 `volumeMounts` 之间的关联键

### Volume 的挂载语义

```text
Pod 的 volumes 定义：
volumes:
- name: data-volume
  emptyDir: {}

容器 A 的 volumeMounts：
volumeMounts:
- name: data-volume
  mountPath: /app/data
  subPath: subdir         # 可选：只挂载子目录

容器 B 的 volumeMounts：
volumeMounts:
- name: data-volume
  mountPath: /logs
```

同一个 Volume 可以被不同容器挂载到不同路径，实现数据共享。

---

# Block 2：Volume 类型全景

## 2.1 Volume 类型分类

Kubernetes 支持 30+ 种 Volume 类型，可以按生命周期和用途分类：

### 按生命周期分类

| 生命周期级别 | Volume 类型 | 数据持久性 |
|------------|------------|-----------|
| **容器级** | `emptyDir`（内存介质）、`downwardAPI` | 随容器重启消失 |
| **Pod 级** | `emptyDir`（默认）、`configMap`、`secret`、`projected` | 随 Pod 删除消失 |
| **Node 级** | `hostPath` | Pod 删除后仍在 Node 上 |
| **集群级** | `nfs`、`cephfs`、`glusterfs`、`rbd`、`PersistentVolumeClaim` | 真正持久化 |

### 按用途分类

```text
┌─────────────────────────────────────────────────────────────┐
│                      Kubernetes Volume                       │
├─────────────────┬─────────────────┬─────────────────────────┤
│   配置注入型      │   临时存储型      │      持久存储型          │
├─────────────────┼─────────────────┼─────────────────────────┤
│ • configMap     │ • emptyDir      │ • hostPath              │
│ • secret        │                 │ • nfs                   │
│ • downwardAPI   │                 │ • cephfs                │
│ • projected     │                 │ • glusterfs             │
│                 │                 │ • rbd (Ceph RBD)        │
│                 │                 │ • PersistentVolumeClaim │
└─────────────────┴─────────────────┴─────────────────────────┘
```

## 2.2 本篇覆盖的 Volume 类型

| 类型 | 生命周期 | 数据持久化 | 跨节点 | 适用场景 | 本篇覆盖 |
|------|---------|-----------|--------|---------|---------|
| **emptyDir** | Pod 级 | ❌ 随 Pod 删除 | ❌ | 临时缓存、Sidecar 共享 | ✅ |
| **hostPath** | Node 级 | ✅ Pod 删数据还在 | ❌ | 单节点调试、日志收集 | ✅ |
| **NFS** | 集群级 | ✅ 跨节点持久 | ✅ | 多 Pod 共享数据 | ✅ |
| **configMap** | Pod 级 | ❌ | ❌ | 配置文件注入 | 第 12 篇已讲 |
| **secret** | Pod 级 | ❌ | ❌ | 密钥/证书注入 | 第 12 篇已讲 |
| **PersistentVolumeClaim** | 集群级 | ✅ 动态分配 | ✅ | 生产级持久化 | 下篇展开 |

> 💡 **一句话记忆**：emptyDir 是「草稿纸」，hostPath 是「本地硬盘」，NFS 是「网络网盘」，PVC 是「云存储服务」。

## 2.3 Volume 选择决策图

```
你的数据需要持久化吗？
├── ❌ 不需要（临时数据）
│   ├── 多容器共享？ → ✅ emptyDir
│   │   ├── 需要高速读写？ → emptyDir (medium: Memory)
│   │   └── 普通临时文件？ → emptyDir (默认磁盘)
│   └── 单容器就够了？ → ✅ emptyDir（简单方案）
│
└── ✅ 需要持久化
    ├── 只在单个 Node 上用？
    │   ├── ✅ 是 → ⚠️ hostPath（仅限开发/调试）
    │   └── ❌ 需要跨 Node → NFS / PVC
    │
    └── 生产环境？
        ├── 有 NFS 基础设施？ → ✅ NFS
        ├── 想要 K8s 自动管理？ → ✅ PVC（下篇讲！）
        └── 云环境？ → ✅ PVC（云磁盘）
```

---

# Block 3：emptyDir 详解

## 3.1 emptyDir 是什么？

emptyDir 是最简单的 Volume 类型。当 Pod 被创建时，Kubernetes 会在 Node 上分配一个空目录，只要 Pod 运行，这个目录就存在。

### 生活化比喻

emptyDir 就像办公室里的**共享白板**：
- 员工（容器）来了可以用
- 走了自动擦干净
- 但多个员工可以同时看同一块白板

### 核心特征

| 特征 | 说明 |
|------|------|
| **创建时机** | Pod 创建时创建空目录 |
| **初始内容** | 空目录（empty） |
| **共享性** | Pod 内所有容器可以读写同一个 emptyDir |
| **生命周期** | 随 Pod 删除而删除 |
| **存储介质** | 磁盘（默认）或内存（`medium: Memory`） |
| **大小限制** | 受 Node 磁盘/内存限制，可设置 `sizeLimit` |

### 生命周期图

```text
时间线：
─────────────────────────────────────────────────────────>
        │                        │                         │
    Pod 创建               Pod 运行中                 Pod 删除
        │                        │                         │
        ▼                        ▼                         ▼
  emptyDir 创建        容器读写数据          emptyDir 删除
  （空目录）            （数据累积）           （数据清零）
```

## 3.2 emptyDir 的两种存储介质

### 默认：磁盘存储

默认情况下，emptyDir 使用 Node 的磁盘空间：

```yaml
volumes:
- name: cache-volume
  emptyDir: {}              # 默认：使用磁盘存储
```

**特点**：
- 数据存储在 Node 的磁盘上
- 性能取决于磁盘类型（HDD/SSD）
- Pod 删除后数据消失
- 容量受 Node 磁盘剩余空间限制

**典型场景**：
- 临时缓存
- 中间文件处理
- Sidecar 模式的数据共享

### 内存存储：tmpfs

如果 emptyDir 需要极高的读写速度（比如临时缓存），可以把介质换成 `memory`：

```yaml
volumes:
- name: cache-volume
  emptyDir:
    medium: Memory              # 使用 tmpfs（内存文件系统）
    sizeLimit: 512Mi            # 限制大小，防止吃满内存
```

**特点**：
- 数据存储在内存中（Linux 的 tmpfs）
- 速度极快（内存级 I/O）
- 会占用 Node 内存，受 Pod 的 memory limit 约束
- Pod 删除 = 数据清零
- **不要用来存重要数据**（内存易失）

> ⚠️ **注意**：`sizeLimit` 是软限制，Pod 的 memory `requests/limits` 仍然生效。设置 `sizeLimit` 后，Kubelet 会监控 emptyDir 的使用情况，超出时可能驱逐 Pod。

**典型场景**：
- 需要高速读写的临时缓存
- 敏感数据的临时处理（不留磁盘痕迹）
- 内存数据库的临时存储

## 3.3 场景一：Sidecar 日志采集

这是 emptyDir 最经典的场景——**Sidecar 模式**（边车模式）。

### 问题背景

传统的日志收集方案：
- 应用容器直接把日志推送到远程日志服务
- **问题**：应用代码耦合日志逻辑，增加复杂度

Sidecar 模式：
- 应用容器只管写日志到本地文件
- Sidecar 容器专门负责收集、推送日志
- **好处**：职责分离，应用代码无侵入

### 实现方案

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: log-sidecar-demo
spec:
  containers:
    # 主容器：业务应用，日志写入 /app/logs
    - name: app
      image: nginx:1.25
      volumeMounts:
        - name: shared-logs
          mountPath: /app/logs    # 写入端
      # Nginx 会在这里写 access.log

    # Sidecar 容器：读取日志并上报
    - name: log-collector
      image: fluent-bit:2.2
      volumeMounts:
        - name: shared-logs
          mountPath: /data/logs   # 读取端，同一个 Volume
          readOnly: true          # 只读，避免误写
      # Fluent Bit 从 /data/logs 读取并推送
      args:
        - "/fluent-bit/bin/fluent-bit"
        - "-i"
        - "tail"
        - "-p"
        - "path=/data/logs/access.log"
        - "-p"
        - "read_from_head=true"
        - "-o"
        - "stdout"

  volumes:
    - name: shared-logs
      emptyDir: {}                # 最简配置：空目录，默认磁盘存储
```

### 工作流程

```text
┌─────────────────┐           ┌─────────────────┐
│   app 容器       │           │ log-collector   │
│                 │           │     容器         │
│                 │           │                 │
│  写入日志        │ ────→    │  读取日志        │
│  /app/logs/     │           │  /data/logs/    │
└────────┬────────┘           └────────┬────────┘
         │                            │
         └──────────┬─────────────────┘
                    │
            ┌───────▼────────┐
            │  emptyDir      │
            │  /var/lib/...  │
            │  (Node 磁盘)    │
            └────────────────┘
```

### 扩展：多个 Sidecar

可以添加更多 Sidecar 共享同一个 emptyDir：

```yaml
spec:
  containers:
  - name: app
    image: my-app
    volumeMounts:
    - name: shared-data
      mountPath: /data

  - name: log-collector    # 日志收集
    image: fluent-bit
    volumeMounts:
    - name: shared-data
      mountPath: /logs
      readOnly: true

  - name: metrics-agent    # 指标收集
    image: prometheus-node-exporter
    volumeMounts:
    - name: shared-data
      mountPath: /metrics
      readOnly: true
```

## 3.4 场景二：高性能临时缓存

### 需求背景

某些应用需要临时缓存中间结果：
- 数据处理管道（ETL）的中间结果
- 视频转码的临时文件
- 编译过程的中间产物

这些数据需要高速读写，但最终结果会持久化到其他地方，中间数据可以丢弃。

### 内存 emptyDir 实现

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: high-speed-cache
spec:
  containers:
  - name: data-processor
    image: python:3.11
    command: ["python3", "-c"]
    args:
      - |
        import time
        import os
        cache_dir = "/cache"
        os.makedirs(cache_dir, exist_ok=True)
        while True:
            # 模拟写入缓存
            with open(f"{cache_dir}/data_{int(time.time())}.tmp", "w") as f:
                f.write("temporary data")
            time.sleep(1)
    volumeMounts:
    - name: tmp-cache
      mountPath: /cache
    resources:
      requests:
        memory: "128Mi"
        cpu: "100m"
      limits:
        memory: "512Mi"       # 内存限制必须考虑 emptyDir 用量
        cpu: "500m"

  volumes:
  - name: tmp-cache
    emptyDir:
      medium: Memory          # 使用内存
      sizeLimit: 256Mi        # 限制 256MB
```

### 性能对比

| 操作 | 磁盘 emptyDir | 内存 emptyDir |
|------|--------------|--------------|
| **随机读** | ~10k IOPS（SSD） | ~1M IOPS |
| **随机写** | ~30k IOPS（SSD） | ~800k IOPS |
| **顺序读** | ~500 MB/s（SSD） | ~5 GB/s |
| **顺序写** | ~300 MB/s（SSD） | ~3 GB/s |
| **延迟** | ~10-100 µs | <1 µs |

> 💡 **使用建议**：只在确实需要极致性能时才用内存 emptyDir，否则默认磁盘存储即可。

## 3.5 场景三：多容器协作的数据共享

### 问题：进程间文件共享

一个 Pod 内多个容器需要交换数据：
- 容器 A：下载数据
- 容器 B：处理数据
- 容器 C：上传结果

### 实现方案

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: data-pipeline
spec:
  containers:
  # 容器 A：下载数据到 shared
  - name: downloader
    image: curlimages/curl:latest
    command: ["sh", "-c"]
    args:
      - |
        while true; do
          curl -o /shared/input.json http://api.example.com/data
          sleep 60
        done
    volumeMounts:
    - name: shared
      mountPath: /shared

  # 容器 B：处理 /shared/input.json，输出 /shared/output.json
  - name: processor
    image: python:3.11
    command: ["python3", "-c"]
    args:
      - |
        import json
        import time
        import os
        input_path = "/shared/input.json"
        output_path = "/shared/output.json"
        while True:
            if os.path.exists(input_path):
                with open(input_path) as f:
                    data = json.load(f)
                # 处理数据...
                processed = {"result": "processed", "original": data}
                with open(output_path, "w") as f:
                    json.dump(processed, f)
            time.sleep(5)
    volumeMounts:
    - name: shared
      mountPath: /shared

  # 容器 C：上传 /shared/output.json
  - name: uploader
    image: curlimages/curl:latest
    command: ["sh", "-c"]
    args:
      - |
        while true; do
          if [ -f /shared/output.json ]; then
            curl -X POST -d @/shared/output.json http://api.example.com/upload
            rm /shared/output.json
          fi
          sleep 10
        done
    volumeMounts:
    - name: shared
      mountPath: /shared

  volumes:
  - name: shared
    emptyDir: {}
```

### 工作流程

```text
时间线：
  0s              30s             60s             90s
  │               │               │               │
downloader    processor     uploader        downloader
下载 input     处理          上传           重新下载
              写入 output
```

## 3.6 emptyDir 的局限性与注意事项

### 局限性

| 局限 | 说明 | 应对 |
|------|------|------|
| **Pod 删除数据丢失** | emptyDir 随 Pod 删除 | 不要存重要数据 |
| **容量限制** | 受 Node 磁盘/内存限制 | 设置 `sizeLimit` |
| **无跨节点能力** | Pod 迁移后数据丢失 | 需要持久化用 NFS/PVC |
| **无配额管理** | 无法预先分配容量 | 监控 Node 资源使用 |

### 注意事项

**注意一：sizeLimit 的设置**

```yaml
volumes:
- name: cache
  emptyDir:
    medium: Memory
    sizeLimit: 256Mi
```

`sizeLimit` 是软限制：
- Kubelet 会监控 emptyDir 使用量
- 超出时可能触发 Pod 驱逐（基于 eviction 策略）
- 但实际使用仍可能短暂超出（监控有延迟）

**注意二：内存 emptyDir 的资源计算**

Pod 的内存 `limits` 必须包含 emptyDir 的用量：

```yaml
resources:
  limits:
    memory: "512Mi"    # = 应用内存 256Mi + emptyDir 256Mi
```

如果应用本身用 256Mi，emptyDir 再用 256Mi，总 limit 应该是 512Mi。

**注意三：emptyDir 的存储位置**

emptyDir 数据存储在 Node 的：
- 默认：`/var/lib/kubelet/pods/<pod-id>/volumes/`
- 磁盘：Node 的根分区或数据分区
- 内存：tmpfs 挂载点

不要假设 emptyDir 在某个特定路径——不同 K8s 发行版可能不同。

---

# Block 4：hostPath 详解

## 4.1 hostPath 是什么？

hostPath Volume 将 Node（宿主机）上的文件或目录挂载到 Pod 中。

### 生活化比喻

hostPath 像是你把**自己家的保险柜**搬到了办公室：
- 东西确实安全（持久化）
- 但换了办公地点（Node）就找不到了

### 核心特征

| 特征 | 说明 |
|------|------|
| **数据源** | Node（宿主机）的文件系统 |
| **生命周期** | **独立于 Pod**：Pod 删除后数据仍在 |
| **数据绑定** | 与特定 Node 绑定 |
| **跨节点** | ❌ Pod 迁移到其他 Node 后读不到原数据 |
| **权限** | Pod 以容器进程身份访问，受宿主机文件权限约束 |

## 4.2 hostPath 的 type 参数详解

hostPath 支持多种 `type` 值，控制路径检查行为：

### type 参数表

| type 值 | 含义 | 路径不存在时 | 适用场景 |
|---------|------|------------|---------|
| **（空字符串）** | 不检查，兼容旧写法 | 不报错，但可能挂载失败 | 遗留配置 |
| `Directory` | 必须是已存在的目录 | ❌ Pod 启动失败 | 需要确保目录存在 |
| `DirectoryOrCreate` | 目录不存在则创建 | ✅ 自动创建目录 | 最常用 |
| `File` | 必须是已存在的文件 | ❌ Pod 启动失败 | 挂载单个文件 |
| `FileOrCreate` | 文件不存在则创建 | ✅ 自动创建（空文件） | 挂载可写文件 |
| `Socket` | 必须是 Unix socket | ❌ Pod 启动失败 | 访问 Docker socket |
| `CharDevice` | 必须是字符设备 | ❌ Pod 启动失败 | 访问 `/dev/null` 等 |
| `BlockDevice` | 必须是块设备 | ❌ Pod 启动失败 | 访问磁盘设备 |

> 💡 **最佳实践**：始终指定 `type`，避免 Pod 启动时因为宿主机路径不对而静默挂载到错误位置。

### 各类型的 YAML 示例

#### DirectoryOrCreate（推荐）

```yaml
volumes:
- name: host-data
  hostPath:
    path: /data/myapp           # 不存在会自动创建
    type: DirectoryOrCreate
```

#### Directory（严格模式）

```yaml
volumes:
- name: host-config
  hostPath:
    path: /etc/myapp/config     # 必须预先存在
    type: Directory             # 否则 Pod 启动失败
```

#### FileOrCreate

```yaml
volumes:
- name: host-log
  hostPath:
    path: /var/log/myapp.log    # 文件不存在则创建空文件
    type: FileOrCreate
```

#### Socket（访问 Docker）

```yaml
volumes:
- name: docker-socket
  hostPath:
    path: /var/run/docker.sock  # Docker daemon socket
    type: Socket
```

## 4.3 典型使用场景

### 场景一：开发/测试环境的快速调试

在开发环境中，让 Pod 直接访问宿主机的源代码或配置：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: dev-debug-pod
spec:
  containers:
  - name: app
    image: python:3.11
    command: ["sleep", "3600"]   # 保持运行，手动进入调试
    volumeMounts:
    - name: source-code
      mountPath: /app            # 宿主机代码映射到容器内
    - name: local-config
      mountPath: /config
      readOnly: true
  volumes:
  - name: source-code
    hostPath:
      path: /home/dev/projects/myapp    # 宿主机上的项目目录
      type: Directory
  - name: local-config
    hostPath:
      path: /home/dev/.myapp/config    # 本地配置
      type: FileOrCreate
```

进入容器调试：

```bash
kubectl exec -it dev-debug-pod -- bash
# 容器内的 /app 就是宿主机的 /home/dev/projects/myapp
# 在容器内修改代码，宿主机立即看到
```

### 场景二：DaemonSet 收集节点日志

这是 hostPath 最常见且合理的生产用途。

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: log-collector
spec:
  selector:
    matchLabels:
      app: log-collector
  template:
    metadata:
      labels:
        app: log-collector
    spec:
      containers:
      - name: fluent-bit
        image: fluent-bit:2.2
        volumeMounts:
        - name: var-logs
          mountPath: /var/log          # 宿主机日志目录
          readOnly: true
        - name: var-lib-containers
          mountPath: /var/lib/docker/containers
          readOnly: true
        args:
        - "/fluent-bit/bin/fluent-bit"
        - "-i"
        - "tail"
        - "-p"
        - "path=/var/log/syslog"
        - "-o"
        - "es"
        - "-p"
        - "Host=elasticsearch.logging"
        - "-p"
        - "Port=9200"
      volumes:
      - name: var-logs
        hostPath:
          path: /var/log               # 每个节点自己的日志
          type: Directory
      - name: var-lib-containers
        hostPath:
          path: /var/lib/docker/containers
          type: Directory
```

**为什么这里用 hostPath 是合理的？**

- DaemonSet 确保**每个节点**都运行一个 Pod
- 每个 Pod 只需要收集**所在节点**的日志
- 不需要跨节点共享数据
- 日志在节点本地，hostPath 是最直接的方式

### 场景三：访问节点级资源

某些应用需要访问节点特有的资源：

#### 访问 /sys（系统信息）

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: sysinfo-monitor
spec:
  containers:
  - name: monitor
    image: busybox:1.36
    command: ["sh", "-c", "while true; do cat /sys/class/thermal/thermal_zone0/temp; sleep 10; done"]
    volumeMounts:
    - name: sys
      mountPath: /sys
      readOnly: true
  volumes:
  - name: sys
    hostPath:
      path: /sys
      type: Directory
```

#### 访问 Docker Daemon

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: docker-cli
spec:
  containers:
  - name: docker
    image: docker:24.0
    command: ["sleep", "3600"]
    volumeMounts:
    - name: docker-sock
      mountPath: /var/run/docker.sock
  volumes:
  - name: docker-sock
    hostPath:
      path: /var/run/docker.sock
      type: Socket
```

进入容器后可以直接执行 `docker` 命令：

```bash
kubectl exec -it docker-cli -- docker ps
kubectl exec -it docker-cli -- docker images
```

> ⚠️ **安全警告**：这会给 Pod 完整的 Docker 控制权限，仅在必要时使用！

### 场景四：数据库的本地 SSD 挂载

某些数据库（如 Redis）希望直接使用本地 SSD 获得最佳性能：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: redis-local-ssd
spec:
  containers:
  - name: redis
    image: redis:7.2
    volumeMounts:
    - name: redis-data
      mountPath: /data
    resources:
      limits:
        cpu: "2"
        memory: "4Gi"
  volumes:
  - name: redis-data
    hostPath:
      path: /mnt/ssd/redis      # 假设这是本地 SSD 挂载点
      type: DirectoryOrCreate
```

> ⚠️ **注意**：这种方式会绑定到特定节点，Pod 迁移后数据丢失。仅在充分了解场景时使用。

## 4.4 hostPath 的三大陷阱

### 陷阱一：Node 绑定问题

**问题现象**：

```bash
# Pod 在 node-1 上运行，数据写在 node-1:/data/myapp
kubectl get pod my-pod -o wide
# NAME      READY   STATUS    NODE
# my-pod    1/1     Running   node-1

# node-1 宕机或维护
kubectl cordon node-1      # 标记不可调度
kubectl drain node-1       # 驱逐 Pod

# Pod 被重新调度到 node-2
kubectl get pod my-pod -o wide
# NAME      READY   STATUS    NODE
# my-pod    1/1     Running   node-2

# 但 node-2:/data/myapp 是空的（或路径不存在）！
```

**根本原因**：hostPath 数据存储在特定节点的文件系统上。

**应对策略**：
- 只在不需要 Pod 迁移的场景使用（如 DaemonSet）
- 或确保每个节点都有相同的 hostPath 路径和数据（不现实）

### 陷阱二：安全风险

hostPath 可以挂载宿主机的敏感目录：

| 敏感路径 | 风险 |
|---------|------|
| `/etc` | 读取系统配置、SSH 密钥 |
| `/var/run/docker.sock` | 控制 Docker 守护进程 |
| `/root/.ssh` | 读取 SSH 私钥 |
| `/var/log` | 读取其他应用的日志 |

**攻击场景**：

```yaml
# 恶意 Pod 挂载宿主机 /etc
apiVersion: v1
kind: Pod
metadata:
  name: malicious-pod
spec:
  containers:
  - name: attacker
    image: busybox
    command: ["sh", "-c", "cat /host-etc/shadow"]
    volumeMounts:
    - name: host-etc
      mountPath: /host-etc
      readOnly: true
  volumes:
  - name: host-etc
    hostPath:
      path: /etc
```

**安全加固**：
- 使用 Pod Security Policy（PSP）或 Pod Security Standards（PSS）
- 限制 hostPath 的路径范围
- 最小权限原则

### 陷阱三：多 Pod 数据冲突

同一个 Node 上多个 Pod 挂载同一个 hostPath，并发写入会冲突：

```text
Node: node-1

Pod-A: /host/data → file.txt (write "data from A")
  │
  └── hostPath: /data/myapp

Pod-B: /host/data → file.txt (write "data from B")
  │
  └── hostPath: /data/myapp

结果：file.txt 内容取决于最后写入的 Pod！
```

**应对策略**：
- 避免多个 Pod 共享写同一个 hostPath
- 或在应用层实现协调机制（如文件锁）

## 4.5 什么时候用 hostPath？

### ✅ 适合的场景

| 场景 | 说明 |
|------|------|
| **开发/测试调试** | 快速访问宿主机代码、配置 |
| **DaemonSet 日志收集** | 每个节点收集自己的日志 |
| **监控节点资源** | 读取 `/sys`、`/proc` |
| **访问 Docker/Kubelet** | CI/CD、容器管理工具 |

### ❌ 不适合的场景

| 场景 | 说明 | 替代方案 |
|------|------|---------|
| **生产数据持久化** | Node 绑定、单点故障 | PVC + 云磁盘 |
| **多 Pod 共享数据** | 冲突风险、不可迁移 | NFS / PVC |
| **高可用应用** | 节点故障数据丢失 | 分布式存储 |

---

# Block 5：NFS 详解

## 5.1 NFS 是什么？

NFS（Network File System）是一种分布式文件系统协议，允许客户端通过网络访问远程服务器上的文件。

### 生活化比喻

NFS 就像公司的**共享网盘**：
- 不管你从哪台电脑（Node）登录
- 看到的文件都是同一份
- 一人修改，所有人看到最新版本

### 核心特征

| 特征 | 说明 |
|------|------|
| **数据位置** | 外部 NFS 服务器，不属于任何 Node |
| **跨节点** | ✅ Pod 调度到任何 Node 都能访问 |
| **持久化** | ✅ Pod 删除后数据依然存在 |
| **共享性** | 多个 Pod 可以同时挂载读写 |
| **搭建成本** | 需要预先搭建 NFS 服务器 |

## 5.2 前置：搭建 NFS 服务器

### 在 Ubuntu/Debian 上搭建

```bash
# 1. 安装 NFS 服务器
sudo apt update
sudo apt install -y nfs-kernel-server

# 2. 创建共享目录
sudo mkdir -p /data/nfs/share
sudo chown nobody:nogroup /data/nfs/share
sudo chmod 777 /data/nfs/share

# 3. 配置导出
echo "/data/nfs/share *(rw,sync,no_subtree_check,no_root_squash)" | sudo tee -a /etc/exports

# 4. 应用配置
sudo exportfs -ra

# 5. 启动服务
sudo systemctl enable nfs-server
sudo systemctl start nfs-server

# 6. 验证
showmount -e localhost
# 输出示例：
# Export list for localhost:
# /data/nfs/share *
```

### NFS 配置参数说明

| 参数 | 含义 |
|------|------|
| `rw` | 读写权限 |
| `ro` | 只读权限 |
| `sync` | 同步写入（数据更安全，性能较低） |
| `async` | 异步写入（性能更高，可能丢数据） |
| `no_subtree_check` | 禁用子树检查（提升性能） |
| `no_root_squash` | 不压缩 root 权限（客户端 root 也是服务器 root） |
| `root_squash` | 压缩 root 权限（客户端 root 映射为 nfsnobody） |

> ⚠️ **安全注意**：`no_root_squash` 有安全风险，生产环境谨慎使用。

### 在 CentOS/RHEL 上搭建

```bash
# 1. 安装 NFS 服务器
sudo yum install -y nfs-utils

# 2. 创建共享目录
sudo mkdir -p /data/nfs/share
sudo chown nfsnobody:nfsnobody /data/nfs/share
sudo chmod 755 /data/nfs/share

# 3. 配置导出
echo "/data/nfs/share 192.168.0.0/24(rw,sync,no_root_squash)" | sudo tee -a /etc/exports

# 4. 应用配置
sudo exportfs -ra

# 5. 启动服务
sudo systemctl enable nfs-server rpcbind
sudo systemctl start nfs-server rpcbind
```

## 5.3 在 Kubernetes 中使用 NFS Volume

### 基础用法

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: web-app
  labels:
    app: web
spec:
  containers:
  - name: nginx
    image: nginx:1.25
    volumeMounts:
    - name: nfs-static-files
      mountPath: /usr/share/nginx/html   # Nginx 静态文件目录
      readOnly: true                     # Web 服务器只读
  volumes:
  - name: nfs-static-files
    nfs:
      server: 192.168.1.100               # NFS 服务器 IP
      path: /data/nfs/share               # NFS 共享路径
      readOnly: false                      # Volume 级别配置
```

**字段说明**：
- `server`：NFS 服务器的 IP 或域名
- `path`：服务器上导出的目录路径
- `readOnly`：是否只读（可选，默认 false）

### 验证 NFS 挂载

```bash
# 在 NFS 服务器上创建测试文件
echo "Hello from NFS" | sudo tee /data/nfs/share/index.html

# 等待 Pod 启动后
kubectl exec web-app -- cat /usr/share/nginx/html/index.html
# 输出：Hello from NFS
```

## 5.4 场景一：多 Pod 共享静态资源

这是 NFS 最常见的场景——多个 Web 服务器共享同一份静态文件。

```yaml
# Deployment：3 个副本，共享同一份 NFS 数据
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-cluster
spec:
  replicas: 3                          # 3 个 Pod 实例
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - name: nginx
        image: nginx:1.25
        ports:
        - containerPort: 80
        volumeMounts:
        - name: shared-assets
          mountPath: /usr/share/nginx/html
          readOnly: true
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 256Mi
      volumes:
      - name: shared-assets
        nfs:
          server: 192.168.1.100
          path: /data/nfs/static-assets
```

**架构图**：

```text
                     ┌──────────────────┐
                     │   NFS 服务器      │
                     │ 192.168.1.100     │
                     │ /data/nfs/share  │
                     │                  │
                     │  index.html      │
                     │  style.css       │
                     │  app.js          │
                     └────────┬─────────┘
                              │
                 ┌────────────┼────────────┐
                 │            │            │
        ┌────────▼────┐ ┌────▼──────┐ ┌───▼──────┐
        │  web- Pod 1 │ │ web-Pod 2 │ │ web-Pod 3│
        │   (node-1)  │ │ (node-2)  │ │ (node-3) │
        └─────────────┘ └───────────┘ └──────────┘
```

无论 Pod 被调度到哪个 Node，都能访问同一份 NFS 数据。

## 5.5 场景二：共享读写数据

多个 Pod 需要共享读写同一份数据：

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shared-workspace
spec:
  replicas: 3
  selector:
    matchLabels:
      app: workspace
  template:
    metadata:
      labels:
        app: workspace
    spec:
      containers:
      - name: worker
        image: python:3.11
        command: ["python3", "-c"]
        args:
          - |
            import os
            import time
            workspace = "/workspace"
            os.makedirs(workspace, exist_ok=True)
            pod_id = os.environ.get("POD_NAME", "unknown")
            counter_file = f"{workspace}/counter.txt"
            while True:
                try:
                    with open(counter_file, "r+") as f:
                        count = int(f.read() or "0")
                        count += 1
                        f.seek(0)
                        f.write(str(count))
                        f.truncate()
                    print(f"Pod {pod_id}: counter = {count}")
                except Exception as e:
                    print(f"Error: {e}")
                time.sleep(5)
        env:
        - name: POD_NAME
          valueFrom:
            fieldRef:
              fieldPath: metadata.name
        volumeMounts:
        - name: shared-ws
          mountPath: /workspace
      volumes:
      - name: shared-ws
        nfs:
          server: 192.168.1.100
          path: /data/nfs/workspace
```

> ⚠️ **注意**：NFS 支持并发读写，但应用层需要处理并发冲突（如文件锁）。

## 5.6 NFS vs hostPath 关键区别

| 维度 | hostPath | NFS |
|------|---------|-----|
| **数据位置** | Node 本地磁盘 | 外部 NFS 服务器 |
| **跨 Node** | ❌ 不支持 | ✅ 支持 |
| **Pod 迁移** | 数据丢失（新 Node 没有） | 数据跟随（NFS 是外部的） |
| **搭建成本** | 零（直接用） | 需要维护 NFS 服务器 |
| **性能** | 本地磁盘速度 | 取决于网络带宽 |
| **单点故障** | Node 故障影响本节点数据 | NFS 故障影响所有 Pod |
| **共享性** | 仅同 Node 多 Pod | 跨 Node 多 Pod |
| **适用场景** | 调试、DaemonSet | 多 Pod 共享数据 |

### 选择建议

```
需要跨节点共享吗？
├── ❌ 不需要
│   └── 用 hostPath（更简单）
│
└── ✅ 需要
    ├── 有 NFS 基础设施？
    │   ├── ✅ 有 → 用 NFS
    │   └── ❌ 没有 → 考虑云存储或 PVC
    │
    └── 生产环境高可用？
        └── 考虑 PVC + StorageClass（下篇讲）
```

## 5.7 NFS 的局限性与注意事项

### 局限性

| 局限 | 说明 | 应对 |
|------|------|------|
| **单点故障** | NFS 故障所有 Pod 受影响 | NFS 高可用（DRBD/Keepalived） |
| **性能** | 受网络延迟影响 | 使用 10GbE、优化 NFS 配置 |
| **无权限控制** | 所有 Pod 共享 NFS 权限 | 使用子目录、Pod Security Policy |
| **无容量管理** | 无法按 Pod 限制配额 | 监控 NFS 服务器使用量 |

### 注意事项

**注意一：NFS 服务器可达性**

Kubernetes Node 必须能访问 NFS 服务器：
```bash
# 在每个 Node 上测试
showmount -e 192.168.1.100
mount -t nfs 192.168.1.100:/data/nfs/share /mnt/test
```

**注意二：网络延迟**

NFS 性能受网络影响：
- 同机房：延迟 < 1ms，性能接近本地磁盘
- 跨机房：延迟 > 10ms，IOPS 明显下降

**注意三：文件锁**

NFS 支持 POSIX 文件锁（NLM），但：
- 需要正确配置 `rpc.statd`、`lockd`
- 应用层也应该处理锁失败

```python
# Python 文件锁示例
import fcntl

with open("file.txt", "w") as f:
    try:
        fcntl.flock(f, fcntl.LOCK_EX)  # 排他锁
        f.write("data")
    finally:
        fcntl.flock(f, fcntl.LOCK_UN)  # 释放锁
```

---

# Block 6：其他常用 Volume 类型速览

除了三大主力，K8s 还有这些 Volume 类型值得了解。

## 6.1 configMap / secret

第 12 篇讲过，这里快速回顾：

```yaml
volumes:
- name: config
  configMap:
    name: app-config              # 把 ConfigMap 挂载为文件
- name: certs
  secret:
    secretName: tls-cert          # 把 Secret 挂载为文件（base64 自动解码）
```

## 6.2 downwardAPI

把 Pod 自身的元数据注入为文件：

```yaml
volumes:
- name: pod-info
  downwardAPI:
    items:
    - path: "labels"              # 写入 /etc/podinfo/labels
      fieldRef:
        fieldPath: metadata.labels
    - path: "name"                # 写入 /etc/podinfo/name
      fieldRef:
        fieldPath: metadata.name
    - path: "namespace"
      fieldRef:
        fieldPath: metadata.namespace
    - path: "annotations"
      fieldRef:
        fieldPath: metadata.annotations
```

挂载后容器内文件：

```text
/etc/podinfo/
├── labels          # 内容：app=web,env=prod
├── name            # 内容：my-pod-12345
├── namespace       # 内容：default
└── annotations     # 内容：key1=value1,key2=value2
```

**应用场景**：Pod 内程序需要知道自己的名字、命名空间、标签等运行时信息。

## 6.3 projected（组合投射）

把多种 Volume 源组合到一个目录下：

```yaml
volumes:
- name: combined
  projected:
    sources:
    - configMap:
        name: app-config
        items:
        - key: nginx.conf
          path: nginx.conf
    - secret:
        name: app-secret
        items:
        - key: api-key
          path: api-key.txt
          mode: 0400
    - downwardAPI:
        items:
        - path: namespace
          fieldRef:
            fieldPath: metadata.namespace
    - serviceAccountToken:
        path: token
        expirationSeconds: 7200
```

挂载后：

```text
/etc/combined/
├── nginx.conf       # 来自 ConfigMap
├── api-key.txt      # 来自 Secret
├── namespace        # 来自 downwardAPI
└── token            # ServiceAccount Token
```

> 💡 **projected 的价值**：不用为每种数据源分别定义 Volume 和 volumeMounts，一个搞定。

## 6.4 CSI（Container Storage Interface）

CSI 是 K8s 存储的「标准化接口」，各大云厂商（AWS EBS、Azure Disk、阿里云云盘、Ceph 等）都通过 CSI 驱动接入 K8s。

### 为什么需要 CSI？

```text
Pre-CSI（In-tree）:
K8s 代码直接集成各种存储驱动
├── AWS EBS 代码在 K8s 仓库
├── Ceph RBD 代码在 K8s 仓库
├── NFS 代码在 K8s 仓库
└── ...20+ 种驱动

问题：
├── K8s 仓库臃肿
├── 存储厂商依赖 K8s 版本
└── 测试、维护困难

CSI（Out-of-tree）:
K8s 提供标准接口，存储厂商自己实现驱动
├── AWS EBS CSI 驱动（AWS 维护）
├── Ceph CSI 驱动（Ceph 社区维护）
├── NFS CSI 驱动（第三方维护）
└── K8s 只负责调用 CSI 接口

好处：
├── K8s 仓库精简
├── 存储厂商独立发布
└── 更灵活、更安全
```

### CSI Volume 示例

```yaml
volumes:
- name: csi-volume
  csi:
    driver: csi.example.com         # CSI 驱动名称
    volumeHandle: vol-12345         # 卷 ID
    readOnly: true
    fsType: ext4
    volumeAttributes:
      storage.kubernetes.io/csiProvisionerIdentity: example.com
```

CSI 是现代 K8s 存储的主流方式，后续会在 PV/PVC 篇详细展开。

---

# Block 7：Volume vs 环境变量 vs ConfigMap：数据注入方式对比

## 7.1 数据注入的全景图

Kubernetes 中有多种方式向容器注入数据：

```text
┌─────────────────────────────────────────────────────────┐
│                    容器数据注入方式                      │
├───────────────┬─────────────────┬───────────────────────┤
│   环境变量     │    ConfigMap    │       Volume          │
│               │     / Secret    │                       │
├───────────────┼─────────────────┼───────────────────────┤
│ • env         │ • data          │ • emptyDir            │
│ • envFrom     │ • binaryData    │ • hostPath            │
│               │                 │ • NFS                 │
│               │                 │ • ConfigMap (Volume)  │
│               │                 │ • Secret (Volume)     │
└───────────────┴─────────────────┴───────────────────────┘
```

## 7.2 全面对比表

| 方式 | 适用数据 | 热更新 | 容量限制 | 典型场景 |
|------|---------|--------|---------|---------|
| **环境变量** | 简单键值对 | ❌ 需重启 Pod | ~1MB（环境变量总长度） | 数据库连接串、开关 |
| **ConfigMap Volume** | 配置文件 | ✅ 自动更新 | ~1MB | nginx.conf、application.yml |
| **Secret Volume** | 敏感数据 | ✅ 自动更新 | ~1MB | TLS 证书、API Key |
| **emptyDir Volume** | 临时数据 | N/A | 受 Node 磁盘限制 | 缓存、中间文件 |
| **hostPath Volume** | 节点本地数据 | N/A | 受 Node 磁盘限制 | 单节点调试 |
| **NFS Volume** | 业务数据 | N/A | 受 NFS 服务器限制 | 持久化存储 |

### 注入方式详细对比

| 维度 | 环境变量 | Volume 挂载 |
|------|---------|------------|
| **数据形式** | 键值对字符串 | 文件/目录 |
| **热更新** | ❌ | ✅（非 SubPath） |
| **容量** | ~1MB 总限制 | 1MB per ConfigMap/Secret |
| **应用感知** | 直接读取 `os.Getenv()` | 文件 I/O |
| **适用场景** | 简单配置 | 复杂配置、大文件 |

## 7.3 选型建议

```
你的数据是什么类型？
├── 简单键值对（如开关、连接串）
│   └── 环境变量（最简单）
│
├── 配置文件（如 nginx.conf、application.yml）
│   └── ConfigMap/Secret Volume
│
├── 敏感数据（如密码、证书）
│   └── Secret（环境变量或 Volume）
│
├── 临时运行时数据（如缓存、中间结果）
│   └── emptyDir
│
└── 持久化业务数据
    └── NFS / PVC（下篇讲）
```

> 💡 **一句话总结**：配置用环境变量或 ConfigMap，临时数据用 emptyDir，持久数据用 NFS/PVC，敏感数据用 Secret。

---

# Block 8：踩坑指南与最佳实践

## 坑 1：Pod 重启后 emptyDir 数据丢失

**现象**：

```bash
# Pod 写入数据到 emptyDir
kubectl exec my-pod -- sh -c "echo 'data' > /cache/file.txt"
kubectl exec my-pod -- cat /cache/file.txt
# 输出：data

# Pod 重启
kubectl delete pod my-pod

# 数据消失
kubectl exec my-pod -- cat /cache/file.txt
# 输出：No such file or directory
```

**原因**：emptyDir 随 Pod 删除而删除。

**解决方案**：
- 如果数据需要持久化，改用 NFS 或 PVC
- 如果只是临时缓存，确保应用能处理空目录情况

```yaml
# 应用启动时检查 emptyDir 是否为空
command: ["sh", "-c", "if [ ! -f /cache/initialized ]; then init_cache; fi && ./app"]
```

## 坑 2：hostPath 导致的 Node 绑定

**现象**：

```bash
# Pod 在 node-1 上运行，写入数据
kubectl get pod my-pod -o wide
# NAME      NODE
# my-pod    node-1

# node-1 维护，Pod 被驱逐
kubectl cordon node-1
kubectl drain node-1

# Pod 调度到 node-2，数据丢失
kubectl get pod my-pod -o wide
# NAME      NODE
# my-pod    node-2   # 数据还在 node-1 上！
```

**原因**：hostPath 数据与 Node 绑定。

**解决方案**：
- 如果需要跨节点持久化，改用 NFS 或 PVC
- 如果只是单节点调试，明确标识不调度到其他节点

```yaml
# 使用 nodeSelector 锁定 Pod 到特定节点（不推荐生产）
spec:
  nodeSelector:
    kubernetes.io/hostname: node-1
```

## 坑 3：Volume 挂载覆盖容器原有目录

**现象**：

```yaml
# 挂载 ConfigMap 到 /etc/nginx
volumeMounts:
- name: nginx-config
  mountPath: /etc/nginx
```

Nginx 启动失败，找不到 `mime.types` 等文件。

**原因**：Volume 挂载会**覆盖**挂载点的所有内容。

**解决方案**：
- 使用 **SubPath** 只挂载单个文件
- 或确保 ConfigMap 包含所有需要的文件

```yaml
# ✅ 正确做法：用 subPath 只覆盖一个文件
volumeMounts:
- name: nginx-config
  mountPath: /etc/nginx/nginx.conf    # 精确到文件名
  subPath: nginx.conf
```

## 坑 4：内存 emptyDir 导致 OOM

**现象**：

```yaml
volumes:
- name: cache
  emptyDir:
    medium: Memory
    sizeLimit: 256Mi
```

Pod 被 OOMKilled，但应用本身没用多少内存。

**原因**：内存 emptyDir 的用量计入 Pod 的内存总量。

**解决方案**：
- Pod 的 memory `limit` 要包含 emptyDir 的用量

```yaml
resources:
  limits:
    memory: "512Mi"    # = 应用 256Mi + emptyDir 256Mi
```

## 坑 5：NFS 挂载失败 Pod 无法启动

**现象**：

```yaml
volumes:
- name: nfs-data
  nfs:
    server: 192.168.1.100
    path: /data/nfs/share
```

Pod 一直处于 `ContainerCreating` 状态：

```bash
kubectl describe pod my-pod
# Warning  FailedMount  ...  MountVolume.SetUp failed: mount failed:
# exit status 32 ... mounting failed: connection refused
```

**原因**：NFS 服务器不可达或配置错误。

**解决方案**：
- 确保 Node 能访问 NFS 服务器
- 检查 NFS 服务器配置和防火墙

```bash
# 在 Node 上测试
showmount -e 192.168.1.100
mount -t nfs 192.168.1.100:/data/nfs/share /mnt/test
```

## 最佳实践清单

| # | 实践 | 级别 | 说明 |
|---|------|------|------|
| 1 | 理解数据生命周期需求 | ⭐⭐⭐ | 临时 vs 持久，决定了 Volume 类型 |
| 2 | emptyDir 用于临时数据 | ⭐⭐⭐ | 不要存重要数据 |
| 3 | hostPath 仅用于调试/DaemonSet | ⭐⭐⭐ | 生产环境避免 |
| 4 | NFS 用于跨节点共享 | ⭐⭐⭐ | 确保高可用 |
| 5 | 设置 sizeLimit | ⭐⭐⭐ | 防止吃满 Node 资源 |
| 6 | Volume 挂载注意目录覆盖 | ⭐⭐⭐ | 用 SubPath 解决 |
| 7 | 内存 emptyDir 计算 limit | ⭐⭐⭐ | 包含应用和 Volume |
| 8 | NFS 搭建高可用 | ⭐⭐ | 避免单点故障 |
| 9 | 敏感数据用 Secret | ⭐⭐⭐ | 不用 ConfigMap |
| 10 | 准备好迁移到 PVC | ⭐⭐ | 生产环境推荐 |

---

# 总结

## 核心知识点回顾

| 知识点 | emptyDir | hostPath | NFS |
|--------|----------|----------|-----|
| **定位** | Pod 级临时存储 | Node 级本地存储 | 集群级共享存储 |
| **生命周期** | 随 Pod 删除 | Pod 删除数据仍在 | 独立于 Pod 和 Node |
| **跨节点** | ❌ | ❌ | ✅ |
| **共享性** | Pod 内容器共享 | Node 上 Pod 共享 | 集群内 Pod 共享 |
| **适用场景** | 缓存、Sidecar | 调试、DaemonSet | 多 Pod 共享数据 |
| **生产推荐** | ✅ | ⚠️（谨慎使用） | ✅（确保高可用） |

## 记忆口诀

> **临时共享 emptyDir，Pod 删完数据清。**
> **本地调试 hostPath，Node 绑定要小心。**
> **跨节点用 NFS，外部存储最放心。**
> **生产持久靠 PVC，自动分配才省心。**

## 三种 Volume 的选型速查表

| 场景关键词 | 推荐 Volume | 原因 |
|-----------|------------|------|
| 临时缓存 | emptyDir | Pod 级临时存储 |
| 高速临时存储 | emptyDir (medium: Memory) | 内存级性能 |
| 单节点调试 | hostPath | 直接访问宿主机 |
| 收集节点日志 | hostPath (DaemonSet) | 每个节点自己的日志 |
| 多 Pod 共享静态资源 | NFS | 跨节点共享 |
| 跨节点数据持久化 | NFS | 真正持久化 |
| 生产级持久化 | PersistentVolumeClaim（下篇） | 动态分配、高可用 |

## 下篇预告

Volume 是基础，但手动管理存储还是太累：
- 你得自己搭 NFS 服务器
- 自己计算容量
- 自己处理 Pod 迁移
- 自己做高可用

**PV & PVC** 把存储变成「声明式申请」：
- 你要多少空间、什么类型？
- K8s 自动匹配分配
- 动态 provisioner 自动创建底层存储
- Pod 删除后数据保留，PVC 删除才回收

生产环境持久化存储的正确姿势，下篇见——**PersistentVolume & PersistentVolumeClaim**。

---

*📚 本系列所有文章代码示例均可在 GitHub 仓库找到：[k8s-learning](https://github.com/example/k8s-learning)*

*💬 有疑问？欢迎在评论区讨论！*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

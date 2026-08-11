# K8s StorageClass 动态存储：按需创建 PV，生产环境必备

> **系列**：「从零开始学 Kubernetes」第 17 篇
> **前置知识**：PV/PVC（第 16 篇）、Pod 基础

---

## 引言：PV/PVC 的最后一公里

上篇 PV/PVC 我们已经实现了存储的声明式管理——开发者只管写 PVC 说"我要 10Gi"，管理员提前创建好 PV，K8s 自动把两边绑上。这套机制在概念上很优雅，但你有没有发现一个前提条件？

**你得先有 PV。**

也就是说，管理员得提前知道：团队一共需要多少个 PV？每个多大？什么存储类型？放在哪个节点上？这些信息从哪来？难道管理员要找每个开发团队逐一确认，然后估算三个月的需求，提前把 PV 全建好？

这就像你开了一家酒店，结果每个房间都是提前固定好的——10 间大床房、5 间双床房、3 间套房。如果今天突然来了一波商务团要 20 间大床房呢？或者游客多了要更多双床房？你只能临时改建，手忙脚乱。

静态 PV 的痛点总结一下：

- **管理员负担重**：需要提前预估需求、手动创建 PV
- **容量浪费**：估多了浪费存储资源，估少了开发等得着急
- **不够灵活**：存储类型固定，新业务上线可能发现没有合适的 PV
- **运维成本高**：PV 数量多了之后管理本身就是个负担

StorageClass 就是来解决这个问题的。它的核心理念就一句话：**不再手动创建 PV，而是根据 PVC 的需求自动创建**。像酒店按需开房一样——客人来了，前台说"大床房一间"，系统自动分配一间空闲的大床房，甚至临时装修出一间来。

这就是 Kubernetes 的**动态存储供给（Dynamic Provisioning）**。

---

## 为什么需要 StorageClass：静态 vs 动态

### 两种供给模式

Kubernetes 的存储供给分两种模式：

| 特性 | 静态供给（Static） | 动态供给（Dynamic） |
|------|-------------------|-------------------|
| PV 创建方式 | 管理员手动创建 | 由 StorageClass 自动创建 |
| 前置条件 | PV 必须提前存在 | 只需定义好 StorageClass |
| 适用场景 | 存储类型固定、需求可预测 | 存储需求多变、云原生环境 |
| 管理负担 | 高（逐个创建和管理 PV） | 低（配置一次，自动运行） |
| 扩展性 | 差（PV 数量有上限） | 好（按需创建，几乎无限） |
| 典型代表 | NFS 静态 PV、HostPath | 云盘 EBS/PD、NFS CSI |
| 出错率 | 高（手动操作容易配错） | 低（模板化创建，参数统一） |

**打个比方**：静态供给就像你在家里提前囤了一箱子泡面，饿了拿一包吃；动态供给就像你点外卖，想吃什么现点什么，商家现做。

静态供给的问题在于——你囤的泡面可能过期（容量浪费），也可能不够吃（容量不足），而且万一你想吃火锅了呢（类型不匹配）？

### 动态供给的工作流程

动态供给的完整流程是这样的：

```
开发者创建 PVC（指定 StorageClass）
        │
        ▼
K8s 检测到 PVC 还没有绑定 PV
        │
        ▼
K8s 查找 PVC 指定的 StorageClass
        │
        ▼
StorageClass 中的 Provisioner 被触发
        │
        ▼
Provisioner 调用后端存储 API，创建实际的存储卷
        │
        ▼
Provisioner 在 K8s 中创建对应的 PV 对象
        │
        ▼
K8s 将 PVC 与新创建的 PV 绑定
        │
        ▼
Pod 可以使用 PVC 了
```

关键点在于：**整个流程是全自动的**，开发者只需要写一个 PVC，剩下的交给 StorageClass 和 Provisioner。

---

## StorageClass 概念详解

一句话总结：**StorageClass 是存储的"蓝图纸"，它定义了用哪家的存储、怎么创建、创建多大、用完怎么回收。**

### StorageClass 的 YAML 结构

先看一个完整的 StorageClass 示例：

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-ssd          # StorageClass 的名字
  annotations:
    storageclass.kubernetes.io/is-default-class: "true"  # 设为默认
provisioner: ebs.csi.aws.com        # 存储供应商（Provisioner）
parameters:                         # 供应商特定的参数
  type: gp3                         # EBS 卷类型
  iops: "3000"                      # IOPS
  throughput: "125"                 # 吞吐量 MB/s
  encrypted: "true"                  # 加密
reclaimPolicy: Delete               # 回收策略
volumeBindingMode: WaitForFirstConsumer  # 绑定模式
allowVolumeExpansion: true          # 允许扩容
```

每个字段都有讲究，我们逐一拆解。

### Provisioner：谁来干活

Provisioner 是 StorageClass 最核心的字段，它决定了**用哪种存储后端来创建 PV**。

可以把 Provisioner 理解为一个"施工队"——你说要建一栋房子（PV），Provisioner 决定是用钢筋混凝土（云盘）、木头（NFS）还是帐篷（Local PV）来建。

常见的 Provisioner：

| Provisioner | 存储类型 | 说明 |
|------------|---------|------|
| `kubernetes.io/no-provisioner` | 无（静态） | 不支持动态供给，等于没有 Provisioner |
| `nfs.csi.k8s.io` | NFS | NFS CSI Driver，社区维护 |
| `ebs.csi.aws.com` | AWS EBS | AWS 弹性块存储 |
| `pd.csi.storage.gke.io` | GCE Persistent Disk | Google Cloud |
| `disk.csi.azure.com` | Azure Disk | 微软 Azure |
| `local.csi.k8s.io` | 本地磁盘 | Local PV CSI（实验性） |
| `cephfs.csi.ceph.com` | CephFS | Ceph 分布式文件系统 |
| `rancher.io/local-path` | 节点本地路径 | Rancher 提供的轻量方案 |

**注意区分**：Provisioner 有两种前缀风格：
- `kubernetes.io/` 前缀：Kubernetes 内置的 in-tree provisioner（正在逐步废弃）
- `*.csi.*` 后缀：基于 CSI（Container Storage Interface）的外部 provisioner（推荐使用）

CSI 是什么？我们专门聊一下。

### CSI：Container Storage Interface

CSI（Container Storage Interface）是 Kubernetes 与存储系统之间的**标准接口协议**。你可以把它理解为存储界的 USB 接口——不管你是什么牌子的 U 盘，只要符合 USB 协议，插上就能用。

在 CSI 出现之前，Kubernetes 的存储驱动是**in-tree（内置）**的——每增加一种存储类型，就要修改 Kubernetes 核心代码。这导致：
- K8s 代码越来越臃肿
- 存储厂商发版要等 K8s 发版
- 出了 bug 要修复整个 K8s

CSI 把存储驱动从 K8s 核心中解耦出来了：

```
┌─────────────────────────────────────────┐
│           Kubernetes                    │
│  ┌───────────────┐  ┌────────────────┐  │
│  │   CSI Controller│  │  CSI Node     │  │
│  │   (控制面)     │  │  Driver        │  │
│  └───────┬───────┘  └───────┬────────┘  │
│          │                  │            │
└──────────┼──────────────────┼────────────┘
           │ CSI gRPC 接口     │
    ┌──────┴──────┐    ┌──────┴──────┐
    │  存储系统 A   │    │  存储系统 B   │
    │  (AWS EBS)   │    │  (NFS)      │
    └─────────────┘    └─────────────┘
```

存储厂商只需要写一个 CSI Driver，实现了 CSI 定义的 gRPC 接口，就能接入 Kubernetes，不需要改 K8s 代码。K8s v1.30 已经完全基于 CSI 架构，in-tree provisioner 在后续版本会被移除。

### Parameters：供应商专属参数

不同的 Provisioner 支持不同的参数。就像同样是建房子，钢筋混凝土需要指定标号，木结构需要指定木材种类。

```yaml
# AWS EBS 的参数
parameters:
  type: gp3
  iops: "3000"
  throughput: "125"
  fsType: ext4          # 文件系统类型
  encrypted: "true"

# NFS CSI 的参数
parameters:
  server: "192.168.1.100"
  share: "/nfs/data"
  mountOptions: "nfsvers=4.1"
```

Parameters 是什么完全取决于你用的 Provisioner，需要查对应的文档。但有几个通用概念：
- `fsType`：文件系统类型（ext4, xfs, nfs 等）
- 存储性能参数：IOPS、吞吐量、类型等
- 安全参数：加密、访问控制等

### ReclaimPolicy：回收策略

当 PVC 被删除后，对应的 PV 怎么处理？

| 策略 | 行为 | 适用场景 |
|------|------|---------|
| `Delete` | PV 和后端存储一起删除 | 临时数据、测试环境 |
| `Retain` | PV 保留，手动清理后端存储 | 重要数据、生产环境 |

对于动态供给的 PV：
- **Delete** 模式：PVC 删除后，Provisioner 会自动调用后端 API 删除存储卷（比如删除 AWS EBS 卷）
- **Retain** 模式：PV 对象保留，后端存储也保留，但变成 Released 状态，需要管理员手动处理

**生产环境建议**：重要数据用 `Retain`，避免误删 PVC 导致数据丢失。临时数据（CI/CD 产物、缓存）用 `Delete`，自动回收不占空间。

### VolumeBindingMode：绑定模式

这个字段决定了 **PVC 和 PV 什么时候绑定**，是 StorageClass 最容易被忽略但极其重要的参数。

#### Immediate（立即绑定）

```yaml
volumeBindingMode: Immediate
```

PVC 创建后立即绑定 PV，**不等 Pod 调度**。这意味着：
- PV 创建后马上就能用
- 但 K8s 不知道 Pod 会调度到哪个节点
- 可能出现 PV 和 Pod 不在同一可用区（AZ）的情况（云环境）

#### WaitForFirstConsumer（等待首个消费者）

```yaml
volumeBindingMode: WaitForFirstConsumer
```

PVC 创建后**不立即绑定**，而是等到第一个使用该 PVC 的 Pod 出现时才绑定。这时候 K8s 已经知道了 Pod 调度到哪个节点（哪个可用区），Provisioner 可以在正确的 AZ 创建存储卷。

```
场景：AWS 有 us-east-1a 和 us-east-1b 两个可用区

Immediate 模式：
  PVC → 立即在 us-east-1a 创建 EBS → Pod 被调度到 us-east-1b → ❌ 跨 AZ，无法挂载

WaitForFirstConsumer 模式：
  PVC → 不绑定 → Pod 被调度到 us-east-1b → 在 us-east-1b 创建 EBS → ✅ 同 AZ
```

**这个概念叫"拓扑感知调度（Topology Aware Scheduling）"**，对于多 AZ 的云环境至关重要。

**选型建议**：
- 单节点/单 AZ 环境：`Immediate`，简单直接
- 多 AZ 云环境（AWS/GCP/Azure）：**必须用 `WaitForFirstConsumer`**，否则大概率出问题
- 有状态应用（MySQL/Redis）：**推荐 `WaitForFirstConsumer`**，确保存储和数据在同一节点

### AllowVolumeExpansion：允许扩容

```yaml
allowVolumeExpansion: true
```

设置为 `true` 后，PVC 可以请求更大的容量，Provisioner 会自动扩容后端存储。比如 PVC 原来申请 10Gi，后来发现不够，可以改成 20Gi。

但要注意几个限制：
- **只能扩容，不能缩容**
- 不是所有 Provisioner 都支持（大部分主流的都支持）
- 扩容可能需要 Pod 重新挂载才能看到新容量（文件系统层面可能需要 resize）

实际扩容操作：

```bash
# 修改 PVC 的 requests.storage
kubectl patch pvc my-data -p '{"spec":{"resources":{"requests":{"storage":"20Gi"}}}}'

# 查看 PVC 状态
kubectl get pvc my-data
# NAME     STATUS   VOLUME                                     CAPACITY   ACCESS MODES
# my-data  Bound    pvc-xxxx                                   20Gi       RWO
```

### Default StorageClass：默认存储类

当 PVC 没有指定 `storageClassName` 时，K8s 会使用默认的 StorageClass。设置方法是通过 annotation：

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-ssd
  annotations:
    storageclass.kubernetes.io/is-default-class: "true"   # 设为默认
provisioner: ebs.csi.aws.com
```

**注意事项**：
- 一个集群只能有一个默认 StorageClass
- 如果 PVC 指定了 `storageClassName: ""`（空字符串），则不使用动态供给，回退到静态模式
- 用 `kubectl get storageclass` 查看，默认的会标记为 `(default)`

```bash
kubectl get sc
# NAME       PROVISIONER             RECLAIMPOLICY   VOLUMEBINDINGMODE
# fast-ssd   ebs.csi.aws.com        Delete          WaitForFirstConsumer
# slow-hdd (default)  ebs.csi.aws.com   Delete   Immediate
```

---

## 常见 Provisioner 详解

### kubernetes.io/no-provisioner：静态标记

这是一个特殊的 Provisioner，它**不做任何动态供给**。它的存在是为了给本地存储打标记，配合 VolumeBindingMode 使用。

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: local-storage
provisioner: kubernetes.io/no-provisioner
volumeBindingMode: WaitForFirstConsumer
```

这种 StorageClass 的用途是：管理员提前创建好 Local PV，这些 PV 通过 label selector 和节点绑定。当 PVC 指定 `storageClassName: local-storage` 时，PVC 不会立即绑定，而是等 Pod 调度到对应节点后，再绑定该节点上的 Local PV。

简单说：**它不是真的"动态供给"，而是"延迟绑定静态 PV"**。

### NFS CSI Driver：网络文件系统

NFS 是 Kubernetes 环境中最常用的共享存储之一——便宜、简单、跨节点共享。NFS CSI Driver 让你可以用 StorageClass 的方式动态创建 NFS 目录。

优点：
- 成本低（一台 NFS 服务器就行）
- 多节点共享（一个 PV 可以被多个 Pod 读写）
- 适合存储配置文件、上传文件等

缺点：
- 性能有天花板（网络 IO）
- 单点故障（NFS 服务器挂了就全挂）
- 不适合数据库类 IO 密集应用

### 云厂商 CSI：EBS / Persistent Disk / Azure Disk

云厂商的 CSI Driver 是生产环境最常用的方案：

| 云厂商 | Provisioner | 特点 |
|-------|-------------|------|
| AWS | `ebs.csi.aws.com` | gp3 性价比高，io2 极致性能 |
| GCP | `pd.csi.storage.gke.io` | 标准/SSD/balanced 三种 |
| Azure | `disk.csi.azure.com` | Ultra Disk 支持可调 IOPS |

云盘的特点：
- **高性能**：SSD 级别 IO
- **按需计费**：用多少付多少
- **快照备份**：云厂商原生支持
- **跨 AZ 限制**：EBS 只能在同一个 AZ 内挂载

以 AWS EBS 为例，常用的卷类型：

| 类型 | 适用场景 | 最大 IOPS | 最大吞吐 |
|------|---------|----------|---------|
| `gp3` | 通用推荐 | 16,000 | 1,000 MB/s |
| `gp2` | 旧版通用 | 16,000 | 250 MB/s |
| `io2` | 极致性能 | 64,000 | 4,000 MB/s |
| `st1` | 吞吐密集 | — | 500 MB/s |
| `sc1` | 冷存储 | — | 250 MB/s |

**gp3 是 v1.30 时代的默认推荐**——价格比 gp2 便宜，性能反而更好，IOPS 和吞吐量都翻了 4 倍。

### Local Persistent Volume：节点本地存储

Local PV 使用节点上的本地磁盘，不走网络。适合对性能要求极高、不需要跨节点迁移的场景（比如数据库的 WAL 日志）。

```yaml
# Local PV 示例（静态供给）
apiVersion: v1
kind: PersistentVolume
metadata:
  name: local-pv-ssd
spec:
  capacity:
    storage: 100Gi
  volumeMode: Filesystem
  accessModes:
  - ReadWriteOnce
  persistentVolumeReclaimPolicy: Delete
  storageClassName: local-storage
  local:
    path: /mnt/ssd/data     # 节点上的路径
  nodeAffinity:              # 绑定到特定节点
    required:
      nodeSelectorTerms:
      - matchExpressions:
        - key: kubernetes.io/hostname
          operator: In
          values:
          - node-1
```

Local PV 的特点：
- **极低延迟**：不走网络，直接本地磁盘 IO
- **节点绑定**：Pod 必须调度到该节点才能使用
- **数据风险**：节点故障 = 数据丢失（除非有副本）

---

## 实战：创建 NFS StorageClass

接下来我们完整走一遍 NFS 动态供给的流程。假设你已经有一个 NFS 服务器（比如 `192.168.1.100`，共享路径 `/export`）。

### 第一步：安装 NFS CSI Driver

Kubernetes 的 CSI Driver 通常通过 Helm 或 YAML 清单安装。NFS CSI Driver 由 Kubernetes SIG-Storage 社区维护。

```bash
# 添加 Helm repo
helm repo add csi-driver-nfs https://raw.githubusercontent.com/kubernetes-csi/csi-driver-nfs/master/charts

# 安装 NFS CSI Driver
helm install csi-driver-nfs csi-driver-nfs/csi-driver-nfs \
  --namespace kube-system \
  --set controller.replicas=1

# 等待所有 Pod 就绪
kubectl -n kube-system get pods -l app=csi-driver-nfs-controller
kubectl -n kube-system get pods -l app=csi-driver-nfs-node
```

安装后你应该能看到：
- **Controller**：负责创建/删除 NFS 共享目录（运行在控制面）
- **Node**：负责在节点上挂载/卸载 NFS（每个节点一个）

```bash
kubectl get csidrivers
# NAME             ATTACHREQUIRED   PODINFOONMOUNT
# nfs.csi.k8s.io   false            false
```

看到 `nfs.csi.k8s.io` 就说明 CSI Driver 安装成功了。

### 第二步：创建 StorageClass

```yaml
# nfs-storageclass.yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: nfs-csi
  annotations:
    storageclass.kubernetes.io/is-default-class: "true"   # 设为默认
provisioner: nfs.csi.k8s.io
parameters:
  server: "192.168.1.100"       # NFS 服务器地址
  share: "/export"              # NFS 共享根目录
  # server: nfs-server.default.svc.cluster.local  # 如果 NFS 跑在 K8s 里，可以用 service DNS
reclaimPolicy: Retain           # 保留数据
volumeBindingMode: Immediate    # NFS 跨节点可用，不需要 WaitForFirstConsumer
```

这里解释几个关键点：
- `server` + `share`：告诉 Provisioner NFS 在哪里。创建 PV 时，Provisioner 会在 `/export` 下创建子目录
- `volumeBindingMode: Immediate`：因为 NFS 是网络存储，任何节点都能挂载，不需要等 Pod 调度
- `reclaimPolicy: Retain`：PVC 删除后保留 NFS 目录，避免误删数据

```bash
kubectl apply -f nfs-storageclass.yaml

kubectl get sc
# NAME     PROVISIONER      RECLAIMPOLICY   VOLUMEBINDINGMODE   DEFAULT
# nfs-csi  nfs.csi.k8s.io   Retain          Immediate            true
```

### 第三步：创建 PVC（不需要创建 PV！）

这就是动态供给的精髓——**你只写 PVC，PV 自动出现**。

```yaml
# my-pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: my-app-data
spec:
  accessModes:
  - ReadWriteMany        # NFS 支持多个 Pod 同时读写
  resources:
    requests:
      storage: 5Gi        # 我要 5G
  storageClassName: nfs-csi  # 使用 NFS StorageClass
```

```bash
kubectl apply -f my-pvc.yaml

# 看看发生了什么
kubectl get pvc
# NAME          STATUS   VOLUME                                     CAPACITY   ACCESS MODES
# my-app-data   Bound    pvc-3a4b5c6d-7e8f-...                    5Gi        RWX

# 自动创建的 PV！你没手动创建过它
kubectl get pv
# NAME                                       CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS
# pvc-3a4b5c6d-7e8f-...                      5Gi        RWX            Retain           Bound
```

注意看 PV 的名字——它是自动生成的（以 `pvc-` 开头），这就是动态供给的证据。

去看看 NFS 服务器上发生了什么：

```bash
# 在 NFS 服务器上
ls /export/
# pvc-3a4b5c6d-7e8f-...    # 自动创建的目录
```

Provisioner 在 NFS 服务器的 `/export` 下自动创建了一个以 PVC UID 命名的目录，PV 挂载的就是这个目录。

### 第四步：创建 Pod 验证

```yaml
# my-app.yaml
apiVersion: v1
kind: Pod
metadata:
  name: nfs-test-pod
spec:
  containers:
  - name: app
    image: nginx
    volumeMounts:
    - name: data
      mountPath: /usr/share/nginx/html   # 挂载到容器内
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: my-app-data              # 引用 PVC
```

```bash
kubectl apply -f my-app.yaml

# 验证挂载
kubectl exec -it nfs-test-pod -- df -h /usr/share/nginx/html
# Filesystem      Size  Used Avail Use% Mounted on
# 192.168.1.100:/export/pvc-3a4b5c6d-...  50G  5.0G   45G  10% /usr/share/nginx/html

# 写入测试数据
kubectl exec nfs-test-pod -- sh -c "echo 'Hello from NFS!' > /usr/share/nginx/html/index.html"

# 删除 Pod 后数据还在
kubectl delete pod nfs-test-pod

# 创建新 Pod 验证数据持久化
kubectl apply -f my-app.yaml
kubectl exec nfs-test-pod -- cat /usr/share/nginx/html/index.html
# Hello from NFS!   ← 数据果然还在
```

这就是动态供给的完整闭环：**创建 PVC → 自动创建 PV → 自动创建 NFS 目录 → Pod 使用 → 删除 Pod 后数据持久 → 切换 Pod 后数据依然可用**。

整个过程你不需要手动创建任何一个 PV、不需要 SSH 到 NFS 服务器创建目录、不需要配置任何挂载。StorageClass 和 CSI Driver 把这些脏活全干了。

---

## 实战：云环境 StorageClass（AWS EBS）

如果你在 AWS 上跑 Kubernetes（EKS），动态供给就更有价值了——直接按需创建 EBS 卷。

### AWS EBS CSI Driver 安装

如果你用的是 EKS，EBS CSI Driver 可以通过 EKS Add-on 一键安装：

```bash
# 通过 eksctl 安装
eksctl create addon \
  --name aws-ebs-csi-driver \
  --cluster my-cluster \
  --force

# 或者通过 Helm（更灵活）
helm repo add aws-ebs-csi-driver \
  https://kubernetes-sigs.github.io/aws-ebs-csi-driver

helm install aws-ebs-csi-driver aws-ebs-csi-driver/aws-ebs-csi-driver \
  --namespace kube-system
```

### 创建 EBS StorageClass

```yaml
# ebs-storageclass.yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: ebs-gp3
  annotations:
    storageclass.kubernetes.io/is-default-class: "true"
provisioner: ebs.csi.aws.com
parameters:
  type: gp3                  # gp3 卷类型（推荐）
  iops: "3000"               # 基线 IOPS
  throughput: "125"          # 吞吐量 MB/s
  encrypted: "true"         # 启用加密
  fsType: ext4               # 文件系统
reclaimPolicy: Delete
volumeBindingMode: WaitForFirstConsumer    # 多 AZ 必须用这个
allowVolumeExpansion: true    # 允许扩容
```

**关键点**：
- `volumeBindingMode: WaitForFirstConsumer`——AWS 有多个可用区，EBS 不能跨 AZ 挂载，所以必须等 Pod 调度后再在正确的 AZ 创建 EBS 卷
- `allowVolumeExpansion: true`——gp3 支持在线扩容，打开这个选项
- `encrypted: "true"

---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

# StatefulSet：有状态应用的正确姿势

> 前情回顾：上一篇我们聊了 **Horizontal Pod Autoscaler**——那个根据 CPU/内存等指标自动调整 Pod 副本数量的「弹性伸缩专家」。流量高峰自动扩容，流量低谷自动缩容，让资源利用率和响应速度达到最佳平衡。我们深入了解了它的指标体系、伸缩策略、冷却机制以及生产实战中的最佳实践。

今天，我们要聊一个更贴近数据层的话题——**有状态应用管理**。

你用 Kubernetes 部署 MySQL 主从集群，会遇到这样的问题：Pod 重启后名字变了、数据丢了、主从关系乱了。部署 Redis Cluster，节点发现失败，因为 Pod 名字是随机的。部署 Kafka，broker.id 每次启动都变，消费者组乱了。

这些问题，Deployment 统统解决不了。

这就引出了 Kubernetes 有状态应用管理的正确姿势——**StatefulSet**。

---

## 为什么要学 StatefulSet？

想象一下，你在管理一个公司的员工工位系统。

**Deployment 的逻辑**：员工不关心坐哪个工位，来了就随便找个空位坐，名字叫「员工-A7B3」「员工-C2D5」。离职了就换个人来，继承这个工位。

**StatefulSet 的逻辑**：每个员工有**固定的工位号**：001、002、003……今天张三坐 001，明天张三请假，工位 001 空着。后天张三回来，还是坐 001。而且工位 001 里有张三的私人物品（抽屉里的文件、电脑里的数据），换了人就不对了。

- **无状态应用**（Web 服务）→ Deployment → 随便哪个 Pod 都能替代
- **有状态应用**（数据库、MQ）→ StatefulSet → 每个实例有独特身份和持久数据

这就是 StatefulSet 的核心哲学：**稳定标识 + 持久存储 + 有序操作**。

---

# Block 1：为什么 Deployment 管不了有状态应用

## 1.1 有状态应用的核心需求

让我们先看一个真实的场景：**部署 MySQL 主从集群**。

MySQL 主从复制需要满足以下条件：

| 需求 | 说明 | 为什么重要 |
|------|------|-----------|
| **稳定标识** | 主库叫 `mysql-master`，从库叫 `mysql-slave-1` | 应用连接字符串不能变 |
| **固定编号** | 从库编号固定（server-id=10, 11, 12） | 重启后编号不能变，否则主从断开 |
| **持久存储** | 每个实例有自己的数据目录 | Pod 重建后数据必须还在 |
| **有序启动** | 主库先启动，从库后启动 | 从库需要连接主库同步数据 |
| **有序停止** | 停止时先停从库，后停主库 | 保证数据一致性 |
| **网络稳定** | 实例间通过固定地址通信 | IP 变了要能自动找到 |

用 Deployment 会怎样？**全做不到。**

## 1.2 Deployment 的随机名字问题

```bash
# Deployment 创建的 Pod 名字
nginx-deployment-7d8f9c6b5-x2k4p   ← 随机后缀
nginx-deployment-7d8f9c6b5-9zm4r
nginx-deployment-7d8f9c6b5-5p8q2

# Pod 重建后名字变了
nginx-deployment-7d8f9c6b5-x2k4p   ← OOM 被杀
nginx-deployment-7d8f9c6b5-x2k4p   ← ReplicaSet 重建
# 新名字：nginx-deployment-7d8f9c6b5-l8t3w  ← 完全不一样！
```

对于无状态应用（如 Nginx），这没问题。但对于 MySQL？

```
应用配置文件：db_host=mysql-0.mysql.default.svc.cluster.local

Pod 重建：mysql-0 不见了，新 Pod 叫 mysql-7d8f9c6b5-l8t3w

结果：应用连不上数据库了！
```

## 1.3 Deployment 的存储绑定问题

Deployment 的 Volume 模板：

```yaml
# Deployment 的 volumeClaimTemplates（实际上 Deployment 不支持这个）
# Deployment 只能用 PVC 的名字引用，不支持模板化创建
```

Deployment 不支持 `volumeClaimTemplates`，这意味着：

| 方式 | 问题 |
|------|------|
| **手动创建 PVC** | 需要提前知道 Pod 数量，缩容时手动删 |
| **使用 StatefulSet** | 自动为每个 Pod 创建独立 PVC |

即使你手动为 Deployment 创建了 PVC，Deployment 也无法保证：
- Pod A 重建后，还是挂载回原来的 PVC-A
- 可能 Pod A 挂载到 PVC-B，数据就乱了

## 1.4 Deployment 的并发启动问题

Deployment 的 ReplicaSet **并发创建**所有 Pod：

```text
时间轴：
0s  → rs-abc123 创建 3 个 Pod（并发）
5s  → Pod-1 Ready
7s  → Pod-2 Ready
9s  → Pod-3 Ready
```

对于 MySQL 主从：

```
需求：主库先启动（10s），从库后启动（等待主库就绪）

Deployment 并发启动：
- 主库和从库同时启动
- 从库连不上主库（主库还在初始化）
- 主从复制失败 ❌
```

## 1.5 完整对比表

| 维度 | Deployment | StatefulSet |
|------|-----------|-------------|
| **Pod 名称** | `name-随机hash` | `name-0`, `name-1`, `name-2` |
| **名称稳定性** | ❌ 重建后名字改变 | ✅ 编号永远不变 |
| **创建顺序** | 并发创建 | 正序 0→N，等前一个就绪 |
| **删除顺序** | 并发删除 | 逆序 N→0 |
| **更新顺序** | 随机（取决于控制器） | 逆序 N→0 |
| **存储绑定** | 需手动管理 PVC | 自动为每个 Pod 创建 PVC |
| **存储稳定性** | ❌ 可能挂载到不同 PVC | ✅ Pod 永远挂载同一个 PVC |
| **网络标识** | Service 负载均衡 | Headless Service，每个 Pod 有独立 DNS |
| **典型用途** | Web 服务、API 服务 | 数据库、MQ、缓存集群 |

> 💡 **一句话总结**：Deployment 管「随时可替换」的无状态服务，StatefulSet 管「替换后必须还是原来那个」的有状态服务。

---

# Block 2：StatefulSet 的三大核心保证

StatefulSet 通过**三大核心保证**解决了有状态应用的所有问题。

## 保证一：稳定的网络标识

### Pod 命名规则

StatefulSet 创建的 Pod 有**固定的命名规则**：

```text
{statefulset-name}-{ordinal-index}

示例：
StatefulSet: mysql
Replicas: 3

Pod 名称：
- mysql-0
- mysql-1
- mysql-2
```

这个编号有**三个关键特性**：

1. **从 0 开始**：永远是 0、1、2……不会跳号
2. **固定不变**：Pod 被删除重建后，编号还是原来的
3. **单调递增**：扩容时编号递增，不会重用旧编号

### 完整的生命周期演示

```bash
# 创建 StatefulSet
kubectl apply -f mysql-statefulset.yaml

# 观察创建过程（正序）
kubectl get pods -w -l app=mysql

# 输出：
NAME      READY   STATUS    AGE
mysql-0   0/1     Pending   0s    ← 先创建 0
mysql-0   0/1     ContainerCreating   5s
mysql-0   1/1     Running   10s      ← 0 就绪后，才创建 1
mysql-1   0/1     Pending   11s
mysql-1   0/1     ContainerCreating   16s
mysql-1   1/1     Running   21s      ← 1 就绪后，才创建 2
mysql-2   0/1     Pending   22s
mysql-2   0/1     ContainerCreating   27s
mysql-2   1/1     Running   32s
```

现在删除 Pod-1，观察重建过程：

```bash
kubectl delete pod mysql-1

# 输出：
NAME      READY   STATUS    AGE
mysql-0   1/1     Running   5m
mysql-1   1/1     Running   4m
mysql-2   1/1     Running   3m
mysql-1   0/1     Terminating   0s    ← 删除
mysql-1   0/1     Terminating   1s
mysql-1   0/1     Pending   2s      ← 重建，名字还是 mysql-1
mysql-1   0/1     ContainerCreating   7s
mysql-1   1/1     Running   12s     ← 编号没变！
```

### Headless Service 与稳定的 DNS

光有稳定名字还不够，应用需要通过**稳定的 DNS 名字**来连接。这需要配合 **Headless Service**。

```yaml
---
# Headless Service（clusterIP: None）
apiVersion: v1
kind: Service
metadata:
  name: mysql-headless
spec:
  clusterIP: None           # 关键！设为 None 才是 Headless
  selector:
    app: mysql
  ports:
  - port: 3306
    targetPort: 3306
```

Headless Service 创建后，每个 Pod 有**独立的 DNS 记录**：

```text
DNS 格式：
{pod-name}.{service-name}.{namespace}.svc.cluster.local

实际例子：
mysql-0.mysql-headless.default.svc.cluster.local  → 10.244.1.5
mysql-1.mysql-headless.default.svc.cluster.local  → 10.244.2.3
mysql-2.mysql-headless.default.svc.cluster.local  → 10.244.3.7
```

**关键特性**：

1. **Pod 名字在 DNS 中**：不是普通的 Service DNS（如 `mysql-headless.default.svc.cluster.local`），而是每个 Pod 都有独立记录
2. **IP 变了，DNS 不变**：Pod 被调度到不同节点、IP 改变，DNS 记录自动更新到新 IP
3. **应用连接稳定**：应用配置 `db_host=mysql-0.mysql-headless`，永远能找到正确的 Pod

```yaml
# 应用配置示例（Java）
spring:
  datasource:
    url: jdbc:mysql://mysql-0.mysql-headless.default.svc.cluster.local:3306/mydb
    # 永远连接到编号 0 的 Pod，无论它在哪里
```

## 保证二：稳定的持久化存储

### PVC 模板自动创建

StatefulSet 通过 `volumeClaimTemplates` 为每个 Pod 自动创建**独立的 PVC**：

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
spec:
  serviceName: mysql-headless
  replicas: 3
  selector:
    matchLabels:
      app: mysql
  template:
    metadata:
      labels:
        app: mysql
    spec:
      containers:
      - name: mysql
        image: mysql:8.0
        volumeMounts:
        - name: data
          mountPath: /var/lib/mysql
  volumeClaimTemplates:              # PVC 模板
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 10Gi
```

StatefulSet 创建后，**自动生成这些 PVC**：

```bash
kubectl get pvc

# 输出：
NAME           STATUS   VOLUME                   CAPACITY   ACCESS MODES   STORAGECLASS   AGE
data-mysql-0   Bound    pvc-abc123               10Gi       RWO            standard       1m
data-mysql-1   Bound    pvc-def456               10Gi       RWO            standard       50s
data-mysql-2   Bound    pvc-ghi789               10Gi       RWO            standard       10s
```

### PVC 命名规则

```text
{volumeClaimTemplate-name}-{statefulset-name}-{ordinal-index}

示例：
volumeClaimTemplate.name = data
statefulset.name = mysql
ordinal = 0

PVC 名称：data-mysql-0
```

### 存储绑定关系

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│   mysql-0   │────────▶│ data-mysql-0 │────────▶│    PV-A     │
└─────────────┘         └──────────────┘         └─────────────┘
                                                       │
                                                   数据在磁盘

┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│   mysql-1   │────────▶│ data-mysql-1 │────────▶│    PV-B     │
└─────────────┘         └──────────────┘         └─────────────┘
                                                       │
                                                   数据在磁盘

Pod 删除 → StatefulSet 删除 Pod → PVC 保留 → 再创建 Pod → 挂载回同一个 PVC → 数据完好
```

**关键特性**：

1. **一对一绑定**：每个 Pod 永远绑定同一个 PVC
2. **删除 Pod 不删 PVC**：StatefulSet 删除 Pod 时，**不自动删除 PVC**（保护数据）
3. **删除 StatefulSet 保留 PVC**：删除 StatefulSet 本身，PVC 也默认保留

### 缩容时的 PVC 保留策略

```yaml
# Kubernetes 1.27+
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
spec:
  persistentVolumeClaimRetentionPolicy:
    whenDeleted: Retain     # 删除 StatefulSet 时保留 PVC（默认）
    whenScaled: Retain      # 缩容时保留 PVC（默认，生产推荐）
    # whenScaled: Delete    # 缩容时删除 PVC（谨慎使用！）
```

| 策略 | 场景 | 结果 |
|------|------|------|
| `whenScaled: Retain` | 缩容 3→1 | `data-mysql-2` 和 `data-mysql-1` 的 PVC 保留 |
| `whenScaled: Delete` | 缩容 3→1 | `data-mysql-2` 和 `data-mysql-1` 的 PVC 被删除（数据丢失！） |

> ⚠️ **生产建议**：除非你明确知道缩容时数据不再需要，否则**始终用 `Retain`**。再扩容时，新 Pod 会挂载回原来的 PVC，数据完好。

## 保证三：有序的部署和终止

### 有序创建（正序）

StatefulSet 创建 Pod 时，**严格按照编号顺序**，前一个 Pod 就绪后，才创建下一个：

```text
创建流程（replicas=3）：

1. 创建 mysql-0 → 等待 Ready
   ├─ Pod 创建
   ├─ PVC 绑定
   ├─ 容器启动
   └─ ReadinessProbe 通过 ← 等这里

2. mysql-0 Ready → 创建 mysql-1 → 等待 Ready
   ├─ Pod 创建
   ├─ PVC 绑定
   ├─ 容器启动
   └─ ReadinessProbe 通过 ← 等这里

3. mysql-1 Ready → 创建 mysql-2 → 等待 Ready
   └─ ...
```

为什么需要有序？以 MySQL 主从为例：

```
mysql-0 = 主库（mysqld 启动需要 30 秒初始化）
mysql-1 = 从库（需要连接主库执行 CHANGE MASTER）

如果并发启动：
- mysql-0 和 mysql-1 同时启动
- mysql-1 执行 CHANGE MASTER 时，mysql-0 还在初始化
- 连接失败，从库启动失败 ❌

StatefulSet 有序启动：
- mysql-0 先启动，30 秒后 Ready
- mysql-1 再启动，此时 mysql-0 已经就绪
- 连接成功，主从复制正常 ✅
```

### 有序删除（逆序）

StatefulSet 删除 Pod 时，**按照编号逆序**：

```text
删除流程（replicas=3 → replicas=0）：

1. 删除 mysql-2 → 等待删除完成
2. 删除 mysql-1 → 等待删除完成
3. 删除 mysql-0 → 等待删除完成
```

为什么逆序？考虑一个有状态集群：

```
场景：Redis Cluster（3 个节点组成集群）

- redis-0：槽位 0-5460
- redis-1：槽位 5461-10922
- redis-2：槽位 10923-16383

如果要删除一个节点，应该：
1. 先删除 redis-2（删除后，槽位重新分配给 0 和 1）
2. 再删除 redis-1
3. 最后删除 redis-0

如果正序删除（先删 redis-0）：
- redis-0 持有的槽位迁移未完成就被删
- 集群可能进入失败状态 ❌
```

### 有序更新（逆序滚动更新）

StatefulSet 更新镜像时，**逆序滚动更新**：

```text
更新流程（image: v1 → v2）：

1. 删除 mysql-2(v1) → 创建 mysql-2(v2) → 等待 Ready
2. 删除 mysql-1(v1) → 创建 mysql-1(v2) → 等待 Ready
3. 删除 mysql-0(v1) → 创建 mysql-0(v2) → 等待 Ready
```

为什么逆序更新？因为编号 0 通常是**主节点/关键节点**：

```
MySQL 主从：
- mysql-0 = 主库（写流量）
- mysql-1/2 = 从库（读流量）

更新策略：
1. 先更新从库（mysql-2 → mysql-1）
   - 从库短暂下线，读流量受影响，但写流量正常
   - 验证新版本没问题
2. 最后更新主库（mysql-0）
   - 主库短暂下线，写流量暂停
   - 但此时已经验证过新版本

如果正序更新（先更新 mysql-0）：
- 主库先下线，写流量中断
- 如果新版本有问题，整个集群不可写 ❌
```

### 有序性总结表

| 操作 | 顺序 | 说明 |
|------|------|------|
| **创建** | 正序（0→N） | 等前一个 Pod `Ready` |
| **删除** | 逆序（N→0） | 等前一个 Pod 完全删除 |
| **更新** | 逆序（N→0） | 等前一个 Pod `Ready` |
| **缩容** | 逆序（N→新大小） | 删除编号最大的 Pod |

> 💡 **理解核心**：有序性的目的是**保护编号较小的 Pod**（通常是主节点/关键节点），让它们最后被修改。

---

# Block 3：最小可用 YAML 与核心字段

## 3.1 完整最小 YAML

```yaml
---
# Headless Service（必须！）
apiVersion: v1
kind: Service
metadata:
  name: mysql-headless
spec:
  clusterIP: None               # Headless Service 的标志
  selector:
    app: mysql
  ports:
  - port: 3306
    targetPort: 3306
---
# StatefulSet
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
spec:
  serviceName: mysql-headless   # 必须关联 Headless Service
  replicas: 3
  selector:
    matchLabels:
      app: mysql
  template:
    metadata:
      labels:
        app: mysql
    spec:
      containers:
      - name: mysql
        image: mysql:8.0
        ports:
        - containerPort: 3306
          name: mysql
        env:
        - name: MYSQL_ROOT_PASSWORD
          value: "RootPassword123"
        volumeMounts:
        - name: data
          mountPath: /var/lib/mysql
  volumeClaimTemplates:         # PVC 模板
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 10Gi
```

## 3.2 核心字段详解

### serviceName（必需）

```yaml
spec:
  serviceName: mysql-headless   # 必须指向一个 Headless Service
```

**为什么必需？**

1. **DNS 记录创建**：StatefulSet 用这个 Service 创建每个 Pod 的 DNS 记录
2. **Headless 要求**：Service 必须是 `clusterIP: None`，否则没有独立 DNS

```bash
# 如果 serviceName 指向普通 Service（有 ClusterIP）
# 结果：Pod 没有独立 DNS 记录
#      只能通过 Service 负载均衡访问，无法区分每个 Pod
```

### volumeClaimTemplates（可选但推荐）

```yaml
volumeClaimTemplates:
- metadata:
    name: data
  spec:
    accessModes: ["ReadWriteOnce"]
    resources:
      requests:
        storage: 10Gi
```

**如果不定义这个字段？**

- StatefulSet 仍然工作，但 Pod 不会自动绑定 PVC
- 你需要手动创建 PVC 并在 `volumes` 中引用
- 失去了「每个 Pod 独立存储」的核心能力

### podManagementPolicy

```yaml
spec:
  podManagementPolicy: Parallel   # 默认是 OrderedReady
```

| 策略 | 行为 | 适用场景 |
|------|------|---------|
| `OrderedReady`（默认） | 有序创建/删除 | MySQL 主从、Redis Cluster |
| `Parallel` | 并发创建/删除 | Kafka（每个 broker 独立） |

```yaml
# Parallel 示例（Kafka）
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: kafka
spec:
  podManagementPolicy: Parallel   # Kafka broker 不需要有序启动
  serviceName: kafka-headless
  replicas: 3
  # ...
```

### revisionHistoryLimit

```yaml
spec:
  revisionHistoryLimit: 10   # 保留多少个历史版本（默认 10）
```

和 Deployment 一样，控制保留多少个旧版本的 ControllerRevision。

---

# Block 4：Headless Service 详解

## 4.1 Headless Service 是什么？

Headless Service 是 **`clusterIP: None`** 的 Service。

### 普通 Service vs Headless Service

```yaml
# 普通 Service
apiVersion: v1
kind: Service
metadata:
  name: mysql-normal
spec:
  clusterIP: 10.96.0.100       # 自动分配的 ClusterIP
  selector:
    app: mysql
  ports:
  - port: 3306

---
# Headless Service
apiVersion: v1
kind: Service
metadata:
  name: mysql-headless
spec:
  clusterIP: None              # 设为 None 就是 Headless
  selector:
    app: mysql
  ports:
  - port: 3306
```

### DNS 解析差异

```bash
# 普通 Service 的 DNS
$ nslookup mysql-normal.default.svc.cluster.local

Name:   mysql-normal.default.svc.cluster.local
Address: 10.96.0.100          # 返回 ClusterIP（一个 IP）

# Headless Service 的 DNS
$ nslookup mysql-headless.default.svc.cluster.local

Name:   mysql-headless.default.svc.cluster.local
Address: 10.244.1.5            # 返回 Pod-0 的 IP
Name:   mysql-headless.default.svc.cluster.local
Address: 10.244.2.3            # 返回 Pod-1 的 IP
Name:   mysql-headless.default.svc.cluster.local
Address: 10.244.3.7            # 返回 Pod-2 的 IP
# 返回多个 IP（所有 Pod 的 IP）
```

### 流量路径差异

```text
普通 Service：
Client → DNS: mysql-normal → 10.96.0.100 → kube-proxy → 随机转发到某个 Pod

Headless Service：
Client → DNS: mysql-0.mysql-headless → 10.244.1.5 → 直接连接 Pod-0
Client → DNS: mysql-1.mysql-headless → 10.244.2.3 → 直接连接 Pod-1
```

## 4.2 Headless Service 的实际用途

### 用途一：MySQL 主从连接

```bash
# 从库连接主库（固定到 mysql-0）
kubectl exec -it mysql-1 -- mysql -u root -p \
  -e "CHANGE REPLICATION SOURCE TO \
      SOURCE_HOST='mysql-0.mysql-headless.default.svc.cluster.local', \
      SOURCE_USER='repl', \
      SOURCE_PASSWORD='ReplPass123', \
      SOURCE_AUTO_POSITION=1; \
      START REPLICA;"
```

如果用普通 Service：

```bash
# 从库可能连接到任意一个 Pod（包括自己！）
SOURCE_HOST='mysql-normal.default.svc.cluster.local'
# → 可能连接到 mysql-1（自己）或 mysql-2
# → 主从复制失败 ❌
```

### 用途二：Redis Cluster 节点发现

Redis Cluster 要求每个节点知道其他所有节点的地址：

```bash
# redis-0 启动时执行
redis-cli --cluster create \
  mysql-0.redis-headless.default.svc.cluster.local:6379 \
  mysql-1.redis-headless.default.svc.cluster.local:6379 \
  mysql-2.redis-headless.default.svc.cluster.local:6379 \
  --cluster-replicas 0
```

每个节点都能通过 DNS 找到其他节点。

### 用途三：Kafka broker ID 绑定

```yaml
# Kafka StatefulSet
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: kafka
spec:
  template:
    spec:
      containers:
      - name: kafka
        image: bitnami/kafka:3.5
        env:
        - name: KAFKA_BROKER_ID
          value: "1"          # ❌ 错误：所有 Pod 都是 broker.id=1
        # 应该用 Hostname 提取编号
```

正确方式：

```yaml
env:
- name: KAFKA_BROKER_ID
  valueFrom:
    fieldRef:
      fieldPath: metadata.name    # 获取 Pod 名字（如 kafka-0）
- name: KAFKA_CFG_BROKER_ID
  value: "$(KAFKA_BROKER_ID)"     # kafka-0 → broker.id=0
```

这样 `kafka-0` 对应 `broker.id=0`，`kafka-1` 对应 `broker.id=1`。

## 4.3 完整对比表

| 场景 | 普通 Service | Headless Service |
|------|-------------|-----------------|
| **负载均衡** | ✅ 自动负载均衡 | ❌ 需要客户端选择 |
| **服务发现** | 返回 ClusterIP | 返回所有 Pod IP |
| **稳定 DNS** | ❌ Pod 重建后 DNS 不变但后端变 | ✅ 每个 Pod 独立 DNS |
| **MySQL 主从** | ❌ 连到随机节点 | ✅ 精确连接每个节点 |
| **Redis Cluster** | ❌ 无法区分节点 | ✅ 每个节点独立地址 |
| **Kafka broker** | ❌ 无法绑定 broker.id | ✅ `kafka-0` 对应 broker.id=0 |
| **Web 服务** | ✅ 完美适用 | ❌ 不必要（无状态） |

---

# Block 5：更新策略详解

## 5.1 RollingUpdate（默认）

StatefulSet 的默认更新策略是 `RollingUpdate`，**逆序滚动更新**。

```yaml
spec:
  updateStrategy:
    type: RollingUpdate
    rollingUpdate:
      partition: 0           # 默认 0，全部更新
```

### 更新流程演示

```bash
# 当前状态
kubectl get pods -l app=mysql

NAME      READY   STATUS   VERSION
mysql-0   1/1     Running  mysql:8.0
mysql-1   1/1     Running  mysql:8.0
mysql-2   1/1     Running  mysql:8.0

# 更新镜像
kubectl patch statefulset mysql \
  -p '{"spec":{"template":{"spec":{"containers":[{"name":"mysql","image":"mysql:8.1"}]}}}}'

# 观察更新过程（逆序）
kubectl get pods -l app=mysql -w

NAME      READY   STATUS       VERSION
mysql-2   1/1     Running      mysql:8.0
mysql-2   0/1     Terminating  mysql:8.0    ← 先删除 2
mysql-2   0/1     Pending      <none>
mysql-2   0/1     ContainerCreating  <none>
mysql-2   1/1     Running      mysql:8.1   ← 2 更新完成
mysql-1   1/1     Running      mysql:8.0
mysql-1   0/1     Terminating  mysql:8.0    ← 再删除 1
mysql-1   0/1     Pending      <none>
mysql-1   0/1     ContainerCreating  <none>
mysql-1   1/1     Running      mysql:8.1   ← 1 更新完成
mysql-0   1/1     Running      mysql:8.0
mysql-0   0/1     Terminating  mysql:8.0    ← 最后删除 0
mysql-0   0/1     Pending      <none>
mysql-0   0/1     ContainerCreating  <none>
mysql-0   1/1     Running      mysql:8.1   ← 0 更新完成
```

### 为什么逆序更新？

```
场景：MySQL 主从（mysql-0 是主库）

更新顺序：mysql-2（从库）→ mysql-1（从库）→ mysql-0（主库）

好处：
1. 先更新从库，验证新版本没问题
2. 如果新版本有 Bug，主库还是旧版本，写流量不受影响
3. 最后更新主库，风险最小

如果正序更新（mysql-0 → mysql-1 → mysql-2）：
1. 主库先更新到新版本
2. 如果新版本有 Bug，主库失败，整个集群不可写 ❌
```

## 5.2 OnDelete（手动控制）

`OnDelete` 策略：**不自动更新**，等你手动删除 Pod 后才重建。

```yaml
spec:
  updateStrategy:
    type: OnDelete
```

### 使用场景

```bash
# 1. 修改 StatefulSet 镜像
kubectl patch statefulset mysql \
  -p '{"spec":{"template":{"spec":{"containers":[{"name":"mysql","image":"mysql:8.1"}]}}}}'

# 2. 观察 Pod（没有变化！）
kubectl get pods -l app=mysql

NAME      READY   STATUS    VERSION
mysql-0   1/1     Running   mysql:8.0   ← 没有自动更新
mysql-1   1/1     Running   mysql:8.0
mysql-2   1/1     Running   mysql:8.0

# 3. 手动删除 Pod（触发更新）
kubectl delete pod mysql-2

# 4. Pod 重建后使用新镜像
NAME      READY   STATUS    VERSION
mysql-2   1/1     Running   mysql:8.1   ← 新版本！
mysql-1   1/1     Running   mysql:8.0   ← 还是旧版本
mysql-0   1/1     Running   mysql:8.0
```

### 适用场景

| 场景 | 原因 |
|------|------|
| **数据库迁移** | 需要手动执行 schema 迁移后，再更新应用 |
| **分批验证** | 先更新一个节点，验证没问题，再手动删下一个 |
| **夜间维护窗口** | 在维护窗口内手动逐个更新 |
| **复杂配置变更** | 需要人工干预的配置更新 |

## 5.3 Partition（金丝雀发布）

`partition` 参数实现**金丝雀发布/灰度发布**：

```yaml
spec:
  updateStrategy:
    type: RollingUpdate
    rollingUpdate:
      partition: 2   # 编号 >= 2 的才更新
```

### Partition 的工作机制

```text
partition 的含义：
"编号 < partition 的 Pod 不更新"
"编号 >= partition 的 Pod 才更新"

示例：replicas=3, partition=2

mysql-0 (编号 0 < partition=2) → 不更新，保留 v1
mysql-1 (编号 1 < partition=2) → 不更新，保留 v1
mysql-2 (编号 2 >= partition=2) → ✅ 更新到 v2

状态：v1, v1, v2（金丝雀！）
```

### 金丝雀发布流程

```bash
# 初始状态：全部 v1
kubectl get pods -l app=mysql -o custom-columns=NAME:.metadata.name,VERSION:.spec.containers[0].image

NAME      VERSION
mysql-0   mysql:8.0
mysql-1   mysql:8.0
mysql-2   mysql:8.0

# 第一步：设置 partition=2，只更新 mysql-2（金丝雀）
kubectl patch statefulset mysql \
  -p '{"spec":{"updateStrategy":{"rollingUpdate":{"partition":2}}}}'

# 观察结果
NAME      VERSION
mysql-0   mysql:8.0   ← 不更新
mysql-1   mysql:8.0   ← 不更新
mysql-2   mysql:8.1   ← 金丝雀！

# 第二步：验证 mysql-2 没问题后，降低 partition=1
kubectl patch statefulset mysql \
  -p '{"spec":{"updateStrategy":{"rollingUpdate":{"partition":1}}}}'

# 观察结果
NAME      VERSION
mysql-0   mysql:8.0   ← 不更新
mysql-1   mysql:8.1   ← 更新
mysql-2   mysql:8.1   ← 已更新

# 第三步：全部验证通过，partition=0
kubectl patch statefulset mysql \
  -p '{"spec":{"updateStrategy":{"rollingUpdate":{"partition":0}}}}'

# 最终结果
NAME      VERSION
mysql-0   mysql:8.1   ← 更新
mysql-1   mysql:8.1   ← 已更新
mysql-2   mysql:8.1   ← 已更新
```

### Partition 表格总结

| replicas | partition | 更新范围 | 示例（replicas=5） |
|----------|----------|---------|-------------------|
| 5 | 0 | 全部更新 | 0,1,2,3,4 都更新 |
| 5 | 3 | 编号 3,4 更新 | 0,1,2 不更新；3,4 更新 |
| 5 | 5 | 全部不更新 | 0,1,2,3,4 都不更新 |
| 5 | 10 | 全部不更新 | partition >= replicas 时全部不更新 |

> 💡 **金丝雀发布实践**：先用 `partition=replicas-1` 更新最后一个 Pod，验证通过后逐步降低 partition。

---

# Block 6：实战案例

## 6.1 实战一：MySQL 主从集群

### 需求

- `mysql-0` 作为主库
- `mysql-1` 和 `mysql-2` 作为从库
- 从库自动连接主库并启动复制

### 完整 YAML

```yaml
---
# Headless Service
apiVersion: v1
kind: Service
metadata:
  name: mysql-headless
spec:
  clusterIP: None
  selector:
    app: mysql
  ports:
  - port: 3306
---
# 普通 Service（用于应用连接主库）
apiVersion: v1
kind: Service
metadata:
  name: mysql
spec:
  selector:
    app: mysql
  ports:
  - port: 3306
    targetPort: 3306
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
spec:
  serviceName: mysql-headless
  replicas: 3
  selector:
    matchLabels:
      app: mysql
  template:
    metadata:
      labels:
        app: mysql
    spec:
      initContainers:
      # 初始化容器：提取 Pod 编号
      - name: init
        image: busybox:1.36
        command:
        - sh
        - -c
        - |
          pod_index=${HOSTNAME##*-}          # mysql-0 → 0
          echo "POD_INDEX=$pod_index" > /pod-info/index
          if [ "$pod_index" -eq 0 ]; then
            echo "ROLE=master" >> /pod-info/index
          else
            echo "ROLE=slave" >> /pod-info/index
          fi
        volumeMounts:
        - name: pod-info
          mountPath: /pod-info
      containers:
      - name: mysql
        image: mysql:8.0
        ports:
        - containerPort: 3306
          name: mysql
        env:
        - name: MYSQL_ROOT_PASSWORD
          value: "RootPassword123"
        # 根据角色设置不同参数
        command:
        - sh
        - -c
        - |
          . /pod-info/index
          pod_index=$POD_INDEX
          role=$ROLE

          if [ "$role" = "master" ]; then
            # 主库配置
            exec mysqld \
              --server-id=100 \
              --log-bin=mysql-bin \
              --binlog-format=ROW \
              --gtid-mode=ON \
              --enforce-gtid-consistency=ON
          else
            # 从库配置
            exec mysqld \
              --server-id=$((100 + pod_index)) \
              --relay-log=mysql-relay \
              --log-bin=mysql-bin \
              --binlog-format=ROW \
              --gtid-mode=ON \
              --enforce-gtid-consistency=ON \
              --read-only=ON
          fi
        volumeMounts:
        - name: data
          mountPath: /var/lib/mysql
        - name: pod-info
          mountPath: /pod-info
        livenessProbe:
          exec:
            command:
            - mysqladmin
            - ping
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          exec:
            command:
            - mysql
            - -h
            - 127.0.0.1
            - -u
            - root
            - -pRootPassword123
            - -e
            - SELECT 1
          initialDelaySeconds: 10
          periodSeconds: 5
      volumes:
      - name: pod-info
        emptyDir: {}
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 10Gi
```

### 配置主从复制

```bash
# 1. 等待所有 Pod 就绪
kubectl wait --for=condition=ready pod -l app=mysql --timeout=300s

# 2. 在从库上配置主从复制
kubectl exec -it mysql-1 -- mysql -u root -pRootPassword123 <<'EOF'
CHANGE REPLICATION SOURCE TO
  SOURCE_HOST='mysql-0.mysql-headless.default.svc.cluster.local',
  SOURCE_USER='root',
  SOURCE_PASSWORD='RootPassword123',
  SOURCE_AUTO_POSITION=1;
START REPLICA;
SHOW REPLICA STATUS\G
EOF

kubectl exec -it mysql-2 -- mysql -u root -pRootPassword123 <<'EOF'
CHANGE REPLICATION SOURCE TO
  SOURCE_HOST='mysql-0.mysql-headless.default.svc.cluster.local',
  SOURCE_USER='root',
  SOURCE_PASSWORD='RootPassword123',
  SOURCE_AUTO_POSITION=1;
START REPLICA;
SHOW REPLICA STATUS\G
EOF
```

### 验证主从

```bash
# 在主库创建数据
kubectl exec -it mysql-0 -- mysql -u root -pRootPassword123 \
  -e "CREATE DATABASE testdb; USE testdb; CREATE TABLE t1 (id INT); INSERT INTO t1 VALUES (1);"

# 在从库验证
kubectl exec -it mysql-1 -- mysql -u root -pRootPassword123 \
  -e "SELECT * FROM testdb.t1;"
```

> 💡 **生产建议**：手动配置 MySQL 主从容易出错，生产环境建议使用 [MySQL Operator](https://github.com/oracle/mysql-operator) 或 [Percona XtraDB Cluster Operator](https://github.com/percona/percona-xtradb-cluster-operator)。

## 6.2 实战二：Redis Cluster

### 需求

- 3 个 Redis 节点组成 Cluster
- 每个节点稳定标识
- 自动发现其他节点

### 完整 YAML

```yaml
---
# Headless Service
apiVersion: v1
kind: Service
metadata:
  name: redis-headless
spec:
  clusterIP: None
  selector:
    app: redis
  ports:
  - port: 6379
    targetPort: 6379
  - port: 16379
    targetPort: 16379
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: redis
spec:
  serviceName: redis-headless
  replicas: 3
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
      - name: redis
        image: redis:7.2-alpine
        ports:
        - containerPort: 6379
          name: redis
        - containerPort: 16379
          name: cluster-bus
        command:
        - redis-server
        - /conf/redis.conf
        - --cluster-enabled
        - "yes"
        - --cluster-config-file
        - nodes.conf
        - --cluster-node-timeout
        - "5000"
        - --appendonly
        - "yes"
        - --protected-mode
        - "no"
        env:
        - name: POD_INDEX
          valueFrom:
            fieldRef:
              fieldPath: metadata.name   # redis-0, redis-1, redis-2
        volumeMounts:
        - name: conf
          mountPath: /conf
          readOnly: false
        - name: data
          mountPath: /data
      volumes:
      - name: conf
        configMap:
          name: redis-conf
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 1Gi
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: redis-conf
data:
  redis.conf: |
    dir /data
```

### 创建 Cluster

```bash
# 1. 等待 Pod 就绪
kubectl wait --for=condition=ready pod -l app=redis --timeout=300s

# 2. 创建 Redis Cluster
kubectl exec -it redis-0 -- redis-cli --cluster create \
  redis-0.redis-headless.default.svc.cluster.local:6379 \
  redis-1.redis-headless.default.svc.cluster.local:6379 \
  redis-2.redis-headless.default.svc.cluster.local:6379 \
  --cluster-replicas 0

# 输出：
# >>> Performing Cluster Check
# >>> All 16384 slots covered.
# >>> Cluster creation succeeded.

# 3. 验证 Cluster
kubectl exec -it redis-0 -- redis-cli cluster nodes

# 输出：
# 5a7c1a2b... redis-0.redis-headless.default.svc.cluster.local:6379@16379 myself,master - 0 1699000000 1 connected 0-5460
# 8b3d2c4e... redis-1.redis-headless.default.svc.cluster.local:6379@16379 master - 0 1699000000 2 connected 5461-10922
# 9c4e5f6a... redis-2.redis-headless.default.svc.cluster.local:6379@16379 master - 0 1699000000 3 connected 10923-16383
```

## 6.3 实战三：Kafka 集群

### 需求

- 3 个 Kafka broker
- broker.id 固定（kafka-0 → broker.id=0）
- 稳定的 broker 地址

### 完整 YAML（使用 Bitnami 镜像）

```yaml
---
# Headless Service
apiVersion: v1
kind: Service
metadata:
  name: kafka-headless
spec:
  clusterIP: None
  selector:
    app: kafka
  ports:
  - port: 9092
    name: internal
  - port: 9093
    name: external
---
# Zookeeper Service（Kafka 需要）
apiVersion: v1
kind: Service
metadata:
  name: zookeeper
spec:
  selector:
    app: zookeeper
  ports:
  - port: 2181
---
# Zookeeper StatefulSet
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: zookeeper
spec:
  serviceName: zookeeper
  replicas: 1
  selector:
    matchLabels:
      app: zookeeper
  template:
    metadata:
      labels:
        app: zookeeper
    spec:
      containers:
      - name: zookeeper
        image: bitnami/zookeeper:3.8
        ports:
        - containerPort: 2181
        env:
        - name: ALLOW_ANONYMOUS_LOGIN
          value: "yes"
        volumeMounts:
        - name: data
          mountPath: /bitnami/zookeeper
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 5Gi
---
# Kafka StatefulSet
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: kafka
spec:
  serviceName: kafka-headless
  replicas: 3
  podManagementPolicy: Parallel   # Kafka broker 不需要有序启动
  selector:
    matchLabels:
      app: kafka
  template:
    metadata:
      labels:
        app: kafka
    spec:
      containers:
      - name: kafka
        image: bitnami/kafka:3.5
        ports:
        - containerPort: 9092
          name: internal
        env:
        - name: KAFKA_CFG_ZOOKEEPER_CONNECT
          value: "zookeeper:2181"
        # 提取 Pod 编号作为 broker.id
        - name: POD_NAME
          valueFrom:
            fieldRef:
              fieldPath: metadata.name
        - name: KAFKA_CFG_BROKER_ID
          value: "$(POD_NAME)"   # kafka-0, kafka-1, kafka-2
        - name: KAFKA_CFG_LISTENERS
          value: "PLAINTEXT://:9092"
        - name: KAFKA_CFG_ADVERTISED_LISTENERS
          value: "PLAINTEXT://$(POD_NAME).kafka-headless.default.svc.cluster.local:9092"
        - name: KAFKA_CFG_LOG_DIRS
          value: /bitnami/kafka/data
        - name: ALLOW_PLAINTEXT_LISTENER
          value: "yes"
        volumeMounts:
        - name: data
          mountPath: /bitnami/kafka/data
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 10Gi
```

### 验证 Kafka

```bash
# 1. 等待 Pod 就绪
kubectl wait --for=condition=ready pod -l app=kafka --timeout=300s

# 2. 查看 broker.id
kubectl exec -it kafka-0 -- cat /bitnami/kafka/data/meta.properties

# 输出：
# broker.id=0   ← kafka-0 的 broker.id 是 0

kubectl exec -it kafka-1 -- cat /bitnami/kafka/data/meta.properties
# broker.id=1

# 3. 创建 Topic
kubectl exec -it kafka-0 -- kafka-topics.sh \
  --create \
  --bootstrap-server kafka-0.kafka-headless.default.svc.cluster.local:9092 \
  --topic test-topic \
  --partitions 3 \
  --replication-factor 2

# 4. 验证 Topic
kubectl exec -it kafka-0 -- kafka-topics.sh \
  --describe \
  --bootstrap-server kafka-0.kafka-headless.default.svc.cluster.local:9092 \
  --topic test-topic

# 输出：
# Topic: test-topic   PartitionCount: 3   ReplicationFactor: 2
# Topic: test-topic   Partition: 0   Leader: 1   Replicas: 1,2   Isr: 1,2
# Topic: test-topic   Partition: 1   Leader: 2   Replicas: 2,0   Isr: 2,0
# Topic: test-topic   Partition: 2   Leader: 0   Replicas: 0,1   Isr: 0,1
```

---

# Block 7：扩缩容行为

## 7.1 扩容

```bash
# 当前 replicas=2
kubectl get statefulset mysql
NAME    READY   AGE
mysql   2/2     1h

kubectl get pods -l app=mysql
NAME      READY   STATUS
mysql-0   1/1     Running
mysql-1   1/1     Running

# 扩容到 replicas=3
kubectl scale statefulset mysql --replicas=3

# 观察创建过程
kubectl get pods -l app=mysql -w

NAME      READY   STATUS
mysql-0   1/1     Running
mysql-1   1/1     Running
mysql-2   0/1     Pending      ← 新 Pod，编号递增
mysql-2   0/1     ContainerCreating
mysql-2   0/1     Running
mysql-2   1/1     Ready        ← 等就绪

# PVC 自动创建
kubectl get pvc

NAME           STATUS   VOLUME             CAPACITY
data-mysql-0   Bound    pvc-abc123         10Gi
data-mysql-1   Bound    pvc-def456         10Gi
data-mysql-2   Bound    pvc-ghi789         10Gi   ← 新 PVC
```

### 扩容要点

1. **编号递增**：新 Pod 编号 = 当前最大编号 + 1
2. **自动创建 PVC**：基于 `volumeClaimTemplates`
3. **等待就绪**：前一个 Pod 就绪后，才创建下一个（`OrderedReady` 策略）

## 7.2 缩容

```bash
# 当前 replicas=3
kubectl scale statefulset mysql --replicas=1

# 观察删除过程（逆序）
kubectl get pods -l app=mysql -w

NAME      READY   STATUS
mysql-0   1/1     Running
mysql-1   1/1     Running
mysql-2   1/1     Running
mysql-2   0/1     Terminating   ← 先删除编号最大的
mysql-2   0/1     Terminating
mysql-2   0/1     Terminating
mysql-2   0/1     Terminating
# 删除完成
mysql-1   0/1     Terminating   ← 再删除编号 1
mysql-1   0/1     Terminating
# 删除完成

# 最终状态
kubectl get pods -l app=mysql
NAME      READY   STATUS
mysql-0   1/1     Running

# PVC 默认保留
kubectl get pvc

NAME           STATUS   VOLUME             CAPACITY
data-mysql-0   Bound    pvc-abc123         10Gi   ← 保留
data-mysql-1   Bound    pvc-def456         10Gi   ← 保留（虽 Pod 已删）
data-mysql-2   Bound    pvc-ghi789         10Gi   ← 保留（虽 Pod 已删）
```

### 缩容后再扩容

```bash
# 再扩容回 3
kubectl scale statefulset mysql --replicas=3

# 观察过程
kubectl get pods -l app=mysql -w

NAME      READY   STATUS
mysql-0   1/1     Running
mysql-1   0/1     Pending      ← 重建 mysql-1
mysql-1   0/1     ContainerCreating
mysql-1   1/1     Ready        ← 挂载回 data-mysql-1，数据完好
mysql-2   0/1     Pending      ← 重建 mysql-2
mysql-2   0/1     ContainerCreating
mysql-2   1/1     Ready        ← 挂载回 data-mysql-2，数据完好
```

**关键**：因为 PVC 保留了，新 Pod 挂载回原来的 PVC，**数据完好**。

## 7.3 PVC 删除策略

```yaml
# Kubernetes 1.27+
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
spec:
  persistentVolumeClaimRetentionPolicy:
    whenDeleted: Retain     # 删除 StatefulSet 时保留 PVC（默认）
    whenScaled: Retain      # 缩容时保留 PVC（默认，生产推荐）
    # whenScaled: Delete    # 缩容时删除 PVC（数据丢失！）
```

| 策略 | 缩容行为 | 再扩容行为 | 适用场景 |
|------|---------|-----------|---------|
| `whenScaled: Retain` | PVC 保留 | 新 Pod 挂载回旧 PVC，数据完好 | **生产推荐** |
| `whenScaled: Delete` | PVC 删除 | 新 Pod 获得新 PVC，数据丢失 | 临时数据/测试环境 |

### 缩容删除 PVC 的后果

```bash
# 配置 whenScaled: Delete，缩容 3→1
kubectl scale statefulset mysql --replicas=1

# PVC 被删除
kubectl get pvc

NAME           STATUS   VOLUME             CAPACITY
data-mysql-0   Bound    pvc-abc123         10Gi   ← 保留
# data-mysql-1 和 data-mysql-2 被删除！

# 再扩容回 3
kubectl scale statefulset mysql --replicas=3

# 新 PVC 被创建
kubectl get pvc

NAME           STATUS   VOLUME             CAPACITY
data-mysql-0   Bound    pvc-abc123         10Gi   ← 旧的
data-mysql-1   Bound    pvc-new-456        10Gi   ← 新的（空盘！）
data-mysql-2   Bound    pvc-new-789        10Gi   ← 新的（空盘！）

# 结果：mysql-1 和 mysql-2 的数据丢失了！
```

> ⚠️ **生产建议**：除非数据完全可丢失（如缓存），否则**始终用 `whenScaled: Retain`**。

---

# Block 8：排障与常见问题

## 8.1 常用排障命令

```bash
# 查看 StatefulSet 列表
kubectl get statefulsets

# 查看 StatefulSet 详情（包括事件）
kubectl describe statefulset mysql

# 持续观察 Pod 创建顺序
kubectl get pods -l app=mysql -w

# 查看 PVC 状态
kubectl get pvc
kubectl describe pvc data-mysql-0

# 查看更新状态
kubectl rollout status statefulset/mysql

# 查看更新历史
kubectl rollout history statefulset/mysql

# 查看特定 Pod 的详细信息
kubectl describe pod mysql-0

# 查看 Pod 事件
kubectl get events --field-selector involvedObject.name=mysql-0
```

## 8.2 常见问题诊断表

| 问题 | 现象 | 原因 | 排查命令 | 解决方案 |
|------|------|------|---------|---------|
| **PVC 创建失败** | Pod 卡在 `Pending`，事件 `FailedScheduling` | StorageClass 不存在/配额不足 | `kubectl get sc`<br>`kubectl describe pvc` | 检查 StorageClass，确保 PV 可用 |
| **Pod 卡在 Pending** | Pod 等待前一个 Pod 就绪 | 前一个 Pod 的 `readinessProbe` 失败 | `kubectl describe pod mysql-1`<br>`kubectl logs mysql-0` | 检查前一个 Pod 的健康检查 |
| **数据不一致** | 缩容后再扩容，主从配置没更新 | 从库配置硬编码了主库地址 | 检查应用配置 | 用 Headless DNS，而非硬编码 IP |
| **Pod 名字冲突** | 手动创建了 Pod | 手动创建了 `mysql-*` 范围内的 Pod | `kubectl get pods` | **永远不要手动创建 StatefulSet 编号范围内的 Pod** |
| **DNS 解析失败** | 应用连不上数据库 | `serviceName` 没指向 Headless Service | `kubectl get svc`<br>`kubectl describe svc mysql-headless` | 确保 Service 的 `clusterIP: None` |
| **更新卡住** | 更新后 Pod 一直 `Terminating` | Pod 无法正常终止（优雅关闭问题） | `kubectl describe pod` | 检查 `preStop` hook，确保 Pod 能正常退出 |
| **存储空间不足** | Pod `FailedMount`，事件 `No space left` | PVC 空间满 | `kubectl exec -it mysql-0 -- df -h` | 扩容 PVC 或清理数据 |

## 8.3 深度排查案例

### 案例一：PVC 创建失败

```bash
kubectl get pods

NAME      READY   STATUS              REASON
mysql-0   0/1     ContainerCreating   ErrImageNeverPull   ← 看起来像镜像问题

kubectl describe pod mysql-0

Events:
  Warning  FailedMount  5s   kubelet  MountVolume.SetUp failed:
  failed to provision volume with StorageClass "standard":
  claim "data-mysql-0" is pending: PVC storage is being provisioned

# 真正原因：PVC 正在等待 Provisioner

kubectl get pvc

NAME           STATUS    VOLUME   CAPACITY   ACCESS MODES   STORAGECLASS   AGE
data-mysql-0   Pending                                      standard       5m

# 进一步排查
kubectl get sc

NAME                 PROVISIONER           RECLAIMPOLICY   VOLUMEBINDINGMODE
standard             kubernetes.io/aws-ebs  Delete          WaitForFirstConsumer

# 检查 Provisioner Pod
kubectl get pods -n kube-system | grep provisioner

# 如果没有 Provisioner，说明 CSI 驱动没安装
# 解决：安装对应的 CSI 驱动（如 AWS EBS CSI Driver）
```

### 案例二：Pod 卡在等待前一个 Pod

```bash
kubectl get pods -l app=mysql

NAME      READY   STATUS    AGE
mysql-0   1/1     Running   5m
mysql-1   0/1     Pending   2m    ← 一直 Pending

kubectl describe pod mysql-1

Events:
  Warning  FailedScheduling  1s   default-scheduler
  0/3 nodes are available:
  1 Insufficient cpu, 2 node(s) had volume {helm} conflict

# 真正原因：PVC 绑定冲突
# mysql-0 的 PVC 绑定到 Node A
# mysql-1 调度到 Node B，但 PV 的 `nodeAffinity` 限制只能在 Node A
# 或者 StorageClass 的 `volumeBindingMode: WaitForFirstConsumer` 导致

kubectl get pvc data-mysql-0 -o yaml

# 查看 volumeBindingMode
```

### 案例三：DNS 解析失败

```bash
# 应用报错：连接不到数据库
kubectl logs app-pod

Error: dial tcp: lookup mysql-0.mysql-headless.default.svc.cluster.local:
no such host

# 排查 DNS
kubectl exec -it app-pod -- nslookup mysql-0.mysql-headless.default.svc.cluster.local

Server:    10.96.0.10
Address:   10.96.0.10:53

** server can't find mysql-0.mysql-headless.default.svc.cluster.local: NXDOMAIN

# 检查 Service
kubectl get svc

NAME              TYPE        CLUSTERIP   EXTERNAL-IP
mysql-headless    ClusterIP   10.96.0.50   <none>          ← 不是 None！

# 发现问题：Service 不是 Headless！

kubectl patch svc mysql-headless -p '{"spec":{"clusterIP": "None"}}'

# 等待 DNS 更新，再试
```

---

# Block 9：StatefulSet vs Deployment 选择决策

## 9.1 决策树

```text
你的应用需要以下哪个特性？

├── 稳定的网络标识（Pod 名字固定）
│   ├── 是 → **考虑 StatefulSet**
│   └── 否 → 继续判断
│
├── 每个实例独立的持久存储
│   ├── 是 → **考虑 StatefulSet**
│   └── 否 → 继续判断
│
├── 有序的启动和关闭（主从依赖）
│   ├── 是 → **考虑 StatefulSet**
│   └── 否 → 继续判断
│
├── 需要精确连接到特定实例（不是负载均衡）
│   ├── 是 → **考虑 StatefulSet**
│   └── 否 → **用 Deployment**
```

## 9.2 典型应用分类

| 应用类型 | 推荐控制器 | 原因 |
|---------|----------|------|
| **Web 服务** | Deployment | 无状态，可随时替换 |
| **API 服务** | Deployment | 无状态，可随时替换 |
| **Nginx** | Deployment | 配置用 ConfigMap，无需持久存储 |
| **MySQL 主从** | StatefulSet | 需稳定标识 + 持久存储 + 有序启动 |
| **PostgreSQL** | StatefulSet | 需稳定标识 + 持久存储 |
| **Redis Cluster** | StatefulSet | 需稳定标识 + 节点发现 |
| **Kafka** | StatefulSet | broker.id 固定 + 持久存储 |
| **Zookeeper** | StatefulSet | 需稳定标识 + 持久存储 + 有序选举 |
| **ETCD** | StatefulSet | 需稳定标识 + 持久存储 + 有序选举 |
| **Elasticsearch** | StatefulSet | 节点固定 + 持久存储 |
| **MongoDB 副本集** | StatefulSet | 需稳定标识 + 持久存储 |
| **Prometheus** | StatefulSet | 需持久存储 TSDB 数据 |

## 9.3 实用原则

> **能用 Deployment 就用 Deployment。**

只有明确需要以下**至少两个**特性时，才考虑 StatefulSet：

1. **稳定标识**
2. **持久存储**
3. **有序操作**

如果只需要一个（比如只需要持久存储，但不需要稳定标识），用 Deployment + 手动管理 PVC 也可以。

## 9.4 生产环境建议

对于数据库、消息队列等**复杂有状态应用**，直接用原生 StatefulSet 仍然**工作量巨大**：

- 需要手动配置主从复制
- 需要手动处理故障转移
- 需要手动做备份恢复
- 需要手动处理扩缩容时的数据迁移

**推荐使用 Operator**：

| 应用 | 推荐的 Operator |
|------|----------------|
| **MySQL** | [MySQL Operator](https://github.com/oracle/mysql-operator) |
| **PostgreSQL** | [CloudNativePG](https://github.com/cloudnative-pg/cloudnative-pg) |
| **Redis** | [Redis Operator](https://github.com/spotahome/redis-operator) |
| **Kafka** | [Strimzi](https://github.com/strimzi/strimzi-kafka-operator) |
| **MongoDB** | [MongoDB Community Kubernetes Operator](https://github.com/mongodb/mongodb-kubernetes-operator) |
| **ETCD** | [ETCD Operator](https://github.com/etcd-io/etcd-operator) |
| **Elasticsearch** | [ECK](https://github.com/elastic/cloud-on-k8s) |

Operator 是基于 StatefulSet 的高级封装，自动处理：
- 主从选举
- 故障转移
- 备份恢复
- 滚动升级
- 监控告警

---

# Block 10：踩坑指南与最佳实践

## 坑 1：忘了配置 Headless Service

**现象**：

```bash
# StatefulSet 创建了，但 Pod 没有 DNS 记录
kubectl exec -it app-pod -- nslookup mysql-0.mysql-headless.default.svc.cluster.local

** server can't find mysql-0.mysql-headless: NXDOMAIN
```

**原因**：

`spec.serviceName` 指向的 Service 必须是 `clusterIP: None` 的 Headless Service。

```yaml
# ❌ 错误：普通 Service
apiVersion: v1
kind: Service
metadata:
  name: mysql-headless
spec:
  clusterIP: 10.96.0.100      # 有 ClusterIP
  selector:
    app: mysql
  ports:
  - port: 3306

---
# ✅ 正确：Headless Service
apiVersion: v1
kind: Service
metadata:
  name: mysql-headless
spec:
  clusterIP: None              # 必须是 None
  selector:
    app: mysql
  ports:
  - port: 3306
```

**解决方案**：

检查 Service 是否是 Headless：

```bash
kubectl get svc mysql-headless -o jsonpath='{.spec.clusterIP}'
# 输出：None（正确）或 IP 地址（错误）
```

## 坑 2：Pod 缩容后数据丢失

**现象**：

```bash
kubectl scale statefulset mysql --replicas=1

# 再扩容回 3
kubectl scale statefulset mysql --replicas=3

# 检查数据
kubectl exec -it mysql-1 -- mysql -u root -p -e "SELECT * FROM important_table;"
# Empty set (0.00 sec) ← 数据丢了！
```

**原因**：

`persistentVolumeClaimRetentionPolicy` 配置为 `Delete`：

```yaml
spec:
  persistentVolumeClaimRetentionPolicy:
    whenScaled: Delete    # ❌ 缩容时删除 PVC
```

**解决方案**：

```yaml
spec:
  persistentVolumeClaimRetentionPolicy:
    whenScaled: Retain     # ✅ 缩容时保留 PVC
```

## 坑 3：readinessProbe 配置不当导致创建卡住

**现象**：

```bash
kubectl get pods -l app=mysql

NAME      READY   STATUS
mysql-0   1/1     Running
mysql-1   0/1     Pending   ← 一直 Pending，等 mysql-0 Ready

kubectl describe pod mysql-1

Warning  FailedScheduling  1s  default-scheduler
0/3 nodes are available: 1 Insufficient cpu, 2 Pod is not Ready
```

**原因**：

`mysql-0` 的 `readinessProbe` 配置太严格，一直不通过：

```yaml
readinessProbe:
  exec:
    command:
    - mysql
    - -e
    - SELECT 1 FROM performance_schema.threads   ← 这个查询太慢
  initialDelaySeconds: 5
  periodSeconds: 2
```

**解决方案**：

简化 readinessProbe：

```yaml
readinessProbe:
  exec:
    command:
    - mysqladmin
    - ping
  initialDelaySeconds: 10
  periodSeconds: 5
  timeoutSeconds: 2
  failureThreshold: 3
```

## 坑 4：在 StatefulSet 中使用 hostPath

**现象**：

```yaml
volumeMounts:
- name: data
  mountPath: /var/lib/mysql
volumes:
- name: data
  hostPath:
    path: /data/mysql-0   # ❌ 错误
```

**原因**：

`hostPath` 绑定到**特定节点**，Pod 调度到其他节点后找不到路径。

**解决方案**：

使用 `volumeClaimTemplates`，让 StatefulSet 自动管理 PVC。

## 坑 5：删除 StatefulSet 后 Pod 还在

**现象**：

```bash
kubectl delete statefulset mysql

kubectl get pods

NAME      READY   STATUS
mysql-0   1/1     Running   ← Pod 还在！
mysql-1   1/1     Running
mysql-2   1/1     Running
```

**原因**：

StatefulSet 删除后，**默认不删除 Pod**（和 Deployment 不同）。

```bash
# 需要级联删除
kubectl delete statefulset mysql --cascade=orphan   # 删除 sts，保留 pod
kubectl delete statefulset mysql --cascade          # 删除 sts，级联删除 pod（默认行为在某些版本）

# 或者手动删除 Pod
kubectl delete pod mysql-0 mysql-1 mysql-2
```

**解决方案**：

确认删除意图：

```bash
# 删除 StatefulSet 和 Pod
kubectl delete statefulset mysql

# 如果要保留 PVC，只需删 Pod
kubectl delete pod mysql-0 mysql-1 mysql-2

# 如果要删除 PVC
kubectl delete pvc data-mysql-0 data-mysql-1 data-mysql-2
```

## 最佳实践清单

| # | 实践 | 级别 | 说明 |
|---|------|------|------|
| 1 | **必须配置 Headless Service** | ⭐⭐⭐ | `serviceName` 必须指向 `clusterIP: None` 的 Service |
| 2 | **用 readinessProbe 而非 livenessProbe 控制 Pod 顺序** | ⭐⭐⭐ | readinessProbe 通过后，下一个 Pod 才创建 |
| 3 | **PVC 保留策略设为 Retain** | ⭐⭐⭐ | `whenScaled: Retain`，避免数据丢失 |
| 4 | **永远不要手动创建 StatefulSet 编号范围内的 Pod** | ⭐⭐⭐ | 会冲突，导致控制器混乱 |
| 5 | **优先使用 Operator 管理复杂有状态应用** | ⭐⭐⭐ | MySQL Operator、Strimzi 等 |
| 6 | **使用稳定 DNS 而非硬编码 IP** | ⭐⭐⭐ | `mysql-0.mysql-headless.default.svc.cluster.local` |
| 7 | **合理配置资源限制** | ⭐⭐ | 数据库需要稳定资源 |
| 8 | **用 Partition 做金丝雀发布** | ⭐⭐ | 先更新最后一个 Pod，验证后再扩大范围 |
| 9 | **监控 PVC 使用量** | ⭐⭐ | 避免磁盘满导致 Pod 崩溃 |
| 10 | **备份！备份！备份！** | ⭐⭐⭐ | StatefulSet 不自动备份，需要手动或 Operator |

---

# 总结

## 核心知识点回顾

| 维度 | StatefulSet | Deployment |
|------|-----------|------------|
| **Pod 名称** | 固定编号（name-0, name-1） | 随机后缀 |
| **网络标识** | 每个 Pod 独立 DNS（Headless Service） | Service 负载均衡 |
| **存储绑定** | 自动为每个 Pod 创建 PVC，一对一绑定 | 手动管理，无绑定保证 |
| **创建顺序** | 正序（0→N），等前一个 Ready | 并发 |
| **删除顺序** | 逆序（N→0） | 并发 |
| **更新顺序** | 逆序（N→0） | 随机 |
| **典型用途** | 数据库、MQ、缓存集群 | Web 服务、API 服务 |

## 记忆口诀

> **名字固定不随机，DNS Headless 精准寻。**
> **每个 Pod 一块盘，删除重建数据存。**
> **正着创建逆着删，主从有序不混乱。**
> **简单应用 Deployment，复杂集群找 Operator。**

## 下篇预告

有状态应用搞定了，但还有一个关键问题——**有些服务需要每个节点都跑一个**。

日志收集需要在每个节点收集 `/var/log/`；监控 Agent 需要监控每个节点的资源；CNI 网络插件需要每个节点都运行。

Deployment 只关心副本数量，不关心分布。StatefulSet 关注稳定标识，但也不会自动分布到每个节点。

这就引出了 Kubernetes 的节点级守护控制器——**DaemonSet**。

DaemonSet 怎么确保每个节点都运行一个 Pod？节点标签选择、污点容忍、滚动更新如何工作？和 Deployment/StatefulSet 怎么配合使用？

下一篇，我们深入聊聊 **DaemonSet**——每个节点的守护进程。

---

*📚 本系列所有文章代码示例均可在 GitHub 仓库找到：[k8s-learning](https://github.com/example/k8s-learning)*

*💬 有疑问？欢迎在评论区讨论！*

*「从零开始学 Kubernetes」系列 · 第 10 篇*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

# K8s PV/PVC 一文搞懂：存储不再绑死，动态分配持久卷的正确姿势

> 「从零开始学 Kubernetes」第 16 篇

## 一、引言：NFS Volume 的"紧耦合"之痛

上篇我们聊了 Volume 的三种基础类型——emptyDir、hostPath、NFS。其中 NFS 是唯一一个真正能跨 Pod、跨 Node 存活数据的方案，看起来已经够用了。

但如果你仔细想想 NFS Volume 的用法，会发现一个尴尬的问题：

```yaml
volumes:
  - name: mysql-data
    nfs:
      server: 192.168.3.85
      path: /data/mysql
```

这个配置里，**NFS 的服务器地址和路径直接硬编码在 Pod 的 YAML 里**。

这意味着什么？意味着开发人员写 Deployment 的时候，必须知道 NFS 服务器在哪、路径是什么、容量够不够、权限有没有。这在单集群、小团队里可能还行，但稍微大一点的场景就扛不住了：

- **开发者和存储管理员职责不分**——谁管 NFS？开发管？运维管？
- **存储细节暴露给应用层**——开发不需要关心底层是 NFS 还是 Ceph 还是云盘
- **无法统一管控**——十几个团队各自挂不同的 NFS 路径，没人知道总共用了多少存储
- **迁移困难**——换个存储后端，所有 Pod YAML 都要改

这就像公司里每个员工都自己去跟房东签租房合同——你知道房东电话、知道房子几平米、知道押一付三。这不合理对吧？正常流程应该是：公司行政统一租下办公室，员工只管申请工位。

**PV & PVC 就是这套"行政租办公室"的机制。**

---

## 二、为什么需要 PV & PVC：角色分离的智慧

> **这段讲什么**：PV/PVC 引入的角色分离思想，以及它解决的核心问题。

### 2.1 两种角色

Kubernetes 把存储的使用方拆成了两个角色：

| 角色 | 职责 | 类比 |
|------|------|------|
| **存储管理员**（运维/SRE） | 创建和维护存储资源（PV） | 公司行政租办公室 |
| **应用开发者** | 声明自己需要什么存储（PVC） | 员工申请工位 |

PV（PersistentVolume）是**管理员视角**的存储资源——"我们有一块 10GiB 的 NFS 存储，路径是 /data/share-01"。

PVC（PersistentVolumeClaim）是**开发者视角**的存储需求——"我要一块 5GiB 的存储，需要读写权限"。

Pod 只跟 PVC 挂钩，PVC 跟 PV 绑定，PV 对应真实存储。三层解耦。

### 2.2 这解决了什么问题？

```
之前（直接 Volume）：
  Pod ──直接挂载──→ NFS/Ceph/云盘
  开发者必须知道存储细节

之后（PV/PVC）：
  Pod ──挂载──→ PVC ──绑定──→ PV ──对应──→ NFS/Ceph/云盘
  开发者只需要声明需求
```

**好处清单：**

1. **关注点分离**：开发者写 PVC，运维写 PV，各司其职
2. **存储后端可替换**：底层从 NFS 换成 Ceph，Pod 的 YAML 不用改
3. **统一管控**：管理员能看到所有 PV 的使用情况
4. **可移植性**：同一份 YAML 可以在开发集群、测试集群、生产集群跑（每套集群的管理员准备各自的 PV）
5. **动态供给预告**：有了 PVC，下一步 StorageClass 就能实现"按需自动创建 PV"（这个我们下篇专门讲）

---

## 三、PV（PersistentVolume）详解

> **这段讲什么**：PV 的概念、生命周期、配置方式、以及 ReclaimPolicy 的三种回收策略。

### 3.1 PV 是什么

PersistentVolume 是集群级别的一块存储资源。它由管理员创建，独立于任何 Pod 存在。你可以把它理解成**一个已经建好的仓库**——仓库在哪、多大、什么类型，都已经确定了，就等着有人来租。

关键属性：

- **容量**（capacity）：这块存储有多大
- **访问模式**（accessModes）：支持什么样的读写方式
- **存储类型**（storageClassName）：属于哪个 StorageClass（后面讲）
- **回收策略**（persistentVolumeReclaimPolicy）：PVC 释放后，PV 怎么处理
- **后端配置**：实际对接的存储（NFS、Ceph、hostPath、云盘等）

### 3.2 PV 的生命周期

PV 有四个阶段，像商品的生命周期一样：

```
Available（可用）
    ↓ 有 PVC 来申请且匹配成功
Bound（已绑定）
    ↓ PVC 被删除
Released（已释放）
    ↓ 回收策略执行
Failed（失败） 或 回到 Available
```

| 阶段 | 状态 | 说明 |
|------|------|------|
| **Available** | 空闲 | PV 已创建，等待 PVC 来绑定 |
| **Bound** | 使用中 | PV 与 PVC 已绑定，Pod 可以使用 |
| **Released** | 已释放 | PVC 被删了，PV 的数据还在，等待回收策略执行 |
| **Failed** | 失败 | 回收策略执行失败 |

### 3.3 ReclaimPolicy：PVC 释放后 PV 怎么办？

当 PVC 被删除后，绑定的 PV 就进入了 Released 状态。这时候数据怎么办？Kubernetes 提供三种回收策略：

| 策略 | 行为 | 适用场景 |
|------|------|----------|
| **Retain**（保留） | PV 变为 Released，数据保留，需要管理员手动处理 | 重要数据，需要人工确认后才回收 |
| **Recycle**（回收） | 删除 PV 中的数据（执行 `rm -rf`），PV 变回 Available | ⚠️ **v1.30 已废弃**，用 Delete + 动态供给替代 |
| **Delete**（删除） | 删除 PV 对应的底层存储资源（如云盘会被删掉），PV 消失 | 动态供给时常用，配合 StorageClass 使用 |

> **注意**：Recycle 策略在 v1.30 中已经被标记为废弃（deprecated），新环境不建议使用。现在的做法是：静态 PV 用 Retain，动态 PV 用 Delete。

### 3.4 创建一个 NFS PV

来看一个真实的 NFS PV 配置：

```yaml
# nfs-pv.yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: nfs-pv-mysql        # PV 的名字，全局唯一
  labels:
    app: mysql              # 标签，可以用来做匹配
spec:
  capacity:
    storage: 10Gi           # 容量：10GiB
  accessModes:
    - ReadWriteOnce         # 访问模式：单节点读写
  persistentVolumeReclaimPolicy: Retain   # 回收策略：保留数据
  storageClassName: manual-nfs           # StorageClass 名（静态绑定也推荐指定）
  nfs:
    server: 192.168.3.85    # NFS 服务器地址
    path: /data/pv-mysql    # NFS 共享路径
```

应用它：

```bash
$ kubectl apply -f nfs-pv.yaml
persistentvolume/nfs-pv-mysql created

$ kubectl get pv
NAME           CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS      CLAIM   STORAGECLASS   AGE
nfs-pv-mysql   10Gi       RWO            Retain           Available           manual-nfs     5s
```

看到 **STATUS 是 Available**，说明这块存储已就绪，等着 PVC 来认领。

### 3.5 创建一个 hostPath PV（测试用）

hostPath PV 绑定在特定 Node 上，生产环境**不推荐**，但本地测试很方便：

```yaml
# hostpath-pv.yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: hostpath-pv-test
spec:
  capacity:
    storage: 5Gi
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  storageClassName: manual-hostpath
  hostPath:
    path: /data/k8s-pv-test   # Node 上的真实路径
    type: DirectoryOrCreate    # 不存在就创建
```

> ⚠️ hostPath PV 的数据随 Node 走。Pod 被调度到 Node A 就用 A 的数据，调度到 Node B 就用 B 的数据（B 上可能根本没有）。只适合测试。

### 3.6 AccessModes 详解

PV 的访问模式决定了它能被怎么使用，这是一个容易踩坑的点：

| AccessMode | 缩写 | 说明 | 适用场景 |
|------------|------|------|----------|
| **ReadWriteOnce** | RWO | 单个 Node 读写 | MySQL、PostgreSQL 等单实例数据库 |
| **ReadOnlyMany** | ROX | 多个 Node 只读 | 静态网站、配置文件分发 |
| **ReadWriteMany** | RWX | 多个 Node 读写 | NFS、CephFS 等共享文件系统 |
| **ReadWriteOncePod** | RWOP | 单个 Pod 读写（v1.27+） | 确保同一时间只有一个 Pod 能写 | |

> **RWOP** 是 v1.27 引入的新模式，跟 RWO 的区别是：RWO 允许同一 Node 上多个 Pod 访问，RWOP 限制到 Pod 级别。对于需要严格单写者的场景很有用。

**关键点**：AccessMode 不是强制的限制！它只是一个"声明"。如果你声明了 RWO，但底层存储实际是 NFS（支持多节点读写），Kubernetes 也不会阻止你多节点挂载。**AccessMode 是约束调度器行为，不是底层锁。**

---

## 四、PVC（PersistentVolumeClaim）详解

> **这段讲什么**：PVC 的概念、参数配置、以及它和 PV 之间的绑定关系。

### 4.1 PVC 是什么

PVC 是开发者的"存储申请单"——"我要一块存储，大小多少、读写什么模式"。

跟 PV 的关系：**PVC 是对 PV 的筛选和绑定**。PVC 不关心底层是 NFS 还是 Ceph，它只关心自己需要什么。

### 4.2 PVC 的核心参数

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mysql-pvc           # PVC 的名字
spec:
  accessModes:
    - ReadWriteOnce          # 我需要单节点读写
  resources:
    requests:
      storage: 5Gi           # 我需要 5GiB
  storageClassName: manual-nfs   # 指定 StorageClass
```

逐行解读：

| 字段 | 说明 |
|------|------|
| `accessModes` | 需要的访问模式，必须与 PV 的 accessModes 有交集 |
| `resources.requests.storage` | 需要的存储容量，PV 的容量必须 ≥ 这个值 |
| `storageClassName` | 指定 StorageClass，必须与 PV 的 storageClassName 一致 |
| `volumeName`（可选） | 直接指定要绑定的 PV 名字（强绑定，跳过匹配逻辑） |

### 4.3 PVC 与 PV 的绑定规则

绑定不是随便绑的，Kubernetes 有一套匹配规则：

1. **StorageClass 必须一致**：PVC 和 PV 的 `storageClassName` 必须相同
2. **AccessMode 必须兼容**：PVC 请求的模式必须在 PV 支持的范围内
3. **容量必须足够**：PV 的容量 ≥ PVC 请求的容量
4. **先到先得**：满足以上条件的 PV 可能有多个，选容量最小的那个（最小满足原则）

举个例子：

```
PVC 需求：storageClassName=manual-nfs, RWO, 5Gi

PV-1：manual-nfs, RWO, 10Gi  ✅ 匹配
PV-2：manual-nfs, RWO, 5Gi   ✅ 匹配（更精确，优先）
PV-3：manual-nfs, RWO, 3Gi   ❌ 容量不足
PV-4：manual-fast, RWO, 10Gi ❌ StorageClass 不匹配
PV-5：manual-nfs, RWX, 10Gi ✅ 匹配（RWX 包含 RWO）
```

PV-2 会被优先绑定（容量最小满足原则）。如果 PV-2 已被占用，则绑定 PV-1。

### 4.4 创建 PVC

```yaml
# mysql-pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mysql-pvc
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 5Gi
  storageClassName: manual-nfs
```

```bash
$ kubectl apply -f mysql-pvc.yaml
persistentvolumeclaim/mysql-pvc created

# 等 1-2 秒再看状态
$ kubectl get pvc
NAME        STATUS   VOLUME         CAPACITY   ACCESS MODES   STORAGECLASS   AGE
mysql-pvc   Bound    nfs-pv-mysql   10Gi       RWO            manual-nfs     3s

$ kubectl get pv
NAME           CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS      CLAIM              STORAGECLASS   AGE
nfs-pv-mysql   10Gi       RWO            Retain           Bound       default/mysql-pvc  manual-nfs     30s
```

看到 **PVC 的 STATUS 是 Bound**，**PV 的 STATUS 从 Available 变成了 Bound**，说明绑定成功。

注意 PV 的 CLAIM 列变成了 `default/mysql-pvc`——这是 PVC 的命名空间/名字。**PVC 是命名空间级别的资源**，但 PV 是集群级别的资源。一个 PV 只能被同一个命名空间里的 PVC 绑定。

> ⚠️ 这是一个常见坑：PVC 在 `default` 命名空间，PV 绑定到 `default/mysql-pvc`，但你的 Deployment 在 `prod` 命名空间——PVC 找不到，Pod 启动失败。

---

## 五、PV 与 PVC 的绑定机制：静态 vs 动态

> **这段讲什么**：PV/PVC 的两种绑定方式——静态绑定是管理员手动创建 PV，动态绑定由 StorageClass 自动创建。

### 5.1 静态绑定（Static Provisioning）

就是我们上面演示的方式：管理员先创建 PV，开发者再创建 PVC，系统自动匹配绑定。

```
管理员：创建 PV（10Gi NFS）
         ↓
系统：PV 进入 Available
         ↓
开发者：创建 PVC（需要 5Gi RWO）
         ↓
系统：匹配 → 绑定 → PV 和 PVC 都变 Bound
```

**静态绑定的局限**：管理员得提前预估需要多少 PV、多大的容量。这跟提前采购办公用品一样——买多了浪费，买少了不够。

### 5.2 动态绑定（Dynamic Provisioning）

动态绑定的思路是：**PV 不需要提前创建，用 StorageClass 在 PVC 创建时自动生成**。

```
管理员：创建 StorageClass（定义"如何创建存储"）
         ↓
开发者：创建 PVC（指定 storageClassName）
         ↓
系统：StorageClass 自动调用存储插件创建 PV
         ↓
系统：新 PV 与 PVC 自动绑定
```

这就是我们下篇要重点讲的 StorageClass。它解决了静态绑定需要人工维护 PV 的问题，是生产环境的主流方式。

### 5.3 storageClassName 的关键作用

`storageClassName` 是 PVC 和 PV（或 StorageClass）之间的"身份证号"：

- **静态绑定**：PVC 和 PV 的 `storageClassName` 必须完全一致（包括值都是 `""`）
- **动态绑定**：PVC 的 `storageClassName` 对应一个 StorageClass 对象

有个特殊情况：`storageClassName: ""`。如果 PVC 和 PV 都不指定 storageClassName，它们可以互相匹配。但**不推荐**这种做法，因为集群大了之后，PV 和 PVC 会混乱地互相绑定。

> **最佳实践**：始终指定 `storageClassName`，即使你用的是静态 PV。这样每个存储池有自己的标识，不会串。

---

## 六、实战：用 PV/PVC 部署 MySQL

> **这段讲什么**：完整走一遍 PV → PVC → Deployment 的流程，验证数据持久化。

理论讲够了，来个实战。我们要用 PV/PVC 部署一个 MySQL，验证 Pod 重启后数据不丢。

### 6.1 前置准备：创建 NFS 共享目录

在 NFS 服务器上（假设是 192.168.3.85）：

```bash
# 创建专用的 PV 数据目录
sudo mkdir -p /data/pv-mysql
sudo chmod 777 /data/pv-mysql

# 确保 NFS 导出配置包含这个路径
# /etc/exports 添加：
# /data/pv-mysql *(rw,sync,no_subtree_check,no_root_squash)
sudo exportfs -arv
```

### 6.2 第一步：创建 PV

```yaml
# mysql-pv.yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: nfs-pv-mysql
  labels:
    env: demo
spec:
  capacity:
    storage: 10Gi
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  storageClassName: manual-nfs
  nfs:
    server: 192.168.3.85
    path: /data/pv-mysql
```

```bash
$ kubectl apply -f mysql-pv.yaml
persistentvolume/nfs-pv-mysql created

$ kubectl get pv
NAME           CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS      CLAIM   STORAGECLASS   AGE
nfs-pv-mysql   10Gi       RWO            Retain           Available           manual-nfs     2s
```

✅ PV 就绪。

### 6.3 第二步：创建 PVC

```yaml
# mysql-pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mysql-pvc
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 5Gi
  storageClassName: manual-nfs
```

```bash
$ kubectl apply -f mysql-pvc.yaml
persistentvolumeclaim/mysql-pvc created

# 查看绑定状态
$ kubectl get pvc mysql-pvc
NAME        STATUS   VOLUME         CAPACITY   ACCESS MODES   STORAGECLASS   AGE
mysql-pvc   Bound    nfs-pv-mysql   10Gi       RWO            manual-nfs     2s

$ kubectl get pv nfs-pv-mysql
NAME           CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS   CLAIM              STORAGECLASS   AGE
nfs-pv-mysql   10Gi       RWO            Retain           Bound    default/mysql-pvc  manual-nfs     15s
```

✅ PVC 已绑定到 PV。注意 PVC 申请 5Gi，但 PV 实际有 10Gi——PVC 实际可以使用的上限是 10Gi（或者说由底层文件系统决定）。

### 6.4 第三步：创建 MySQL Deployment

```yaml
# mysql-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mysql
spec:
  replicas: 1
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
        env:
        - name: MYSQL_ROOT_PASSWORD
          value: "MyS3cretPass"     # 仅演示，生产环境用 Secret
        - name: MYSQL_DATABASE
          value: "testdb"
        ports:
        - containerPort: 3306
        volumeMounts:
        - name: mysql-data          # volume 名字
          mountPath: /var/lib/mysql  # 容器内挂载点
      volumes:
      - name: mysql-data
        persistentVolumeClaim:
          claimName: mysql-pvc      # 引用 PVC 名字
```

看到关键区别了吧？Deployment 的 `volumes` 部分，不再是 `nfs: { server: ..., path: ... }`，而是：

```yaml
volumes:
  - name: mysql-data
    persistentVolumeClaim:
      claimName: mysql-pvc
```

**Pod 完全不知道底层是什么存储。** 它只知道自己要一块名叫 `mysql-pvc` 的存储。这就是抽象的力量。

```bash
$ kubectl apply -f mysql-deployment.yaml
deployment.apps/mysql created

# 等待 Pod 就绪
$ kubectl get pods -l app=mysql -w
NAME                    READY   STATUS    RESTARTS   AGE
mysql-7d4b8c6f5-xk9lm   1/1     Running   0          15s
```

### 6.5 第四步：写入测试数据

```bash
# 进入 MySQL Pod
$ kubectl exec -it mysql-7d4b8c6f5-xk9lm -- mysql -uroot -pMyS3cretPass

# 在 MySQL 里执行
mysql> USE testdb;
mysql> CREATE TABLE k8s_test (id INT PRIMARY KEY, message VARCHAR(100));
mysql> INSERT INTO k8s_test VALUES (1, 'Hello from PV/PVC!');
mysql> SELECT * FROM k8s_test;
+----+---------------------+
| id | message             |
+----+---------------------+
|  1 | Hello from PV/PVC! |
+----+---------------------+
1 row in set (0.00 sec)

mysql> EXIT;
```

### 6.6 第五步：验证数据持久化——删除 Pod

```bash
# 删除 Pod（Deployment 会自动重建）
$ kubectl delete pod mysql-7d4b8c6f5-xk9lm
pod "mysql-7d4b8c6f5-xk9lm" deleted

# 等待新 Pod 就绪
$ kubectl get pods -l app=mysql -w
NAME                    READY   STATUS    RESTARTS   AGE
mysql-7d4b8c6f5-jp4qn   0/1     ContainerCreating   0     2s
mysql-7d4b8c6f5-jp4qn   1/1     Running             0     8s

# 进入新 Pod 查询数据
$ kubectl exec -it mysql-7d4b8c6f5-jp4qn -- mysql -uroot -pMyS3cretPass -e "SELECT * FROM testdb.k8s_test;"
+----+---------------------+
| id | message             |
+----+---------------------+
|  1 | Hello from PV/PVC! |
+----+---------------------+
1 row in set (0.00 sec)
```

🎉 **数据完好无损！** 新 Pod 自动挂载了同一个 PVC（PVC 还是 Bound 状态），所以数据还在。

> 💡 如果是 emptyDir，Pod 删了数据就没了。如果是 hostPath 但新 Pod 调度到了另一个 Node，数据也丢了。**只有 PV/PVC（配合合适的后端存储）才能保证真正的数据持久化。**

---

## 七、PVC 的扩缩容

> **这段讲什么**：PVC 的容量可以扩容（但不能缩容），以及实际操作方法。

### 7.1 PVC 能不能调整大小？

**可以扩容，不能缩容。** 这跟 AWS EBS 的行为一致——云盘只能往大扩，不能往小缩。

前提条件：
1. PVC 的 StorageClass 的 `allowVolumeExpansion` 必须设为 `true`
2. 底层存储后端支持扩容（NFS 一般支持，云盘看具体产品）
3. PVC 的 accessModes 包含 RWO（RWX 的扩容支持有限）

### 7.2 实操扩容

先检查 StorageClass 是否允许扩容：

```bash
$ kubectl get storageclass manual-nfs -o yaml
```

如果看到 `allowVolumeExpansion: true`，就可以扩容了。

修改 PVC，把 `storage: 5Gi` 改成 `storage: 8Gi`：

```yaml
# mysql-pvc-resize.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mysql-pvc
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 8Gi           # 从 5Gi 扩到 8Gi
  storageClassName: manual-nfs
```

```bash
$ kubectl apply -f mysql-pvc-resize.yaml
persistentvolumeclaim/mysql-pvc configured

# 等待扩容完成
$ kubectl get pvc mysql-pvc -w
NAME        STATUS   VOLUME         CAPACITY   ACCESS MODES   STORAGECLASS   AGE
mysql-pvc   Bound    nfs-pv-mysql   8Gi        RWO            manual-nfs     5m
```

> ⚠️ 有些 StorageClass 不支持 `allowVolumeExpansion`，这时候改 PVC 的 storage 不会报错，但也不会生效。**记得在 StorageClass 层面开启这个选项。**

### 7.3 缩容？不可能的

```bash
$ kubectl edit pvc mysql-pvc
# 把 storage 从 8Gi 改成 3Gi
```

系统会报错：

```
Error from server (Invalid): persistentvolumeclaims "mysql-pvc" is forbidden: 
only volume expansion is allowed, not shrinking
```

"只能膨胀，不能缩小"——很合理，想象一下你缩容了一块正在用的云盘，数据丢了找谁？

---

## 八、常见问题与坑

> **这段讲什么**：PV/PVC 使用中最容易踩的坑，以及解决方案。

### 坑 1：PVC 一直 Pending，绑不上 PV

这是最常见的问题。排查三板斧：

```bash
# 查看 PVC 的详细事件
$ kubectl describe pvc mysql-pvc
```

常见原因和解决：

| 原因 | 现象 | 解决 |
|------|------|------|
| 没有 Available 的 PV | Events: `no volumes found matching class` | 检查 PV 状态，确认有 Available 的 PV |
| storageClassName 不匹配 | PVC 是 `""`，PV 是 `manual-nfs` | 统一 storageClassName |
| accessMode 不匹配 | PVC 要 RWX，PV 只有 RWO | 创建支持 RWX 的 PV |
| 容量不足 | PVC 要 20Gi，PV 最大 10Gi | 创建更大的 PV |
| 不同命名空间 | PVC 在 `prod`，PV 绑给了 `default/mysql-pvc` | PVC 和使用它的资源要在同一命名空间 |

### 坑 2：PVC 删不掉

删 PVC 时一直卡住？检查 PV 的 ReclaimPolicy。

如果 PV 是 `Retain`，删除 PVC 后 PV 会变成 `Released`，但不会自动删除。这本身不是问题——但如果 PVC 一直显示 Terminating，可能是：

1. 有 Pod 还在使用这个 PVC
2. 集群控制器异常

```bash
# 强制删除（谨慎使用）
$ kubectl delete pvc mysql-pvc --grace-period=0 --force
```

删完 PVC 后，PV 变成 Released。管理员需要手动清理 Released 的 PV：

```bash
# 查看 Released 的 PV
$ kubectl get pv | grep Released

# 方式一：手动删除 PV（如果数据不需要了）
$ kubectl delete pv nfs-pv-mysql

# 方式二：保留 PV，让其他 PVC 重新绑定（修改 PV 的 claimRef）
$ kubectl edit pv nfs-pv-mysql
# 删除 spec.claimRef 的内容，PV 会回到 Available
```

### 坑 3：storageClassName 写错导致绑定不上

```yaml
# PVC 这边
storageClassName: manual-nfs

# PV 这边
storageClassName: manual-NFS    # 大小写不一样！
```

Kubernetes 的 storageClassName **区分大小写**！`manual-nfs` ≠ `manual-NFS`。这个坑非常隐蔽，因为两边看起来"差不多"。

> **最佳实践**：在团队里约定统一的命名规范（比如全小写、用 `-` 分隔），并在 CI/CD 里做 lint 检查。

### 坑 4：Pod 使用 PVC 但不显示挂载

Pod 启动了，但进入容器发现挂载点是空的？

```bash
$ kubectl describe pod mysql-xxx
```

看 Events 里有没有类似这样的警告：

```
Warning  FailedMount  Unable to attach or mount volumes: ...
```

可能原因：
1. PVC 不是 Bound 状态
2. Node 上没有挂载对应存储的权限/插件
3. 存储后端（NFS 服务器）不可达

### 坑 5：Retain 策略导致数据残留

用 Retain 策略时，删除 PVC 后 PV 变成 Released，数据还在。如果你以为数据被清了去创建新 PV 用同一个 NFS 路径——恭喜，新数据混着旧数据。

**处理 Released PV 的正确流程：**

```bash
# 1. 检查旧数据是否还需要
$ ls /data/pv-mysql/    # 在 NFS 服务器上

# 2a. 不需要了——清理后重新启用 PV
$ kubectl patch pv nfs-pv-mysql -p '{"spec":{"claimRef": null}}'
# PV 回到 Available，可被新 PVC 绑定

# 2b. 需要保留——把 PV 标记为 Available 但保留数据
$ kubectl edit pv nfs-pv-mysql
# 删除 metadata.finalizers 和 spec.claimRef
```

---

## 九、PV/PVC vs 基础 Volume：什么时候用哪个？

> **这段讲什么**：一张对比表帮你决定在不同场景下选择 PV/PVC 还是直接 Volume。

| 维度 | 直接 Volume（emptyDir/hostPath/NFS） | PV/PVC |
|------|------|------|
| **存储生命周期** | 跟 Pod 走 | 独立于 Pod |
| **存储管理** | 开发者自己管 | 管理员和开发者分离 |
| **存储后端替换** | 改所有 Pod YAML | 改 PV 配置即可 |
| **数据持久化** | emptyDir 不持久，hostPath 绑 Node | 取决于 PV 后端（NFS/Ceph/云盘） |
| **动态供给** | 不支持 | 支持（配合 StorageClass） |
| **使用复杂度** | 简单直接 | 需要理解 PV/PVC 绑定机制 |
| **适合场景** | 临时数据、单机测试、简单共享 | 生产环境、需要持久化的数据、团队协作 |
| **命名空间隔离** | 无隔离 | PVC 是命名空间级别的 |

### 选择指南

```
你的数据需要跨 Pod 保留吗？
├── 不需要 → emptyDir（临时文件、缓存）
├── 需要，但只在这台 Node 上用 → hostPath（调试用）
├── 需要，而且要跨 Node
│   ├── 开发/测试环境，简单场景 → 直接 NFS Volume
│   └── 生产环境/多团队 → PV/PVC
│       ├── 存储类型固定，手动管理 → 静态 PV
│       └── 需要按需创建 → StorageClass（下篇讲）
```

**简单原则：但凡数据重要，就用 PV/PVC。** 多写几行 YAML 总比数据丢了强。

---

## 十、完整工作流回顾

让我们把整个 PV/PVC 的工作流串一遍，确保没有遗漏：

```
┌─────────────────────────────────────────────────────┐
│ 管理员操作                                           │
│                                                     │
│  1. 准备存储后端（NFS 目录、云盘等）                    │
│  2. 创建 PV（定义容量、访问模式、回收策略）             │
│     → PV 状态：Available                             │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│ 开发者操作                                           │
│                                                     │
│  3. 创建 PVC（声明需要的容量和访问模式）                │
│     → PVC 状态：Bound（匹配到 PV）                    │
│     → PV 状态：Bound                                 │
│  4. 创建 Deployment/StatefulSet                      │
│     → volumes 引用 PVC                               │
│     → Pod 挂载 PVC                                   │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│ 运行时                                              │
│                                                     │
│  5. Pod 启动，PVC 对应的存储被挂载到容器               │
│  6. Pod 重启/重建，数据持久化                         │
│  7. PVC 删除                                         │
│     → ReclaimPolicy 生效                             │
│       - Retain：数据保留，PV 变 Released              │
│       - Delete：PV 和底层存储都被删除                 │
└─────────────────────────────────────────────────────┘
```

---

## 十一、总结卡片

```
┌────────────────────────────────────────────────────┐
│                                                    │
│  📦 PV & PVC 核心要点                              │
│                                                    │
│  ● PV = 存储资源（管理员创建，集群级别）             │
│  ● PVC = 存储申请（开发者创建，命名空间级别）        │
│  ● Pod → PVC → PV → 真实存储，三层解耦             │
│                                                    │
│  🔄 PV 生命周期                                    │
│  Available → Bound → Released → Failed            │
│                                                    │
│  ♻️ ReclaimPolicy                                  │
│  - Retain：保留数据（推荐用于静态 PV）               │
│  - Delete：删除存储（推荐用于动态 PV）               │
│  - Recycle：已废弃，别用                            │
│                                                    │
│  📊 AccessModes                                    │
│  - RWO：单 Node 读写（数据库首选）                  │
│  - ROX：多 Node 只读                               │
│  - RWX：多 Node 读写（NFS/CephFS）                 │
│  - RWOP：单 Pod 读写（v1.27+）                     │
│                                                    │
│  🔗 绑定三要素                                     │
│  1. storageClassName 一致                          │
│  2. accessMode 兼容                                │
│  3. PV 容量 ≥ PVC 容量                            │
│                                                    │
│  ⚠️ 常见坑                                        │
│  - PVC 和 Pod 不在同一命名空间                      │
│  - storageClassName 大小写不一致                    │
│  - Retain 策略下 Released PV 的数据残留             │
│  - PVC 只能扩不能缩                                 │
│                                                    │
└────────────────────────────────────────────────────┘
```

📌 **下一篇**：PV/PVC 解决了存储的声明式管理，但还得手动创建 PV——StorageClass 让存储"按需创建"，配合 CSI 插件对接各种存储后端，生产环境必备，下篇见。


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

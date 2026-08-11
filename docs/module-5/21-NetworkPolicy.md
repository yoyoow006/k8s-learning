# K8s NetworkPolicy 实战：微服务之间该不该通信，你说了算

> NetworkPolicy 基础、ingress/egress 规则、跨 namespace 隔离、生产环境默认拒绝策略、前后端分离实战

上一篇我们深入聊了 ServiceAccount——Pod 的身份标识。但有了身份只是解决了"你是谁"的问题，还有一个更基础的安全维度：**Pod 之间的网络流量，谁能访问谁？** 在默认情况下，K8s 集群里任何 Pod 都能访问任何 Pod，这就像一栋办公楼里所有房间的门都是敞开的。NetworkPolicy 就是那把锁——让你精确控制哪些 Pod 可以通信，哪些不行。

---

## 一、为什么需要 NetworkPolicy

### 默认网络：全通的铁屋子

K8s 集群创建好之后，网络模型是这样的：

```
# 默认网络拓扑
┌─────────────────────────────────────────────────┐
│              K8s Cluster                          │
│                                                   │
│  ┌─────────┐     ┌─────────┐     ┌─────────┐    │
│  │ Pod A   │────▶│ Pod B   │────▶│ Pod C   │    │
│  │ frontend│     │ backend │     │ database│    │
│  └─────────┘     └─────────┘     └─────────┘    │
│       │              │                │          │
│       │──────────────┼────────────────┘          │
│       └──────────────┘                            │
│                                                   │
│  所有 Pod 之间网络完全互通，没有任何限制            │
└─────────────────────────────────────────────────┘
```

这意味着：

- **frontend Pod 可以直接访问 database Pod**（绕过了 backend）
- **一个被攻破的 Pod 可以扫描整个集群**的所有服务
- **新部署的测试 Pod 可以直连生产数据库**（如果在同一个集群）
- **恶意 Pod 可以发起横向移动攻击**（lateral movement）

**类比一下：**

你住在一栋公寓楼里，每家住着不同的应用。K8s 默认的网络就像——**所有房间的门都是敞开的，任何人可以随便进出任何房间**。你家的金库（数据库）和客厅（前端）一样开放，邻居（其他 Pod）随时可以来串门。

这在开发环境可能没问题，但在生产环境？**绝对不行。**

### RBAC 管不了网络

上一篇讲的 ServiceAccount 和 RBAC 控制的是 **API 层面的权限**——谁能调用 `kubectl get pods`、谁能 `kubectl delete deploy`。但网络层面的流量，RBAC 完全管不着：

| 维度 | RBAC | NetworkPolicy |
|------|------|---------------|
| 管什么 | K8s API 调用权限 | Pod 之间的网络流量 |
| 作用层 | API Server（控制面） | 网络层（数据面） |
| 类比 | 谁有门禁卡能进大楼 | 进了大楼后谁能进哪个房间 |
| 默认行为 | 拒绝所有 | **允许所有** |

注意最后一点：RBAC 默认拒绝，而 **NetworkPolicy 默认允许**。这恰恰是最危险的地方——你不创建任何 NetworkPolicy，集群网络就是全通的。

### 真实的安全风险

来看几个真实场景：

**场景 1：SSRF 攻击横向移动**

```
# 攻击者通过 Web 漏洞拿到了 frontend Pod 的 shell
# 由于没有 NetworkPolicy，攻击者可以：
curl https://10.244.1.5:5432    # 直连 PostgreSQL 数据库
curl https://10.244.2.3:6379    # 直连 Redis
curl https://10.244.3.1:8080    # 访问内部管理接口
# 整个集群沦陷
```

**场景 2：应用 Bug 导致误操作**

```
# 一个新部署的数据同步工具配置写错了
# 本来应该连测试库，结果连上了生产库
# 没有 NetworkPolicy 隔离 → 数据被覆盖
```

**场景 3：合规性要求**

```
# PCI-DSS / 等保要求：支付网关必须与其他网络隔离
# 没有网络隔离 → 审计不通过
```

这些问题的共同解决方案就是——**NetworkPolicy**。

---

## 二、NetworkPolicy 是什么

### 核心概念

NetworkPolicy 是 K8s 的一个 **网络资源类型**（`networking.k8s.io/v1`），用于控制 Pod 之间以及 Pod 与外部之间的网络流量。

**一句话定义：NetworkPolicy 是一组白名单规则，定义了哪些 Pod 可以和哪些 Pod 通信。**

### 关键特性

1. **白名单机制**：NetworkPolicy 是白名单，不是黑名单。一旦有策略选中了某个 Pod，只有策略允许的流量才能通过，其余全部拒绝
2. **标签选择器驱动**：和 K8s 其他资源一样，用 label selector 来选择目标 Pod
3. **namespace 级别**：NetworkPolicy 是 namespace 级资源，但可以跨 namespace 引用
4. **方向控制**：可以分别控制 ingress（入站）和 egress（出站）

### 资源结构

一个 NetworkPolicy 的核心字段：

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: my-policy
  namespace: my-app
spec:
  podSelector:          # 1. 选择哪些 Pod 受这个策略约束
    matchLabels:
      app: backend
  policyTypes:          # 2. 策略类型：入站、出站、或两者
  - Ingress
  - Egress
  ingress:              # 3. 入站规则（谁能访问我）
  - # ...
  egress:               # 4. 出站规则（我能访问谁）
  - # ...
```

**用门禁系统类比：**

| NetworkPolicy 字段 | 门禁系统类比 |
|---|---|
| `podSelector` | 这条规则贴在哪个门上（选择受控 Pod） |
| `policyTypes: Ingress` | 控制谁能进来 |
| `policyTypes: Egress` | 控制谁能出去 |
| `ingress` 规则 | 允许进入的白名单 |
| `egress` 规则 | 允许外出的白名单 |
| 没有 NetworkPolicy | 门敞开着，随意进出 |

### 工作原理

```
                    NetworkPolicy 生效流程
                    
┌──────────────────────────────────────────────────────────┐
│                                                          │
│  1. 你创建 NetworkPolicy 资源                            │
│     ↓                                                    │
│  2. API Server 存储 NetworkPolicy                        │
│     ↓                                                    │
│  3. CNI 插件（如 Calico/Cilium）监听到新策略              │
│     ↓                                                    │
│  4. CNI 插件将策略翻译成底层网络规则                       │
│     - Calico → iptables / eBPF 规则                      │
│     - Cilium → eBPF 规则                                 │
│     ↓                                                    │
│  5. 流量经过时按规则过滤                                  │
│     匹配白名单 → 放行                                    │
│     不匹配 → 丢弃                                        │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

> ⚠️ **关键点**：NetworkPolicy 资源只是声明，真正执行过滤的是 **CNI 网络插件**。如果你的 CNI 不支持 NetworkPolicy，创建再多策略也不会生效——流量照旧全通。

---

## 三、前提条件：你的 CNI 支持吗

这是最容易踩的坑：**不是所有 CNI 插件都支持 NetworkPolicy**。

### CNI 插件支持矩阵

| CNI 插件 | 支持 NetworkPolicy | 说明 |
|----------|:-----------------:|------|
| **Calico** | ✅ | 最常用的 NetworkPolicy 方案，功能完整 |
| **Cilium** | ✅ | 基于 eBPF，高性能，还支持 L7 策略 |
| **Weave Net** | ✅ | 已停止维护，功能完整 |
| **Antrea** | ✅ | 基于 OVS，VMware 出品 |
| **kube-router** | ✅ | 轻量级方案 |
| **Flannel** | ❌ | **最常用的简单 CNI，但不支持 NetworkPolicy** |
| ** Canal** | ✅ | Flannel + Calico 的组合 |

**Flannel 不支持 NetworkPolicy** 是最常见的坑。Flannel 因为简单易用，很多教程和本地环境都用它。但如果你在 Flannel 集群上创建 NetworkPolicy，K8s 会接受你的 YAML（不会报错），但策略**完全不会生效**——流量照旧全通。

### 检查你的集群是否支持

**方法 1：查看 CNI 配置**

```bash
# 查看节点上的 CNI 插件
ls /etc/cni/net.d/

# 如果看到 calico 或 cilium 相关配置，大概率支持
# 如果只有 flannel 相关配置，不支持
```

**方法 2：查看集群 Pod**

```bash
# 查看 kube-system 里的网络组件
kubectl get pods -n kube-system | grep -E 'calico|cilium|weave|flannel'

# Calico 示例
calico-node-xxxxx     1/1     Running

# Cilium 示例
cilium-xxxxx          1/1     Running

# Flannel 示例（不支持 NP）
kube-flannel-ds-xxxxx 1/1     Running
```

**方法 3：实际测试**

```bash
# 创建一个测试 NetworkPolicy（拒绝所有入站流量）
cat <<EOF | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: test-np-support
  namespace: default
spec:
  podSelector: {}
  policyTypes:
  - Ingress
EOF

# 创建两个测试 Pod
kubectl run test-a --image=nginx
kubectl run test-b --image=busybox -- sleep 3600

# 从 test-b 尝试访问 test-a
kubectl exec test-b -- wget -qO- --timeout=2 http://test-a

# 如果 wget 超时 → NetworkPolicy 生效（CNI 支持）
# 如果 wget 成功 → NetworkPolicy 没生效（CNI 不支持）

# 清理
kubectl delete networkpolicy test-np-support
kubectl delete pod test-a test-b
```

> 💡 **如果你的集群用 Flannel**：可以考虑迁移到 Calico，或者安装 Calico 作为策略层（Canal 模式），不需要换掉 Flannel 的网络模型。

---

## 四、ingress 规则（入站控制）

ingress 规则控制的是：**谁能访问被选中的 Pod**。

### 基本概念

```
┌──────────────────────────────────────────────┐
│               ingress（入站）                   │
│                                                │
│  客户端 ────→ [NetworkPolicy] ────→ 目标 Pod   │
│              （过滤进入的流量）                   │
│                                                │
│  "谁可以访问我？通过哪个端口？"                  │
└──────────────────────────────────────────────┘
```

### 示例 1：只允许特定 label 的 Pod 访问

最常见的场景：backend Pod 只允许 frontend Pod 访问。

```yaml
# ingress-backend-only-frontend.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-only-allow-frontend
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: backend          # 这条策略作用于 app=backend 的 Pod
  policyTypes:
  - Ingress                 # 只控制入站流量
  ingress:
  - from:
    - podSelector:          # 只允许带这些标签的 Pod 访问
        matchLabels:
          app: frontend
    ports:
    - protocol: TCP
      port: 8080            # 只允许访问 8080 端口
```

```bash
kubectl apply -f ingress-backend-only-frontend.yaml

# 验证：frontend Pod 可以访问 backend
kubectl exec frontend-pod -- curl -s http://backend:8080
# 正常返回

# 验证：其他 Pod 无法访问 backend
kubectl exec other-pod -- curl -s --connect-timeout 2 http://backend:8080
# 超时，被 NetworkPolicy 拒绝
```

**规则解读：**

- `podSelector: app=backend` → 这条策略约束的是 backend Pod
- `policyTypes: [Ingress]` → 只管入站流量（出站不受限）
- `ingress.from.podSelector: app=frontend` → 只允许 frontend Pod 的流量进入
- `ingress.ports: 8080` → 只允许访问 8080 端口（其他端口全部拒绝）

### 示例 2：端口白名单

一个应用暴露多个端口，但只想开放部分端口：

```yaml
# ingress-port-whitelist.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-port-whitelist
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: api-server
  policyTypes:
  - Ingress
  ingress:
  # 规则 1：HTTP 流量，允许所有 Pod 访问 80 端口
  - from:
    - podSelector: {}        # 空 selector = 所有 Pod
    ports:
    - protocol: TCP
      port: 80

  # 规则 2：Metrics 接口，只允许监控系统的 Pod 访问
  - from:
    - podSelector:
        matchLabels:
          app: prometheus
    ports:
    - protocol: TCP
      port: 9090             # metrics 端口

  # 规则 3：健康检查，允许 K8s 节点访问（通过 IP 段）
  - from:
    - ipBlock:
        cidr: 10.244.0.0/16  # Pod CIDR
    ports:
    - protocol: TCP
      port: 8081             # 健康检查端口
```

**多规则逻辑：ingress 是一个数组，多条规则之间是 **OR（或）** 关系。** 任何一条规则匹配，流量就被允许。

### 示例 3：禁止所有入站流量

最严格的策略——完全禁止入站，Pod 变成一座孤岛（但出站不受限制）：

```yaml
# ingress-deny-all.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: deny-all-ingress
  namespace: production
spec:
  podSelector: {}            # 空 selector = 选择 namespace 下所有 Pod
  policyTypes:
  - Ingress
  ingress: []                # 空 ingress 数组 = 不允许任何入站流量
```

```bash
kubectl apply -f ingress-deny-all.yaml

# 此时 production namespace 下所有 Pod 的入站流量都被拒绝
# 但出站流量不受影响（因为没有 Egress 策略）
```

**注意两个"空"的含义：**

| 写法 | 含义 |
|------|------|
| `podSelector: {}` | 选择 namespace 下**所有 Pod** |
| `podSelector: matchLabels: {}` | 同上，选择**所有 Pod** |
| `ingress: []` | **不允许任何**入站流量 |
| 不写 `ingress` 字段 | 取决于 policyTypes，有 Ingress 则不允许任何入站 |
| 不写 `policyTypes` | 根据是否有 ingress/egress 字段自动推断 |

> ⚠️ **空选择器的陷阱**：`podSelector: {}` 不等于"不选择任何 Pod"，而是"选择所有 Pod"！这是新手最容易犯的错误。如果不想选任何 Pod，应该不创建 NetworkPolicy。

### 示例 4：允许特定 IP 段访问

有时候需要允许外部 IP 访问集群内的服务：

```yaml
# ingress-allow-cidr.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-corporate-network
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: admin-panel
  policyTypes:
  - Ingress
  ingress:
  - from:
    - ipBlock:
        cidr: 192.168.1.0/24       # 允许公司办公网段访问
    - ipBlock:
        cidr: 10.0.0.0/8           # 允许 VPN 网段访问
    ports:
    - protocol: TCP
      port: 443
```

**排除特定 IP：**

```yaml
  - from:
    - ipBlock:
        cidr: 0.0.0.0/0             # 允许所有 IP
        except:                     # 排除以下网段
        - 10.0.0.0/8               # 排除内网
        - 192.168.0.0/16           # 排除私有网段
```

---

## 五、egress 规则（出站控制）

egress 规则控制的是：**被选中的 Pod 可以访问谁**。

这比 ingress 更重要也更难配置，因为**一旦限制了出站流量，连 DNS 解析都可能失败**。

### 基本概念

```
┌──────────────────────────────────────────────┐
│               egress（出站）                    │
│                                                │
│  源 Pod ────→ [NetworkPolicy] ────→ 目标       │
│              （过滤出去的流量）                   │
│                                                │
│  "我可以访问谁？通过哪个端口？"                  │
└──────────────────────────────────────────────┘
```

### 示例 1：限制 Pod 只能访问特定 Service

backend 只能访问数据库的 5432 端口：

```yaml
# egress-backend-only-db.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-only-db
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: postgresql       # 只能访问 PostgreSQL Pod
    ports:
    - protocol: TCP
      port: 5432                # 只能访问 5432 端口
```

### 示例 2：禁止所有出站流量

```yaml
# egress-deny-all.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: deny-all-egress
  namespace: production
spec:
  podSelector: {}              # 所有 Pod
  policyTypes:
  - Egress
  egress: []                   # 不允许任何出站
```

> ⚠️ **注意**：这个策略非常激进，加上之后 namespace 里的所有 Pod 都不能访问任何外部服务，包括 DNS。生产环境慎用！后面会讲怎么安全配置。

### 示例 3：允许出站到特定 namespace

frontend 只能访问 backend 所在的 namespace：

```yaml
# egress-allow-backend-ns.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: frontend-only-backend-ns
  namespace: frontend
spec:
  podSelector:
    matchLabels:
      app: frontend
  policyTypes:
  - Egress
  egress:
  - to:
    - namespaceSelector:       # 选择目标 namespace
        matchLabels:
          kubernetes.io/metadata.name: backend
    ports:
    - protocol: TCP
      port: 8080
```

### ⚠️ 关键：别忘了允许 DNS

这是 egress 策略**最常见的坑**。一旦你给 Pod 加了 egress NetworkPolicy，DNS 解析就会失败——因为 DNS 查询也是出站流量，需要访问 kube-dns Pod。

**必须添加 DNS 放行规则：**

```yaml
# egress-allow-dns.yaml（必须和其他 egress 规则一起使用）
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: production
spec:
  podSelector: {}              # 作用于所有 Pod
  policyTypes:
  - Egress
  egress:
  - to:
    - namespaceSelector:       # kube-dns 在 kube-system namespace
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    - podSelector:             # 选择 kube-dns Pod
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53                 # DNS UDP
    - protocol: TCP
      port: 53                 # DNS TCP（大响应时用）
```

**为什么 DNS 会失败？**

```
Pod 内应用执行: curl http://backend.production.svc.cluster.local

1. 应用向 DNS 发起查询 → UDP 53 端口
2. 但 egress NetworkPolicy 拒绝了所有出站
3. DNS 查询被丢弃 → 无法解析域名
4. curl 报错：Could not resolve host
```

> 💡 **最佳实践**：每次给 Pod 加 egress 策略，必须同时加 DNS 放行规则。建议把它做成一个通用的 NetworkPolicy 模板。

---

## 六、namespaceSelector 跨命名空间控制

在多 namespace 环境中，NetworkPolicy 可以跨 namespace 控制流量。

### namespace 标签

从 K8s 1.21 开始，namespace 会**自动**添加 `kubernetes.io/metadata.name` 标签。你可以直接用这个标签选择 namespace，不需要手动打标签：

```bash
# 查看 namespace 标签
kubectl get ns --show-labels

NAME              STATUS   AGE   LABELS
default           Active   30d   kubernetes.io/metadata.name=default
frontend          Active   10d   kubernetes.io/metadata.name=frontend
backend           Active   10d   kubernetes.io/metadata.name=backend
production        Active   5d    kubernetes.io/metadata.name=production
```

### 示例：只允许特定 namespace 的 Pod 访问

```yaml
# 只允许 monitoring namespace 的 Pod 访问 metrics
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: metrics-only-monitoring
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: metrics-server
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:        # 选择来源 namespace
        matchLabels:
          kubernetes.io/metadata.name: monitoring
    ports:
    - protocol: TCP
      port: 443
```

### namespaceSelector + podSelector 组合

**⚠️ 关键语法**：`namespaceSelector` 和 `podSelector` 在同一个 `from` 条目里是 **AND** 关系，在不同条目里是 **OR** 关系。

```yaml
ingress:
- from:
  # 规则 A（AND）：来自 backend namespace 且 label 为 app=api-client 的 Pod
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: backend
    podSelector:
      matchLabels:
        app: api-client

  # 规则 B（AND）：来自 monitoring namespace 且 label 为 app=prometheus 的 Pod
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: monitoring
    podSelector:
      matchLabels:
        app: prometheus
```

上面两条规则是 **OR 关系**（因为它们是数组中的两个元素），但每条规则内部的 namespaceSelector 和 podSelector 是 **AND 关系**（因为它们在同一个 YAML 对象里）。

**对比：如果写成这样，含义完全不同：**

```yaml
ingress:
- from:
  # 这是 OR 关系：来自 backend namespace 的所有 Pod，或者任何 namespace 中 app=api-client 的 Pod
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: backend
  - podSelector:
      matchLabels:
        app: api-client
```

> ⚠️ **缩进陷阱**：注意 `- namespaceSelector` 和 `- podSelector` 前面的 `-`。有 `-` 是数组中的两个元素（OR 关系），没有 `-` 是同一个对象的两个字段（AND 关系）。这个 YAML 缩进差异会导致完全不同的语义！

---

## 七、默认拒绝策略（生产环境最佳实践）

### 为什么需要默认拒绝

前面说过，NetworkPolicy 的默认行为是 **允许所有流量**。只有在创建了 NetworkPolicy 之后，策略选中的 Pod 才会受限。

生产环境的最佳实践是：**先拒绝所有，再逐步放行**。

### 标准的三步走

**第一步：默认拒绝所有入站和出站**

```yaml
# default-deny-all.yaml
# 对 namespace 下所有 Pod 拒绝所有入站和出站流量
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: production
spec:
  podSelector: {}            # 所有 Pod
  policyTypes:
  - Ingress
  - Egress
  ingress: []                # 拒绝所有入站
  egress: []                 # 拒绝所有出站
```

```bash
kubectl apply -f default-deny-all.yaml -n production

# 此时 production namespace 的所有 Pod：
# - 不能被任何 Pod 访问（入站全拒）
# - 不能访问任何 Pod（出站全拒）
# - 包括 DNS 也无法解析
```

**第二步：放行 DNS（必须）**

```yaml
# allow-dns-egress.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: production
spec:
  podSelector: {}
  policyTypes:
  - Egress
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    - podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

**第三步：逐步添加应用级别的策略**

```yaml
# allow-frontend-to-backend.yaml
# 允许 frontend 访问 backend
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend-to-backend
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: frontend
    ports:
    - protocol: TCP
      port: 8080

---
# allow-backend-to-database.yaml
# 允许 backend 访问 database
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-backend-to-database
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: database
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: backend
    ports:
    - protocol: TCP
      port: 5432
```

### 多策略叠加效果

NetworkPolicy 是**累加的（additive）**。多个策略选中同一个 Pod 时，效果取**并集**——只要任何一个策略允许，流量就放行：

```
Pod: app=backend（在 production namespace）

策略 1: default-deny-all      → 拒绝所有入站出站
策略 2: allow-dns-egress      → 允许出站 DNS（UDP/TCP 53）
策略 3: allow-frontend-to-backend → 允许 frontend 入站 8080

最终效果：
  ✅ frontend → backend:8080  （策略 3 允许）
  ✅ backend → DNS:53         （策略 2 允许）
  ❌ other → backend          （策略 1 拒绝，没有其他策略放行）
  ❌ backend → redis          （策略 1 拒绝，没有其他策略放行）
```

---

## 八、实战案例：前后端分离隔离

来看一个完整的生产级场景：**三个 namespace，严格的网络隔离**。

### 架构

```
┌─────────────────────────────────────────────────────────────┐
│                      K8s Cluster                             │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  frontend    │  │  backend     │  │  database    │     │
│  │  namespace   │  │  namespace   │  │  namespace   │     │
│  │              │  │              │  │              │     │
│  │  ┌────────┐  │  │  ┌────────┐  │  │  ┌────────┐  │     │
│  │  │nginx   │  │  │  │api-srv │  │  │  │postgres│  │     │
│  │  │:80     │──┼──┼─▶│        │──┼──┼─▶│        │  │     │
│  │  └────────┘  │  │  └────────┘  │  │  └────────┘  │     │
│  │              │  │              │  │  │:5432    │  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                              │
│  规则：                                                       │
│  ✅ frontend → backend:8080                                  │
│  ✅ backend → database:5432                                  │
│  ✅ 所有 Pod → DNS:53                                        │
│  ❌ frontend → database（禁止）                               │
│  ❌ database → 任何（禁止所有出站）                            │
│  ❌ 外部 → 任何 Pod（除非通过 Ingress Controller）             │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 完整 YAML

```yaml
#=============================================================================
# 完整的前后端分离网络隔离方案
# 文件：network-isolation-complete.yaml
#=============================================================================

# ---------------------------------------------------------------------------
# 第 0 步：确保 namespace 存在且有正确的标签
# ---------------------------------------------------------------------------
apiVersion: v1
kind: Namespace
metadata:
  name: frontend
  labels:
    app-tier: frontend
---
apiVersion: v1
kind: Namespace
metadata:
  name: backend
  labels:
    app-tier: backend
---
apiVersion: v1
kind: Namespace
metadata:
  name: database
  labels:
    app-tier: database
---
# ---------------------------------------------------------------------------
# 第 1 步：三个 namespace 都设置默认拒绝
# ---------------------------------------------------------------------------
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: frontend
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
  ingress: []
  egress: []
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: backend
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
  ingress: []
  egress: []
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: database
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
  ingress: []
  egress: []
---
# ---------------------------------------------------------------------------
# 第 2 步：三个 namespace 都放行 DNS
# ---------------------------------------------------------------------------
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: frontend
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    - podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - {protocol: UDP, port: 53}
    - {protocol: TCP, port: 53}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: backend
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    - podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - {protocol: UDP, port: 53}
    - {protocol: TCP, port: 53}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: database
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    - podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - {protocol: UDP, port: 53}
    - {protocol: TCP, port: 53}
---
# ---------------------------------------------------------------------------
# 第 3 步：允许 frontend → backend:8080
# ---------------------------------------------------------------------------
# 在 backend namespace：允许 frontend namespace 的 Pod 入站 8080
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend-ingress
  namespace: backend
spec:
  podSelector:
    matchLabels:
      app: api-server
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: frontend
    ports:
    - {protocol: TCP, port: 8080}
---
# 在 frontend namespace：允许 frontend Pod 出站到 backend namespace 的 8080
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend-to-backend
  namespace: frontend
spec:
  podSelector:
    matchLabels:
      app: nginx
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: backend
    ports:
    - {protocol: TCP, port: 8080}
---
# ---------------------------------------------------------------------------
# 第 4 步：允许 backend → database:5432
# ---------------------------------------------------------------------------
# 在 database namespace：允许 backend namespace 的 Pod 入站 5432
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-backend-ingress
  namespace: database
spec:
  podSelector:
    matchLabels:
      app: postgresql
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: backend
    ports:
    - {protocol: TCP, port: 5432}
---
# 在 backend namespace：允许 backend Pod 出站到 database namespace 的 5432
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-backend-to-database
  namespace: backend
spec:
  podSelector:
    matchLabels:
      app: api-server
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: database
    ports:
    - {protocol: TCP, port: 5432}
---
# ---------------------------------------------------------------------------
# 第 5 步（可选）：允许从 backend namespace 对 database 执行健康检查
# ---------------------------------------------------------------------------
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-health-check
  namespace: frontend
spec:
  podSelector:
    matchLabels:
      app: nginx
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - {protocol: TCP, port: 80}
```

### 为什么需要双向配置？

你可能注意到了，允许 frontend → backend 的流量，我同时在两个 namespace 创建了策略：

1. **backend namespace**：允许 frontend namespace 的 Pod 入站（ingress）
2. **frontend namespace**：允许 frontend Pod 出站到 backend（egress）

这是因为：**如果两个 namespace 都有默认拒绝策略，那么流量需要同时满足源 Pod 的 egress 和目标 Pod 的 ingress 才能通过。**

```
frontend Pod                    backend Pod
  │                                │
  │ ── 请求 ──────────────────────▶│
  │                                │
  ├─ frontend namespace           ├─ backend namespace
  │  default-deny-all（egress ❌）  │  default-deny-all（ingress ❌）
  │                                │
  │  需要 egress 放行规则           │  需要 ingress 放行规则
  │  allow-frontend-to-backend ✅  │  allow-frontend-ingress ✅
  └────────────────────────────────┘
  
  两个都放行 → 流量通过 ✅
```

如果只放行了 ingress 而没放行 egress（或反过来），流量仍然会被拒绝。

### 部署和验证

```bash
# 一次性部署所有策略
kubectl apply -f network-isolation-complete.yaml

# 查看每个 namespace 的 NetworkPolicy
kubectl get networkpolicy -n frontend
kubectl get networkpolicy -n backend
kubectl get networkpolicy -n database

# 验证：frontend 可以访问 backend
kubectl exec -n frontend deployment/nginx -- curl -s http://api-server.backend:8080

# 验证：frontend 不能访问 database（被拒绝）
kubectl exec -n frontend deployment/nginx -- curl -s --connect-timeout 2 http://postgresql.database:5432
# 超时 ✅（被 NetworkPolicy 拒绝）

# 验证：backend 可以访问 database
kubectl exec -n backend deployment/api-server -- curl -s http://postgresql.database:5432

# 验证：database 不能主动访问任何 Pod
kubectl exec -n database deployment/postgresql -- curl -s --connect-timeout 2 http://api-server.backend:8080
# 超时 ✅
```

---

## 九、NetworkPolicy 与 Ingress/Service 的区别

新手经常把这三个概念搞混，这里做一个清晰的对比。

### 三者各自负责什么

```
┌─────────────────────────────────────────────────────┐
│                    外部用户                           │
│                        │                             │
│                   ┌────▼────┐                        │
│                   │ Ingress │ ← 外部流量入口          │
│                   │（门卫）  │    HTTP/HTTPS 路由     │
│                   └────┬────┘                        │
│                        │                             │
│                   ┌────▼────┐                        │
│           ┌───────│ Service │←─ 服务发现+负载均衡     │
│           │       │（前台）  │    ClusterIP/NodePort  │
│           │       └────┬────┘                        │
│           │            │                             │
│    ┌──────▼──┐   ┌─────▼───┐   ┌──────────┐         │
│    │ Pod A   │   │ Pod B   │   │ Pod C    │         │
│    │ frontend│   │ backend │   │ database │         │
│    └─────────┘   └─────────┘   └──────────┘         │
│         │            │               │              │
│         │  NetworkPolicy 控制这一层的流量             │
│         │←── ── ── ──→│←── ── ── ──→│              │
│         │   （保安）    │               │             │
│    控制 Pod 之间的网络通信                           │
└─────────────────────────────────────────────────────┘
```

### 对比表

| 特性 | Service | Ingress | NetworkPolicy |
|------|---------|---------|---------------|
| **作用** | 服务发现 + 负载均衡 | HTTP/HTTPS 路由 | 网络流量控制 |
| **类比** | 前台总机 | 门卫 | 保安 |
| **OSI 层** | L3/L4 | L7 | L3/L4 |
| **解决的问题** | Pod IP 不固定，怎么访问 | 外部请求怎么路由到内部服务 | Pod 之间该不该通信 |
| **资源类型** | `v1/Service` | `networking.k8s.io/v1/Ingress` | `networking.k8s.io/v1/NetworkPolicy` |
| **默认行为** | 创建即生效 | 需要 Ingress Controller | 不创建=全通 |

**它们之间不冲突，而是互补的：**

1. **Ingress** 控制外部流量怎么进来（HTTP Host/path 路由）
2. **Service** 提供一个稳定的虚拟 IP 和域名（服务发现）
3. **NetworkPolicy** 控制 Pod 之间的网络流量（安全隔离）

一个外部请求的完整链路：

```
外部用户
  → DNS 解析到 LoadBalancer IP
    → Ingress Controller（Ingress 规则路由）
      → Service（负载均衡到 Pod）
        → NetworkPolicy 检查（是否允许？）
          → Pod 处理请求
```

### 常见误区

**误区 1："Service 已经做了端口映射，NetworkPolicy 可以不管端口"**

不行。NetworkPolicy 的端口检查是针对 **Pod 的实际端口**，不是 Service 的端口：

```yaml
# Service：暴露 80 端口，映射到 Pod 的 8080 端口
apiVersion: v1
kind: Service
metadata:
  name: backend
spec:
  selector:
    app: backend
  ports:
  - port: 80           # Service 端口
    targetPort: 8080   # Pod 端口（实际端口）
---
# NetworkPolicy：必须匹配 Pod 的实际端口（8080），不是 Service 端口（80）
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: frontend
    ports:
    - protocol: TCP
      port: 8080       # ← 这里写的是 Pod 端口，不是 Service 的 80！
```

**误区 2："Ingress 已经做了 HTTPS 终结，NetworkPolicy 可以不管 443"**

NetworkPolicy 工作在 L3/L4 层，它看不到 HTTPS 的内容。Ingress Controller 转发给 Pod 的流量可能是 HTTP（因为已经终结了 TLS），所以 NetworkPolicy 应该放行的是 Ingress Controller Pod → 后端 Pod 的 8080 端口（HTTP），而不是 443。

---

## 十、常见踩坑

### 坑 1：选择了不支持的 CNI

**症状：** 创建了 NetworkPolicy，但流量完全不受限制，任何 Pod 都能访问。

**原因：** 使用的 CNI 插件（最常见是 Flannel）不支持 NetworkPolicy。

**排查：**

```bash
# 检查 CNI 类型
kubectl get pods -n kube-system -o wide | grep -v Pause

# 如果只有 kube-flannel，没有 calico/cilium，那 NetworkPolicy 不会生效
```

**解决：**

- 方案 A：迁移到 Calico（生产推荐）
- 方案 B：安装 Calico 策略层，与 Flannel 共存（Canal 模式）
- 方案 C：如果用云托管 K8s，检查集群是否支持 NetworkPolicy

### 坑 2：忘了允许 DNS 出站

**症状：** 给 Pod 加了 egress 策略后，所有网络请求都失败，报 `Could not resolve host` 或 `connection refused`。

**原因：** DNS 查询（UDP/TCP 53）也是出站流量，被 egress 策略拦截了。

```bash
# 在 Pod 内测试
kubectl exec -it <pod-name> -- nslookup kubernetes.default
;; communications error to 10.96.0.10#53: timed out
;; ANSWER SECTION:（空的）
```

**解决：** 添加 DNS 放行规则（前面有多处示例）：

```yaml
egress:
- to:
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: kube-system
  - podSelector:
      matchLabels:
        k8s-app: kube-dns
  ports:
  - {protocol: UDP, port: 53}
  - {protocol: TCP, port: 53}
```

### 坑 3：把 NetworkPolicy 当黑名单用

**症状：** 想禁止 Pod A 访问 Pod B，写了一个策略，结果意外地限制了其他流量。

**原因：** NetworkPolicy 是 **白名单**，不是黑名单。一旦有策略选中了某个 Pod，**只有策略允许的流量才能通过**。你不能写一个"拒绝特定 Pod"的策略，只能写"只允许某些 Pod"的策略。

```yaml
# ❌ 这不是"拒绝 frontend 访问 backend"
# 这是"只允许 frontend 访问 backend"（拒绝了其他所有 Pod）
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-policy
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: frontend
```

**如果真需要"拒绝特定 Pod"的效果：**

- 方案 A：先写一个 "允许除 frontend 以外的所有 Pod" 的白名单（需要给其他 Pod 打标签）
- 方案 B：使用 Calico 的扩展网络策略（原生 NetworkPolicy 不支持 deny 规则，但 Calico 的 GlobalNetworkPolicy 支持）

### 坑 4：空选择器 = 全选

**症状：** 本意只想选几个 Pod，结果影响了整个 namespace。

**YAML 中的空选择器陷阱：**

```yaml
# 这两种写法等价：选择 namespace 下所有 Pod
podSelector: {}
# 和
podSelector:
  matchLabels: {}

# 这才是"不选任何 Pod"（在 from/to 里表示不限制来源/目标）
# 但在 spec.podSelector 里，空意味着所有 Pod
```

```yaml
# from 里的空 podSelector 也有特殊含义：
ingress:
- from:
  - podSelector: {}      # 允许同 namespace 下所有 Pod
  ports:
  - port: 80

# 对比：
ingress:
- from:
  - namespaceSelector: {}  # 允许所有 namespace 的所有 Pod（即任何 Pod）
  ports:
  - port: 80
```

**规则速查：**

| 写法 | 含义 |
|------|------|
| `podSelector: {}` | 选择 **所有 Pod** |
| `podSelector.matchLabels.app: xxx` | 选择 **特定 Pod** |
| `from: []` | **不允许**任何来源 |
| `from: [{}]` 或不写 from | **允许所有**来源（但仍受 policyTypes 约束） |

### 坑 5：删除 NetworkPolicy 后流量恢复

**症状：** 删除了某个 NetworkPolicy 后，之前被拒绝的流量突然恢复了。

**原因：** 这是 NetworkPolicy 的正常行为——**NetworkPolicy 是运行时策略，删除即失效**。与 PVC、PV 不同，NetworkPolicy 没有延迟删除或优雅终止的概念。

```bash
# 删除策略
kubectl delete networkpolicy default-deny-all -n production

# 瞬间，production namespace 的所有 Pod 恢复网络全通
# 没有 grace period，没有 warning
```

**风险场景：** 你通过 GitOps 管理 NetworkPolicy，如果有人不小心删了 Git 仓库里的策略文件，下次同步时策略被删除，网络安全瞬间归零。

**建议：**
- 用 GitOps 管理 NetworkPolicy，并设置 `prune: false` 避免意外删除
- 重要策略加 finalizer 防止误删
- 定期审计集群中的 NetworkPolicy

---

## 总结

NetworkPolicy 是 K8s 网络安全的基石，核心要点：

1. **默认全通是最大的安全风险**：K8s 集群创建后，任何 Pod 可以访问任何 Pod，必须用 NetworkPolicy 主动隔离
2. **NetworkPolicy 是白名单**：选中 Pod 后，只允许规则中明确放行的流量，其余全部拒绝
3. **需要 CNI 插件支持**：Flannel 不支持，Calico/Cilium 支持。创建策略前先确认 CNI 类型
4. **ingress 控制入站，egress 控制出站**：两个方向独立配置，可以只配一个或都配
5. **egress 策略一定要放行 DNS**：否则域名解析失败，所有网络请求都会超时
6. **namespaceSelector 跨命名空间**：可以精确控制不同 namespace 之间的流量，注意 AND/OR 的 YAML 缩进
7. **生产环境推荐默认拒绝**：先拒绝所有，再逐步放行。多个策略叠加是并集关系
8. **双向配置**：如果源和目标都有默认拒绝策略，需要同时配置源 Pod 的 egress 和目标 Pod 的 ingress

> 📌 **下一篇预告**：网络安全搞定了，但 Pod 本身的安全呢？容器以 root 跑合不合适？怎么限制容器的能力？SecurityContext 和 Pod Security Standards（PSA）让你的 Pod 不再裸奔。SecurityContext + PSA 实战，生产环境加固必知，下回见！

> 📢 「从零开始学 Kubernetes」系列持续更新中，关注不迷路！


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

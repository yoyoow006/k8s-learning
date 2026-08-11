# Service 深入：ClusterIP/NodePort/LoadBalancer

> 前情回顾：上一篇我们聊了 **ConfigMap 与 Secret**——Kubernetes 配置管理的双剑客。ConfigMap 存储非敏感配置，Secret 存储敏感信息，它们通过环境变量或 Volume 挂载的方式注入 Pod，实现了配置与代码的分离。我们深入学习了它们的创建方式、使用场景、热更新机制以及生产环境的最佳实践。

今天，我们要聊一个更核心的话题——**Service**。

前面我们学了很多控制器的知识：Deployment、StatefulSet、DaemonSet……它们管理着 Pod 的生命周期。但有一个关键问题还没解决：**Pod 的 IP 地址是不稳定的**。

Pod 可能因为节点故障、资源不足、版本更新等各种原因被销毁重建，每次重建都会分配一个新的 IP 地址。那么问题来了：
- 前端应用怎么找到后端 API？
- 数据库客户端怎么连接数据库 Pod？
- 微服务之间怎么互相调用？

如果每次都要去查 Pod 的当前 IP，那系统就没法正常运行了。

这就引出了 Kubernetes 网络的核心组件——**Service**。

---

## 为什么要学 Service？

想象一下，你在一家大公司工作。

你的工位就是 **Pod**——领导随时可能给你换个座位（重新调度到其他节点），工位号（IP 地址）就变了。客户想找你办事怎么办？总不能每次都问前台「小王现在坐哪里？」

- **Service 就是公司的前台**——不管你换到哪个工位，客户只要说「找小王」，前台自动帮你转接到当前的工位
- **ClusterIP** 就是公司的内部分机号，只有公司内部能打
- **NodePort** 就是把分机转到公司总机的一个公开端口，外部可以拨打
- **LoadBalancer** 就是直接给你配一个独立专线号码，专业且稳定

这就是 K8s Service 的核心哲学：**为动态变化的 Pod 提供一个稳定的访问入口**。

### Service 解决的核心问题

Service 解决了 Kubernetes 集群中服务发现的三个核心问题：

**问题一：Pod IP 动态变化**

```text
时间线：
T0：Pod-A 运行在 Node-1，IP = 10.244.1.5
T1：Node-1 故障，Pod-A 重新调度到 Node-2
T2：Pod-A 重建，新 IP = 10.244.2.8
```

如果没有 Service，所有依赖 Pod-A 的服务都需要不断更新目标地址。有了 Service，它们只需要访问 `my-service:8080`，Service 会自动把流量转发到当前存活的 Pod。

**问题二：多 Pod 负载均衡**

一个 Deployment 通常有多个副本，流量需要均匀分发到所有健康的 Pod。Service 的负载均衡功能自动处理这件事。

**问题三：服务抽象**

调用者不需要知道后端有多少个 Pod、每个 Pod 的 IP 是什么、Pod 什么时候会重建。Service 提供了一个稳定的抽象层，前后端解耦。

---

# Block 1：Service 的核心概念

## 1.1 Service 是什么？

Service 是 Kubernetes 中用于**定义一组 Pod 的访问策略**的 API 对象。

它的核心特征：

| 特征 | 说明 |
|------|------|
| **稳定 IP** | Service 创建后分配一个虚拟 IP（VIP），在 Service 存活期间不变 |
| **标签选择器** | 通过 Label Selector 匹配一组 Pod |
| **负载均衡** | 自动将流量分发到匹配的所有 Pod |
| **服务发现** | 集成 CoreDNS，自动注册 DNS 记录 |
| **命名空间级别** | 只在同一 namespace 内被访问（除非跨 ns 访问） |
| **四种类型** | ClusterIP / NodePort / LoadBalancer / ExternalName |

> 💡 **一句话理解**：Service 是 K8s 的「服务目录」——按名字找到一组 Pod，VIP 和负载均衡都是免费送的。

## 1.2 Service 的工作原理

Service 的核心是**标签选择器（Label Selector）**机制。通过定义 selector，Service 能够动态发现匹配的 Pod。

### 匹配流程

```text
1. Service 定义 selector: {app: web, version: v2}

2. K8s Controller 遍历所有 Pod，找 labels 完全匹配的：
   - Pod-A: {app: web, version: v2} ✅ 匹配
   - Pod-B: {app: web, version: v1} ❌ 不匹配
   - Pod-C: {app: api, version: v2} ❌ 不匹配

3. 匹配的 Pod IP 写入 Service 的 Endpoints 列表：
   Endpoints: [10.244.1.5:80, 10.244.2.8:80, 10.244.3.2:80]

4. kube-proxy 在每个节点上配置转发规则，将访问 Service VIP 的流量
   转发到 Endpoints 中的某个 Pod IP（负载均衡）
```

### 查看 Endpoints

Endpoints 是 Service 的一个重要子资源，记录了当前匹配的所有 Pod 地址：

```bash
kubectl get endpoints web-svc
# NAME      ENDPOINTS                              AGE
# web-svc   10.244.1.5:80,10.244.2.8:80,10.244.3.2:80   5m
```

```yaml
apiVersion: v1
kind: Endpoints
metadata:
  name: web-svc    # 与 Service 同名
subsets:
- addresses:
  - ip: 10.244.1.5
    targetRef:
      kind: Pod
      name: web-pod-1
  - ip: 10.244.2.8
    targetRef:
      kind: Pod
      name: web-pod-2
  ports:
  - port: 80
    protocol: TCP
```

> 💡 **重要概念**：Service 本身不做负载均衡的「智能决策」——它只是维护一个 Pod IP 列表（Endpoints），配合 kube-proxy（iptables/IPVS）在节点上做实际转发。

## 1.3 不带 Selector 的 Service

Service 可以不指定 selector，这种情况下不会自动创建 Endpoints，需要手动管理：

```yaml
apiVersion: v1
kind: Service
metadata:
  name: external-db
spec:
  ports:
  - port: 3306
    targetPort: 3306
# 没有 selector！
---
# 手动创建 Endpoints
apiVersion: v1
kind: Endpoints
metadata:
  name: external-db  # 与 Service 同名
subsets:
- addresses:
  - ip: 192.168.1.100  # 外部数据库的 IP
  ports:
  - port: 3306
```

**使用场景**：
- 访问集群外部的服务（如传统数据库）
- 迁移期间，一个服务的部分 Pod 在集群外
- 跨集群服务访问

> ⚠️ 现在这种场景更推荐使用 **ExternalName Service**，后面会讲到。

---

# Block 2：ClusterIP——内部通信之王

## 2.1 ClusterIP 是什么？

ClusterIP 是 Service 的**默认类型**，分配一个集群内部的虚拟 IP（VIP），只有集群内部的 Pod 可以访问。

| 特征 | 说明 |
|------|------|
| **IP 范围** | 通常从 10.96.0.0/12 或 10.0.0.0/24（通过 kube-apiserver --service-cluster-ip-range 配置） |
| **访问范围** | 仅集群内部 |
| **DNS 格式** | `<service-name>.<namespace>.svc.cluster.local` |
| **负载均衡** | kube-proxy 实现的iptables/IPVS 规则 |
| **性能** | 最高（无需经过 NAT） |

## 2.2 创建 ClusterIP Service

### 方式一：自动生成 ClusterIP

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-service
spec:
  type: ClusterIP          # 可以省略，默认就是 ClusterIP
  selector:
    app: web               # 选择标签为 app=web 的 Pod
  ports:
  - name: http
    port: 80               # Service 端口
    targetPort: 8080       # Pod 容器端口
    protocol: TCP
```

```bash
kubectl apply -f service.yaml
kubectl get svc web-service
# NAME          TYPE        CLUSTER-IP     PORT(S)   AGE
# web-service   ClusterIP   10.96.45.120   80/TCP    5m
```

### 方式二：指定 ClusterIP

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-service
spec:
  clusterIP: 10.96.100.100  # 指定一个固定的 IP
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
```

### 方式三：Headless Service（clusterIP: None）

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-headless
spec:
  clusterIP: None           # 不分配 VIP
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
```

> 💡 **Headless Service 的特殊性**：DNS 直接返回所有 Pod 的 IP，而不是单个 ClusterIP。适用于 StatefulSet、需要自己控制负载均衡的场景。

## 2.3 多端口 Service

一个 Service 可以暴露多个端口：

```yaml
apiVersion: v1
kind: Service
metadata:
  name: multi-port-service
spec:
  selector:
    app: web
  ports:
  - name: http
    port: 80
    targetPort: 8080
  - name: https
    port: 443
    targetPort: 8443
  - name: metrics
    port: 9090
    targetPort: 9090
```

访问时：
```bash
curl http://multi-port-service:80      # → Pod 的 8080
curl https://multi-port-service:443    # → Pod 的 8443
curl http://multi-port-service:9090    # → Pod 的 9090
```

## 2.4 targetPort 的灵活写法

`targetPort` 可以是一个名字（如果 Pod 定义了容器端口名）：

```yaml
# Deployment 中定义容器端口名
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  template:
    spec:
      containers:
      - name: web
        image: nginx:1.25
        ports:
        - name: http-port    # 定义端口名
          containerPort: 8080
          protocol: TCP
---
# Service 中引用端口名
apiVersion: v1
kind: Service
metadata:
  name: web-service
spec:
  selector:
    app: web
  ports:
  - port: 80
    targetPort: http-port   # 用名字而不是数字
```

这样做的好处：**容器端口变化时，只需要改 Deployment，Service 不用动**。

## 2.5 在 Pod 中访问 ClusterIP Service

### 方式一：环境变量

Pod 启动时，K8s 会自动注入同 Namespace 的 Service 环境变量：

```bash
kubectl exec mypod -- env | grep WEB_SERVICE
# WEB_SERVICE_SERVICE_HOST=10.96.45.120
# WEB_SERVICE_SERVICE_PORT=80
# WEB_SERVICE_PORT=tcp://10.96.45.120:80
# WEB_SERVICE_PORT_80_TCP=tcp://10.96.45.120:80
# WEB_SERVICE_PORT_80_TCP_PROTO=TCP
# WEB_SERVICE_PORT_80_TCP_PORT=80
# WEB_SERVICE_PORT_80_TCP_ADDR=10.96.45.120
```

**局限性**：Pod 必须在 Service 之后创建，否则拿不到环境变量。

### 方式二：DNS（推荐）

```bash
# 完整 FQDN
curl http://web-service.default.svc.cluster.local:80

# 同 Namespace 简写
curl http://web-service

# 跨 Namespace
curl http://web-service.database
```

---

# Block 3：NodePort——简单粗暴的外部访问

## 3.1 NodePort 是什么？

NodePort 在每个 Node 上开放一个端口（默认范围 30000-32767），外部可以通过 `任意NodeIP:NodePort` 访问 Service。

| 特征 | 说明 |
|------|------|
| **端口范围** | 默认 30000-32767（可配置） |
| **访问方式** | `任意NodeIP:NodePort` |
| **自动创建 ClusterIP** | NodePort 会自动创建一个 ClusterIP |
| **流量路径** | 外部请求 → NodePort → ClusterIP → Pod |
| **适用场景** | 开发测试、简单的外部访问 |

## 3.2 创建 NodePort Service

### 自动分配 NodePort

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-nodeport
spec:
  type: NodePort
  selector:
    app: web
  ports:
  - port: 80           # ClusterIP 端口
    targetPort: 8080   # Pod 端口
    # nodePort 不指定，K8s 自动分配
```

```bash
kubectl get svc web-nodeport
# NAME            TYPE       CLUSTER-IP     PORT(S)        AGE
# web-nodeport    NodePort   10.96.100.50   80:31234/TCP   5m
#                                         ↑     ↑
#                                   ClusterIP NodePort
```

### 指定 NodePort

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-nodeport
spec:
  type: NodePort
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
    nodePort: 30080     # 指定 NodePort（必须在 30000-32767 范围内）
    protocol: TCP
```

> ⚠️ 指定 NodePort 有风险：如果端口已被占用，Service 创建会失败。生产环境建议自动分配。

## 3.3 访问 NodePort Service

```bash
# 假设集群有 3 个节点
# Node-1: 192.168.1.10
# Node-2: 192.168.1.11
# Node-3: 192.168.1.12
# Service NodePort: 30080

# 以下访问方式都有效（流量会自动转发到有 Pod 的节点）
curl http://192.168.1.10:30080
curl http://192.168.1.11:30080
curl http://192.168.1.12:30080
```

**流量路径**：

```text
外部请求 (192.168.1.10:30080)
    ↓
Node-1 的 kube-proxy iptables/IPVS 规则
    ↓
转发到 ClusterIP (10.96.100.50:80)
    ↓
负载均衡到某个 Pod (10.244.1.5:8080)
```

## 3.4 修改 NodePort 端口范围

如果默认的 30000-32767 不满足需求，可以修改 kube-apiserver 和 kube-proxy 的配置：

```bash
# 修改 kube-apiserver 启动参数
--service-node-port-range=20000-40000

# 修改 kube-proxy 配置
kubectl edit configmap kube-proxy -n kube-system
# 找到 nodePortRange，改为 20000-40000

# 重启 kube-proxy
kubectl rollout restart daemonset kube-proxy -n kube-system
```

## 3.5 NodePort 的优缺点

**优点**：
- 配置简单，一条 YAML 搞定
- 无需云厂商支持，裸金属/自建集群都能用
- 适合开发测试环境

**缺点**：
- 端口范围有限，大量服务会不够用
- 暴露节点 IP 有安全风险
- 需要记住端口号，用户体验差
- 不支持域名和路径路由
- 生产环境不推荐

> 💡 **生产环境的推荐**：使用 LoadBalancer 或 Ingress，不要在生产环境大量使用 NodePort。

---

# Block 4：LoadBalancer——生产标准方案

## 4.1 LoadBalancer 是什么？

LoadBalancer 类型的 Service 会自动创建一个**云厂商的负载均衡器**（如 AWS ELB、GCP LB、Azure LB），分配一个公网 IP，将外部流量转发到 Service。

| 特征 | 说明 |
|------|------|
| **外部 IP** | 分配一个公网可访问的 IP |
| **自动创建 NodePort** | LoadBalancer 会自动创建一个 NodePort 作为后端 |
| **云厂商限定** | 需要云厂商支持，自建集群需要 MetalLB |
| **健康检查** | 云 LB 会自动配置健康检查，只转发到健康节点 |
| **适用场景** | 生产环境对外暴露服务 |

## 4.2 创建 LoadBalancer Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-lb
  annotations:
    # 云厂商特定注解（AWS 示例）
    service.beta.kubernetes.io/aws-load-balancer-type: "nlb"
spec:
  type: LoadBalancer
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
```

```bash
kubectl get svc web-lb
# NAME      TYPE           EXTERNAL-IP      PORT(S)        AGE
# web-lb    LoadBalancer   52.1.2.3        80:31234/TCP   2m
#                                         ↑           ↑
#                                       公网IP    自动创建的NodePort
```

## 4.3 云厂商的注解配置

不同云厂商有各自的注解来配置 LB：

### AWS ELB

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-lb
  annotations:
    # 使用网络负载均衡器（Network Load Balancer）
    service.beta.kubernetes.io/aws-load-balancer-type: nlb
    # 跨可用区
    service.beta.kubernetes.io/aws-load-balancer-cross-zone-load-balancing-enabled: "true"
    # 内部负载均衡器（VPC 内访问）
    service.beta.kubernetes.io/aws-load-balancer-scheme: "internal"
    # SSL 证书 ARN
    service.beta.kubernetes.io/aws-load-balancer-ssl-cert: "arn:aws:acm:..."
spec:
  type: LoadBalancer
  selector:
    app: web
  ports:
  - port: 443
    targetPort: 8443
```

### GCP

```yaml
metadata:
  annotations:
    # 指定网络层级
    networking.gke.io/network-tier: "Premium"
    # 指定负载均衡器类型
    networking.gke.io/load-balancer-type: "Internal"
```

### Azure

```yaml
metadata:
  annotations:
    # 指定负载均衡器 SKU
    service.beta.kubernetes.io/azure-load-balancer-internal: "true"
```

## 4.4 自建集群的解决方案：MetalLB

裸金属或自建 K8s 集群没有云厂商的 LB 支持，这时可以用 **MetalLB**：

### 安装 MetalLB

```bash
# 通过 manifest 安装
kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/main/config/manifests/metallb-native.yaml

# 或者用 Helm
helm repo add metallb https://metallb.github.io/metallb
helm install metallb metallb/metallb -n metallb-system --create-namespace
```

### 配置 IP 地址池

```yaml
apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata:
  name: default-pool
  namespace: metallb-system
spec:
  addresses:
  - 192.168.1.200-192.168.1.250   # 可用 IP 范围
---
apiVersion: metallb.io/v1beta1
kind: L2Advertisement
metadata:
  name: default
  namespace: metallb-system
spec:
  ipAddressPools:
  - default-pool
```

### 使用 MetalLB

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-lb
spec:
  type: LoadBalancer
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
```

```bash
kubectl get svc web-lb
# NAME      TYPE           EXTERNAL-IP      PORT(S)        AGE
# web-lb    LoadBalancer   192.168.1.200    80:31234/TCP   2m
#                                         ↑
#                                    MetalLB 分配的 IP
```

## 4.5 LoadBalancer 的优缺点

**优点**：
- 分配公网 IP，真正的外部访问
- 云厂商提供的专业负载均衡能力
- 自动健康检查
- 生产环境标准方案

**缺点**：
- 每个服务一个 LoadBalancer，成本高
- 云厂商限定，自建集群需要额外方案
- 不支持域名路由和路径匹配
- 大量服务时管理复杂

> 💡 **最佳实践**：LoadBalancer + Ingress 组合——一个 LoadBalancer 对接 Ingress Controller，Ingress 处理域名和路径路由，后端服务用 ClusterIP。

---

# Block 5：ExternalName——优雅的外部别名

## 5.1 ExternalName 是什么？

ExternalName 是一种特殊的 Service，它不代理流量，而是返回一个 **CNAME DNS 记录**，指向外部服务的域名。

| 特征 | 说明 |
|------|------|
| **不分配 IP** | 没有 ClusterIP |
| **DNS CNAME** | 返回一个 CNAME 记录 |
| **不代理流量** | 不拦截流量，直接 DNS 转发 |
| **适用场景** | 访问集群外部的服务 |

## 5.2 创建 ExternalName Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: external-db
spec:
  type: ExternalName
  externalName: db.prod.example.com
```

```bash
# 集群内 Pod 可以这样访问
curl mysql://external-db:3306

# DNS 解析结果
kubectl run dig --image=nicolaka/netshoot --rm -it -- dig external-db.default.svc.cluster.local
# ANSWER SECTION:
# external-db.default.svc.cluster.local. 5 IN CNAME db.prod.example.com.
# db.prod.example.com.       300 IN A 192.168.1.100
```

## 5.3 ExternalName vs 不带 Selector 的 Service

两种方式都可以访问外部服务，但机制不同：

| 维度 | ExternalName | 不带 Selector 的 Service |
|------|-------------|------------------------|
| **工作层级** | DNS 层 | IP 层 |
| **返回结果** | CNAME 域名 | Service ClusterIP |
| **流量路径** | 直连外部服务 | 通过 Service 转发 |
| **端口能力** | 需要外部服务固定端口 | 可以映射端口 |
| **适用场景** | 外部服务有稳定域名 | 外部服务只有 IP |

### 使用示例对比

**ExternalName**：
```yaml
apiVersion: v1
kind: Service
metadata:
  name: s3-external
spec:
  type: ExternalName
  externalName: mybucket.s3.amazonaws.com
```
- 集群内访问 `s3-external` → DNS 解析到 `mybucket.s3.amazonaws.com`
- 流量直连 S3

**不带 Selector 的 Service**：
```yaml
apiVersion: v1
kind: Service
metadata:
  name: s3-service
spec:
  ports:
  - port: 443
    targetPort: 443
---
apiVersion: v1
kind: Endpoints
metadata:
  name: s3-service
subsets:
- addresses:
  - ip: 54.231.192.0    # S3 的某个 IP
  ports:
  - port: 443
```
- 集群内访问 `s3-service` → 转发到 Service IP → 再转发到 S3 IP

> 💡 **推荐**：优先使用 ExternalName，更简单且不经过 Service 代理层。

---

# Block 6：kube-proxy 三种代理模式

## 6.1 kube-proxy 是什么？

Service 定义了「要暴露哪些 Pod」，但实际的网络转发规则是由 **kube-proxy** 实现的。

kube-proxy 是部署在每个节点上的守护进程，它监听 Service 和 Endpoints 的变化，并在节点上配置相应的转发规则。

```text
Service 变化 → API Server
                    ↓
            kube-proxy 监听到变化
                    ↓
        更新节点上的转发规则
        （iptables / IPVS / userspace）
                    ↓
                流量转发生效
```

## 6.2 三种代理模式对比

| 模式 | 性能 | 适用规模 | 复杂度 | 特点 |
|------|------|---------|--------|------|
| **iptables**（默认） | 中 | 中小规模（< 1000 Service） | 低 | 规则多时性能下降，O(n) |
| **IPVS** | 高 | 大规模（1000+ Service） | 中 | 哈希表 O(1)，支持多种调度算法 |
| **userspace** | 低 | 调试 | 低 | 已过时，不推荐生产 |

## 6.3 userspace 模式（已过时）

最早的 kube-proxy 模式，流量在用户空间处理：

```text
请求 → iptables → 用户空间 kube-proxy → 转发到 Pod
```

**缺点**：
- 流量多次在内核和用户空间切换，性能差
- kube-proxy 进程挂了，转发就失败了

> ⚠️ **已废弃**：K8s 1.14+ 默认禁用，不要使用。

## 6.4 iptables 模式（默认）

iptables 是 K8s 的默认模式，转发规则在内核空间处理：

```text
请求 → iptables 规则（内核空间） → 转发到 Pod
```

**工作原理**：

kube-proxy 为每个 Service 创建一系列 iptables 规则：

```bash
# 查看 iptables 规则（简化版）
iptables -t nat -L KUBE-SERVICES
# Chain KUBE-SERVICES (2 references)
# target                     prot opt source               destination
# KUBE-SVC-ERIFXISQEP7F7HFZ  tcp  --  anywhere             10.96.100.50        /* default/web-service */ tcp dpt:http
#
# Chain KUBE-SVC-ERIFXISQEP7F7HFZ (1 references)
# target                     prot opt source               destination
# KUBE-SEP-WT2LC7PH4QHRPL7F  all  --  anywhere             anywhere             statistic mode random probability 0.33332999982
# KUBE-SEP-JE3E6U5JSH7EFXLW  all  --  anywhere             anywhere             statistic mode random probability 0.50000000000
# KUBE-SEP-Q4QY4L2HKP2F7NF7  all  --  anywhere             anywhere
#
# Chain KUBE-SEP-WT2LC7PH4QHRPL7F (1 references)
# target                     prot opt source               destination
# DNAT                       tcp  --  anywhere             anywhere             tcp to:10.244.1.5:8080
```

**流量路径**：

```text
Client Pod (10.244.0.5) → 目标 IP 10.96.100.50:80
    ↓
匹配 iptables 规则 KUBE-SVC-ERIFXISQEP7F7HFZ
    ↓
随机匹配一个 Pod 规则（KUBE-SEP-*）
    ↓
DNAT 到实际 Pod IP:Port（如 10.244.1.5:8080）
    ↓
路由到目标 Pod
```

**性能问题**：

iptables 是**线性匹配**的规则链。当 Service 数量多时（如 1000+），iptables 规则会变得很长，每个包都要遍历规则链，性能急剧下降。

> 💡 **经验值**：Service 数量 < 1000 时，iptables 性能可接受。超过 1000 时，强烈建议切换到 IPVS。

## 6.5 IPVS 模式（大规模生产推荐）

IPVS（IP Virtual Server）是 Linux 内核的负载均衡模块，基于**哈希表**实现，规则查找是 O(1)。

### IPVS vs iptables 性能对比

| 指标 | iptables | IPVS |
|------|----------|------|
| **规则查找复杂度** | O(n) | O(1) |
| **1000 Service 性能** | 明显下降 | 几乎无影响 |
| **10000 Service 性能** | 不可用 | 仍然稳定 |
| **调度算法** | 随机 | rr/wrr/lc/dh/shed 等 |

### 切换到 IPVS

```bash
# 1. 检查当前模式
kubectl get configmap kube-proxy -n kube-system -o yaml | grep mode
# mode: ""   # 空值表示 iptables

# 2. 修改为 ipvs
kubectl edit configmap kube-proxy -n kube-system
# 找到这行：
#   mode: ""
# 改为：
#   mode: "ipvs"

# 3. 重启 kube-proxy DaemonSet
kubectl rollout restart daemonset kube-proxy -n kube-system

# 4. 验证
kubectl get pods -n kube-system -l k8s-app=kube-proxy
# 查看 kube-proxy 日志，应该能看到 "Using ipvs Proxier"
kubectl logs -n kube-system <kube-proxy-pod>
```

### IPVS 的调度算法

IPVS 支持多种负载均衡算法：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: kube-proxy
  namespace: kube-system
data:
  mode: "ipvs"
  ipvs:
    # 调度算法（默认是 rr）
    # rr: Round Robin（轮询）
    # wrr: Weighted Round Robin（加权轮询）
    # lc: Least Connection（最少连接）
    # dh: Destination Hashing（目标哈希）
    # sh: Source Hashing（源哈希）
    scheduler: lc
    # 严格模式（仅当所有 Pod 都健康时才转发）
    strictARP: true
```

| 算法 | 说明 | 适用场景 |
|------|------|---------|
| **rr** | 轮询 | 通用 |
| **wrr** | 加权轮询 | Pod 性能不均 |
| **lc** | 最少连接 | 长连接服务 |
| **dh** | 目标哈希 | 需要会话保持 |
| **sh** | 源哈希 | 客户端粘性 |

> 💡 **最佳实践**：Service 超过 1000 个时必须用 IPVS。即使没到 1000，也可以提前用 IPVS，为未来扩展做准备。

---

# Block 7：Service 发现机制

## 7.1 环境变量方式

### 工作原理

Pod 启动时，kubelet 会自动注入同 Namespace 中所有 Service 的环境变量：

```bash
kubectl exec mypod -- env | grep SERVICE
# WEB_SERVICE_SERVICE_HOST=10.96.45.120
# WEB_SERVICE_SERVICE_PORT=80
# WEB_SERVICE_PORT=tcp://10.96.45.120:80
# WEB_SERVICE_PORT_80_TCP_PROTO=TCP
# WEB_SERVICE_PORT_80_TCP_PORT=80
# WEB_SERVICE_PORT_80_TCP_ADDR=10.96.45.120
```

### 命名规则

```text
<SERVICE-NAME>_SERVICE_HOST=<ClusterIP>
<SERVICE-NAME>_SERVICE_PORT=<Port>
<SERVICE-NAME>_PORT=tcp://<ClusterIP>:<Port>
<SERVICE-NAME>_PORT_<PortNumber>_TCP_PROTO=TCP
<SERVICE-NAME>_PORT_<PortNumber>_TCP_PORT=<Port>
<SERVICE-NAME>_PORT_<PortNumber>_TCP_ADDR=<ClusterIP>
```

### 使用示例

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app-pod
spec:
  containers:
  - name: app
    image: my-app:v1
    # 无需配置 env，自动注入！
    command: ["./app"]
```

容器内的 `./app` 可以直接读取 `WEB_SERVICE_SERVICE_HOST` 和 `WEB_SERVICE_SERVICE_PORT` 环境变量。

### 局限性

**限制一：启动顺序依赖**

```text
正确顺序：
1. 创建 Service (web-service)
2. 创建 Pod (app-pod) ← 此时注入环境变量

错误顺序：
1. 创建 Pod (app-pod) ← 此时没有 Service，无环境变量
2. 创建 Service (web-service) ← 已经太晚，Pod 不会重试注入
```

**限制二：仅同 Namespace**

只有同 Namespace 的 Service 会被注入环境变量。

**限制三：动态更新问题**

Service 变化后，已运行的 Pod 环境变量不会更新。

> 💡 **结论**：环境变量适合简单的静态配置，生产环境推荐用 DNS。

## 7.2 DNS 方式（推荐）

### CoreDNS 架构

Kubernetes 集群默认部署 CoreDNS 作为 DNS 服务：

```text
┌──────────────────────────────────────────────────┐
│              CoreDNS Deployment                  │
│                                                   │
│  ┌─────────────────────────────────────────┐   │
│  │   CoreDNS Container                     │   │
│  │                                         │   │
│  │   监听：UDP/TCP 53                      │   │
│  │   域名：cluster.local                  │   │
│  │                                         │   │
│  │   DNS 记录来源：                        │   │
│  │   - Service                             │   │
│  │   - Pod（可选）                          │   │
│  │   - Endpoint（可选）                     │   │
│  └─────────────────────────────────────────┘   │
│                                                   │
│  Pod: coredns-xxx-xxxx                           │
└──────────────────────────────────────────────────┘
                        ↑
                        │ DNS 查询
                        │
┌───────────────────────┴─────────────────────────┐
│              你的应用 Pod                         │
│                                                   │
│  /etc/resolv.conf:                               │
│    nameserver 10.96.0.10  ← CoreDNS Service IP   │
│    search default.svc.cluster.local svc.cluster.local cluster.local
│    options ndots:5                                │
└───────────────────────────────────────────────────┘
```

### DNS 记录格式

**Service DNS 记录**：

```text
# 完整 FQDN
<service-name>.<namespace>.svc.cluster.local

# 示例
web-service.default.svc.cluster.local
api-service.production.svc.cluster.local
```

**Headless Service DNS 记录**：

```text
# 返回所有 Pod 的 A 记录
<pod-name>.<service-name>.<namespace>.svc.cluster.local

# 示例
web-0.web.default.svc.cluster.local  → 10.244.1.5
web-1.web.default.svc.cluster.local  → 10.244.2.8
web-2.web.default.svc.cluster.local  → 10.244.3.2
```

### Pod DNS 配置

每个 Pod 的 `/etc/resolv.conf` 指向 CoreDNS：

```bash
kubectl exec mypod -- cat /etc/resolv.conf
# nameserver 10.96.0.10
# search default.svc.cluster.local svc.cluster.local cluster.local
# options ndots:5
```

**`ndots:5` 的含义**：如果域名中点数 < 5，自动添加 `search` 后缀。

```bash
# 查询 "web-service"（0 个点）
# 自动尝试：
# 1. web-service.default.svc.cluster.local ✅ 找到
# 2. web-service.svc.cluster.local
# 3. web-service.cluster.local
# 4. web-service.（外部查询）

# 查询 "web-service.database.svc.cluster.local"（6 个点，≥5）
# 直接查询，不加后缀
```

### 使用示例

```bash
# 同 Namespace，简写
kubectl exec mypod -- curl http://web-service

# 跨 Namespace
kubectl exec mypod -- curl http://web-service.database

# 完整 FQDN（万能写法）
kubectl exec mypod -- curl http://web-service.database.svc.cluster.local
```

### CoreDNS 自定义配置

可以通过 ConfigMap 修改 CoreDNS 行为：

```bash
kubectl edit configmap coredns -n kube-system
```

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: coredns
  namespace: kube-system
data:
  Corefile: |
    .:53 {
        errors
        health {
           lameduck 5s
        }
        ready
        kubernetes cluster.local in-addr.arpa ip6.arpa {
           pods insecure
           fallthrough in-addr.arpa ip6.arpa
        }
        prometheus :9153
        forward . /etc/resolv.conf {
           except cluster.local
        }
        cache 30
        loop
        reload
        loadbalance
    }
```

**常用插件**：
- `cache`：DNS 缓存时长（默认 30 秒）
- `loadbalance`：DNS 轮询（返回多个 A 记录时随机打乱顺序）
- `rewrite`：域名重写
- `hosts`：自定义 hosts 记录

> 💡 **最佳实践**：生产环境始终使用 DNS 进行服务发现。环境变量只适合非常简单的场景。

---

# Block 8：Headless Service——不需要负载均衡

## 8.1 Headless Service 是什么？

Headless Service 是一种特殊的 ClusterIP Service，它的 `clusterIP` 字段设置为 `None`，表示**不分配虚拟 IP**。

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-headless
spec:
  clusterIP: None           # 关键！不分配 VIP
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 8080
```

## 8.2 Headless Service 的 DNS 行为

普通 Service vs Headless Service 的 DNS 对比：

```bash
# 普通 Service 的 DNS 解析
kubectl run dig --image=nicolaka/netshoot --rm -it -- dig web-service.default.svc.cluster.local
# ANSWER SECTION:
# web-service.default.svc.cluster.local. 5 IN A 10.96.45.120
#                                            ↑
#                                      返回单个 ClusterIP

# Headless Service 的 DNS 解析
kubectl run dig --image=nicolaka/netshoot --rm -it -- dig web-headless.default.svc.cluster.local
# ANSWER SECTION:
# web-headless.default.svc.cluster.local. 5 IN A 10.244.1.5
# web-headless.default.svc.cluster.local. 5 IN A 10.244.2.8
# web-headless.default.svc.cluster.local. 5 IN A 10.244.3.2
#                                            ↑
#                                    返回所有 Pod IP
```

## 8.3 Headless Service 的使用场景

### 场景一：StatefulSet 必配

StatefulSet 的每个 Pod 需要一个稳定的网络标识：

```yaml
apiVersion: v1
kind: Service
metadata:
  name: mysql
spec:
  clusterIP: None
  selector:
    app: mysql
  ports:
  - port: 3306
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
spec:
  serviceName: mysql    # 必须指定 Headless Service
  replicas: 3
  template:
    metadata:
      labels:
        app: mysql
```

```bash
# 每个 Pod 有独立的 DNS 记录
mysql-0.mysql.default.svc.cluster.local
mysql-1.mysql.default.svc.cluster.local
mysql-2.mysql.default.svc.cluster.local

# 主从配置示例
# MySQL-0 是 Master
# MySQL-1 和 MySQL-2 是 Slave
```

### 场景二：自定义负载均衡

某些场景需要应用层做负载均衡决策：

```bash
# 应用获取所有 Pod IP 后，根据业务逻辑选择
pods=$(dig web-headless.default.svc.cluster.local +short)
# 选择延迟最低的 Pod
# 或根据一致性哈希选择特定 Pod
```

### 场景三：需要直连特定 Pod

某些协议需要长连接到特定 Pod：

```bash
# WebSocket 连接必须粘在同一个 Pod
# 先查询 DNS，选择一个 Pod，然后直连
pod_ip=$(dig web-1.web-headless.default.svc.cluster.local +short)
ws_connect $pod_ip:8080
```

## 8.4 Headless Service 与 Endpointslice

K8s 1.19+ 引入了 **EndpointSlice**，替代了旧版的 Endpoints：

```bash
kubectl get endpointslices
# NAME                 ADDRESSTYPE   PORTS   ENDPOINTS   AGE
# web-headless-abc123   IPv4          80     3           5m
```

EndpointSlice 将 Endpoints 拆分为多个切片（默认 100 个 Endpoint 一个切片），解决了大规模 Endpoints 的性能问题。

---

# Block 9：生产实战案例

## 9.1 实战一：三层架构完整部署

```text
                    ┌──────────────────┐
                    │   LoadBalancer   │  ← 外部用户 (myapp.example.com)
                    │   (Nginx Ingress) │
                    └────────┬─────────┘
                             │
                   ┌──────────┴──────────┐
                   │  frontend-service   │  ← ClusterIP
                   │  (Nginx, 3 replicas) │
                   └──────────┬──────────┘
                         │
              ┌──────────┴──────────┐
              │   api-service       │  ← ClusterIP
              │   (Go API, 2 reps)  │
              └──────────┬──────────┘
                    │
         ┌──────────┴──────────┐
         │   db-service        │  ← Headless Service
         │   (MySQL, 1 Pod)    │
         └─────────────────────┘
```

### 完整 YAML

```yaml
---
# 1. Frontend Service
apiVersion: v1
kind: Service
metadata:
  name: frontend-service
  labels:
    app: frontend
spec:
  type: ClusterIP
  selector:
    app: frontend
  ports:
  - name: http
    port: 80
    targetPort: 80
---
# 2. API Service
apiVersion: v1
kind: Service
metadata:
  name: api-service
  labels:
    app: api
spec:
  type: ClusterIP
  selector:
    app: api
  ports:
  - name: http
    port: 80
    targetPort: 3000
---
# 3. Database Service (Headless)
apiVersion: v1
kind: Service
metadata:
  name: db-service
  labels:
    app: mysql
spec:
  clusterIP: None
  selector:
    app: mysql
  ports:
  - name: mysql
    port: 3306
    targetPort: 3306
---
# 4. Frontend Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend
  labels:
    app: frontend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: frontend
  template:
    metadata:
      labels:
        app: frontend
    spec:
      containers:
      - name: nginx
        image: nginx:1.25
        ports:
        - containerPort: 80
        env:
        - name: API_URL
          value: "http://api-service"
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 256Mi
---
# 5. API Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  labels:
    app: api
spec:
  replicas: 2
  selector:
    matchLabels:
      app: api
  template:
    metadata:
      labels:
        app: api
    spec:
      containers:
      - name: api
        image: my-api:v1.0
        ports:
        - containerPort: 3000
        env:
        - name: DB_HOST
          value: "db-service"
        - name: DB_PORT
          value: "3306"
        - name: DB_NAME
          value: "production"
        resources:
          requests:
            cpu: 200m
            memory: 256Mi
          limits:
            cpu: 1000m
            memory: 1Gi
---
# 6. MySQL StatefulSet
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
  labels:
    app: mysql
spec:
  serviceName: db-service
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
        ports:
        - containerPort: 3306
          name: mysql
        env:
        - name: MYSQL_ROOT_PASSWORD
          valueFrom:
            secretKeyRef:
              name: mysql-secret
              key: password
        volumeMounts:
        - name: mysql-data
          mountPath: /var/lib/mysql
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 2000m
            memory: 4Gi
  volumeClaimTemplates:
  - metadata:
      name: mysql-data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 10Gi
```

### 验证部署

```bash
# 1. 部署所有资源
kubectl apply -f three-tier-app.yaml

# 2. 检查 Service
kubectl get svc
# NAME                TYPE        CLUSTER-IP      PORT(S)   AGE
# frontend-service    ClusterIP   10.96.100.50    80/TCP    5m
# api-service         ClusterIP   10.96.100.51    80/TCP    5m
# db-service          ClusterIP   None            3306/TCP  5m

# 3. 检查 Endpoints
kubectl get endpoints
# NAME                ENDPOINTS                              AGE
# frontend-service    10.244.1.5:80,10.244.2.8:80,...       5m
# api-service         10.244.1.10:3000,10.244.2.13:3000    5m
# db-service          10.244.1.20:3306                      5m

# 4. 从 Frontend Pod 访问 API
kubectl exec -it deployment/frontend -- curl http://api-service/health

# 5. 从 API Pod 访问数据库
kubectl exec -it deployment/api -- mysql -h db-service -u root -p
```

## 9.2 实战二：跨 Namespace 服务访问

```yaml
# namespace: backend
---
apiVersion: v1
kind: Namespace
metadata:
  name: backend
---
apiVersion: v1
kind: Service
metadata:
  name: user-service
  namespace: backend
spec:
  selector:
    app: user-api
  ports:
  - port: 80
    targetPort: 8080

---
# namespace: frontend
---
apiVersion: v1
kind: Namespace
metadata:
  name: frontend
---
apiVersion: v1
kind: Pod
metadata:
  name: web-pod
  namespace: frontend
spec:
  containers:
  - name: web
    image: nginx:1.25
    env:
    - name: USER_API_URL
      value: "http://user-service.backend.svc.cluster.local"
```

**访问方式对比**：

```bash
# backend namespace 内部
curl http://user-service

# frontend namespace 访问 backend
curl http://user-service.backend
# 或完整格式
curl http://user-service.backend.svc.cluster.local
```

## 9.3 实战三：外部数据库集成

**场景**：K8s 应用需要访问传统 VM 上的 MySQL。

```yaml
---
# 方案一：不带 Selector 的 Service
apiVersion: v1
kind: Service
metadata:
  name: external-mysql
spec:
  ports:
  - port: 3306
---
apiVersion: v1
kind: Endpoints
metadata:
  name: external-mysql
subsets:
- addresses:
  - ip: 192.168.1.100    # VM 的 IP
  ports:
  - port: 3306

---
# 方案二：ExternalName（推荐）
apiVersion: v1
kind: Service
metadata:
  name: external-mysql
spec:
  type: ExternalName
  externalName: mysql.prod.internal   # VM 的域名
  ports:
  - port: 3306
```

---

# Block 10：常见踩坑与最佳实践

## 坑 1：Endpoints 为空，Service 不工作

**现象**：Service 创建成功，ClusterIP 存在，但访问不通。

```bash
kubectl get svc web-service
# NAME          TYPE        CLUSTER-IP     PORT(S)   AGE
# web-service   ClusterIP   10.96.45.120   80/TCP    10m

kubectl get endpoints web-service
# NAME          ENDPOINTS   AGE
# web-service   <none>      10m    ← 空！
```

**原因**：Selector 没有匹配到任何 Pod。

```bash
# 检查 Pod 的 Label
kubectl get pods -l app=web --show-labels
# No resources found.  ← 没有 Pod！
```

**解决方案**：

1. 检查 Service 的 selector 和 Pod 的 labels 是否匹配
2. 确保 Pod 处于 Running 状态
3. 确保 Pod 的 containerPort 正确

```bash
# 调试命令
kubectl describe svc web-service
kubectl get pods -l app=web
kubectl get pods -l app=web --show-labels
```

## 坑 2：跨 Namespace 访问失败

**现象**：Pod A 在 ns1 访问 ns2 的 Service，失败。

**原因一**：没用完整的 DNS 名称

```bash
# ❌ 错误：跨 Namespace 必须指定 Namespace
curl http://my-service

# ✅ 正确
curl http://my-service.ns2
```

**原因二**：NetworkPolicy 拦截

```bash
# 检查 NetworkPolicy
kubectl get networkpolicies -A

# 如果有策略拒绝跨 Namespace 流量，需要修改或删除
kubectl delete networkpolicy --all -A
```

## 坑 3：LoadBalancer 一直 <pending>

**现象**：

```bash
kubectl get svc web-lb
# NAME      TYPE           EXTERNAL-IP      PORT(S)
# web-lb    LoadBalancer   <pending>        80:31234/TCP
```

**原因**：自建集群没有云厂商 LB 支持。

**解决方案**：

```bash
# 安装 MetalLB
kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/main/config/manifests/metallb-native.yaml

# 配置 IP 地址池
cat <<EOF | kubectl apply -f -
apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata:
  name: default-pool
  namespace: metallb-system
spec:
  addresses:
  - 192.168.1.200-192.168.1.250
---
apiVersion: metallb.io/v1beta1
kind: L2Advertisement
metadata:
  name: default
  namespace: metallb-system
spec:
  ipAddressPools:
  - default-pool
EOF
```

## 坑 4：DNS 解析失败

**现象**：

```bash
kubectl exec mypod -- curl http://web-service
# curl: (6) Could not resolve host: web-service
```

**排查步骤**：

```bash
# 1. 检查 CoreDNS 是否运行
kubectl get pods -n kube-system -l k8s-app=kube-dns

# 2. 检查 Pod 的 DNS 配置
kubectl exec mypod -- cat /etc/resolv.conf

# 3. 测试 DNS
kubectl exec mypod -- nslookup web-service.default.svc.cluster.local

# 4. 检查 Service 是否存在
kubectl get svc web-service

# 5. 检查是否在同 Namespace
kubectl exec mypod -n ns1 -- curl http://web-service.ns2
```

## 坑 5：NodePort 端口冲突

**现象**：

```bash
kubectl apply -f service.yaml
# The Service "web-service" is invalid: spec.ports[0].nodePort: Provided port is not in the valid range.
```

**原因**：指定了不在 30000-32767 范围的端口，或端口已被占用。

**解决方案**：

```bash
# 1. 让 K8s 自动分配（推荐）
# 删除 nodePort 字段

# 2. 修改端口范围
# 编辑 kube-apiserver 和 kube-proxy 配置

# 3. 查看哪些端口被占用
kubectl get svc -A -o custom-columns=NAME:.metadata.name,NODEPORT:.spec.ports[*].nodePort | grep -v "<none>"
```

## 最佳实践清单

| # | 实践 | 级别 |
|---|------|------|
| 1 | 生产环境始终用 DNS 进行服务发现 | ⭐⭐⭐ |
| 2 | 微服务间用 ClusterIP，不滥用 NodePort | ⭐⭐⭐ |
| 3 | 大规模集群（1000+ Service）使用 IPVS 模式 | ⭐⭐⭐ |
| 4 | StatefulSet 必须配 Headless Service | ⭐⭐⭐ |
| 5 | 对外暴露服务用 LoadBalancer + Ingress | ⭐⭐ |
| 6 | 访问外部服务优先用 ExternalName | ⭐⭐ |
| 7 | Service 创建后立即检查 Endpoints | ⭐⭐ |
| 8 | 为 Service 添加 Label 便于管理 | ⭐ |
| 9 | 多端口 Service 使用命名的 targetPort | ⭐ |
| 10 | 测试环境可用 NodePort，生产用 Ingress | ⭐ |

---

# 总结

## 核心知识点回顾

| 知识点 | ClusterIP | NodePort | LoadBalancer | ExternalName |
|--------|-----------|----------|--------------|---------------|
| **适用场景** | 集群内部服务 | 开发测试外部访问 | 生产对外暴露 | 外部服务别名 |
| **访问方式** | Service IP:Port | NodeIP:NodePort | 外部 IP:Port | DNS CNAME |
| **IP 类型** | 集群虚拟 IP | 节点 IP | 公网 IP | 无 IP |
| **流量路径** | 直转 Pod | NodePort→Service→Pod | LB→NodePort→Pod | DNS 解析 |
| **依赖** | 无 | 无 | 云厂商/MetalLB | 外部域名 |

| 知识点 | userspace | iptables | IPVS |
|--------|-----------|----------|------|
| **性能** | 低 | 中 | 高 |
| **规模** | 调试 | < 1000 Service | 1000+ Service |
| **复杂度** | O(n) | O(n) | O(1) |
| **状态** | 已废弃 | 默认 | 推荐（大规模） |

## 记忆口诀

> **Service 是前台，Pod 是工位，标签选择器是联络簿。**
> **ClusterIP 内部通，NodePort 端口记心头，LoadBalancer 云厂商求。**
> **ExternalName 指外部，Headless 直连 Pod 游。**
> **kube-proxy 做转发，iptables IPVS 选模式。**
> **环境变量老办法，DNS 发现才是道。**
> **Endpoints 莫为空，Service 工作不发蒙。**

## 下篇预告

Service 解决了 Pod 的服务发现问题，但还有一个关键场景没覆盖——**HTTP/HTTPS 域名路由**。

假设你有 10 个 Web 服务，每个都需要对外暴露。用 LoadBalancer？那是 10 个公网 IP，成本太高。用 NodePort？那是 10 个奇怪的端口号，用户体验太差。

能不能做到：
- 一个 IP 对接多个域名
- `myapp.example.com` → Service A
- `api.example.com` → Service B
- `blog.example.com` → Service C
- 支持 URL 路径路由（`/api/v1` → Service A，`/api/v2` → Service B）
- 支持 HTTPS/TLS 终止

这就引出了 Kubernetes 的**HTTP 路由层**——**Ingress**。

下一篇，我们深入聊聊 **Ingress**——Kubernetes 的七层路由网关。

---

*📚 本系列所有文章代码示例均可在 GitHub 仓库找到：[k8s-learning](https://github.com/example/k8s-learning)*

*💬 有疑问？欢迎在评论区讨论！*

---

*「从零开始学 Kubernetes」系列 · 第 13 篇*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

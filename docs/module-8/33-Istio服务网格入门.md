# Istio 服务网格入门：Sidecar 代理/流量管理/可观测性

> **从零开始学 Kubernetes · 第 33 篇**
> **所属模块**：模块八 K8s 生态工具链

---

## 开篇场景

晚上 10 点，你盯着监控面板上那条红色的错误曲线，陷入了沉思。

你的公司有一个电商系统，从最早的 Java 单体应用逐步拆分成了 12 个微服务。Java、Go、Python 三种语言混用，团队各自选择了熟悉的技术栈。一切看起来很美好——直到黑五那天。

**流量突增，问题接踵而至：**

- **排查噩梦**：用户下单失败，你发现链路是 Gateway → 用户服务 → 订单服务 → 库存服务 → 支付服务。到底哪一环出了问题？你花了两小时才定位到是库存服务的数据库连接池满了。如果有分布式追踪，这个问题 5 分钟就能找到。
- **治理逻辑碎片化**：Java 服务用 Spring Cloud 的 Hystrix 做熔断，Go 服务写了个手写的重试逻辑，Python 服务根本没有任何容错机制。同一套微服务系统，三个语言三种做法，代码审查时谁也看不懂谁。
- **金丝雀发布困难**：产品要求灰度上线新版本——10% 的用户走 v2，90% 走 v1。K8s 的 Deployment 只能做比例控制，没法按用户特征路由。你的 Java 服务不得不引入一个 Nginx 做前置路由，配置写得像天书。
- **安全合规压力**：安全团队要求所有服务间通信加密。给每个服务加 TLS？12 个服务改一遍代码，每种语言的 TLS 库还不一样。开发团队集体抗议。
- **业务代码被污染**：限流、重试、熔断、链路追踪……这些非业务逻辑占据了代码库 30% 以上的代码量。开发新功能前，先得理解一堆中间件配置。

> 💡 **核心矛盾**：微服务的治理需求和业务开发之间产生了严重耦合。我们需要一种方式，**让治理逻辑和业务代码彻底分离**。

这正是 **服务网格（Service Mesh）** 要解决的问题，而 **Istio** 是目前最成熟、最流行的服务网格实现。

在上一篇中，我们学习了 Helm 包管理，了解了如何用 Helm 简化 K8s 应用的部署。现在，让我们进入 K8s 生态工具链中最重要的组件之一——服务网格。

---

## 一、什么是服务网格（Service Mesh）

### 1.1 从微服务的通信困境说起

在微服务架构中，服务之间的网络通信是绕不开的核心问题。一个请求从用户发出到最终响应，可能要经过 5-10 个服务。每经过一个服务，就增加一层不确定性：

```
用户请求 → API网关 → 认证服务 → 订单服务 → 库存服务 → 支付服务 → 消息队列
                ↓         ↓          ↓          ↓          ↓
              限流?      重试?      熔断?     超时?     重试?
              超时?      熔断?      重试?     熔断?     死信?
              日志?      日志?      日志?     日志?     日志?
              追踪?      追踪?      追踪?     追踪?     追踪?
```

每个服务都需要处理这些通信问题。最早的做法是使用**库模式**——把通信治理的代码打包成库，各服务引入即可。

### 1.2 从库模式到 Sidecar 模式的演进

#### 库模式（2015-2018）

以 Spring Cloud Netflix 为代表，把治理逻辑封装成 Java 库（Eureka、Ribbon、Hystrix、Zuul）。但存在严重问题：

| 问题 | 说明 |
|------|------|
| **语言绑定** | Spring Cloud 只能用于 Java，Go/Python 需要各自实现 |
| **升级困难** | 治理库和应用代码打包在一起，升级需要重启所有服务 |
| **配置分散** | 每个服务都有自己的一套配置，没有统一管理 |
| **代码侵入** | 业务代码中混入大量治理相关的注解和配置 |

#### Sidecar 模式（2018-至今）

核心思想：**把治理逻辑从应用进程中抽出来，放到一个独立的代理进程中**。

```
┌─────────────────────────────────┐
│           Pod                    │
│                                 │
│  ┌───────────┐  ┌───────────┐  │
│  │  业务容器  │  │ Sidecar   │  │
│  │  (App)    │  │ (Proxy)   │  │
│  │           │←→│           │  │
│  │  只关心   │  │  治理逻辑 │  │
│  │  业务逻辑 │  │  路由/熔断│  │
│  │           │  │  重试/监控│  │
│  └───────────┘  └───────────┘  │
│        ↑               ↑        │
│        │    iptables    │        │
│        └────劫持流量────┘        │
└─────────────────────────────────┘
```

每个 Pod 中注入一个 **Sidecar 代理**，所有进出 Pod 的网络流量都经过 Sidecar。业务容器完全不知道 Sidecar 的存在——它以为自己在直接和目标服务通信，实际上流量已经被劫持了。

#### Service Mesh = 一群 Sidecar + 控制面

当你的集群中有几百个 Pod 时，这几百个 Sidecar 代理组成了一张**基础设施网络**，这就是 Service Mesh。但还需要一个**控制面**来统一配置和管理这些代理：

```
                    ┌─────────────────┐
                    │   控制面         │
                    │  (Control Plane) │
                    │  统一配置分发    │
                    │  证书管理        │
                    │  策略执行        │
                    └────────┬────────┘
                             │ 下发配置
              ┌──────────────┼──────────────┐
              ↓              ↓              ↓
         ┌─────────┐   ┌─────────┐   ┌─────────┐
         │ Sidecar │   │ Sidecar │   │ Sidecar │
         │  Pod A  │   │  Pod B  │   │  Pod C  │
         └─────────┘   └─────────┘   └─────────┘
              ↕              ↕              ↕
         ┌─────────┐   ┌─────────┐   ┌─────────┐
         │  App A  │   │  App B  │   │  App C  │
         └─────────┘   └─────────┘   └─────────┘
```

### 1.3 数据面 vs 控制面

| 维度 | 数据面（Data Plane） | 控制面（Control Plane） |
|------|---------------------|----------------------|
| **角色** | 执行者 | 指挥官 |
| **组件** | 每个 Pod 中的 Sidecar 代理 | 统一的管理组件（如 Istiod） |
| **职责** | 转发请求、负载均衡、熔断、重试 | 配置分发、证书签发、策略管理 |
| **数量** | 数百到数千个 | 通常 1-3 个实例 |
| **类比** | 道路上的红绿灯和摄像头 | 交通管理局的控制中心 |

### 1.4 一个类比：城市快递网络

如果把微服务比作城市中的快递网络：

- **业务容器** = 快递站点——负责收发包裹（业务逻辑）
- **Sidecar 代理** = 快递员——负责包裹的运输、路线选择、多次派送（重试）
- **控制面** = 快递公司调度中心——制定路线规则、管理快递员培训、发放工牌（证书）
- **VirtualService** = 导航路线——指定从 A 到 B 走哪条路
- **DestinationRule** = 派送策略——同一个收件地址有多个快递站点时，怎么选
- **mTLS** = 快递员工牌验证——确保每个快递员都是可信的

> ✅ **小结**：服务网格通过 Sidecar 模式，将服务间通信的治理逻辑从应用代码中剥离出来，交给独立的代理层处理。业务开发者终于可以只关注业务逻辑了。

---

## 二、Istio 核心架构

Istio 是目前最成熟的 Service Mesh 实现，最初由 Google、IBM 和 Lyft 联合开发，基于 **Envoy** 代理作为数据面。

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                      控制面 (Istiod)                      │
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐             │
│  │ 配置分发  │  │ 证书管理  │  │ 配置验证  │             │
│  │ (xDS API)│  │ (CA/mts) │  │ (Galley) │             │
│  └──────────┘  └──────────┘  └──────────┘             │
│                                                         │
│  原来三个独立组件：Pilot + Citadel + Galley              │
│  从 1.5 版本合并为 Istiod                                │
└─────────────────────────────────────────────────────────┘
           │ xDS 配置          │ 证书签发
           ↓                   ↓
┌──────────────────────────────────────────────────┐
│                   数据面 (Envoy)                   │
│                                                  │
│   ┌─────────┐   ┌─────────┐   ┌─────────┐      │
│   │  Pod A  │   │  Pod B  │   │  Pod C  │      │
│   │┌───────┐│   │┌───────┐│   │┌───────┐│      │
│   ││ Envoy ││   ││ Envoy ││   ││ Envoy ││      │
│   │└───────┘│   │└───────┘│   │└───────┘│      │
│   │┌───────┐│   │┌───────┐│   │┌───────┐│      │
│   ││  App  ││   ││  App  ││   ││  App  ││      │
│   │└───────┘│   │└───────┘│   │└───────┘│      │
│   └─────────┘   └─────────┘   └─────────┘      │
└──────────────────────────────────────────────────┘

  外部流量 ──→ Ingress Gateway ──→ Pod A ──→ Pod B ──→ Pod C
                                    ↑ mTLS    ↑ mTLS
                                    └─────────┴── 所有内部流量加密
```

### 2.2 数据面：Envoy 代理

Istio 的数据面使用 **Envoy**，一个用 C++ 编写的高性能 L7 代理。每个 Pod 注入后包含两个额外容器：

- **istio-proxy**：运行 Envoy，负责流量拦截和治理
- **istio-init**（init 容器）：设置 iptables 规则，在 Pod 启动时运行一次

#### Sidecar 注入过程

当你给 namespace 打上标签 `istio-injection=enabled` 后，Istio 的 **Mutating Webhook Admission Controller** 会在每次创建 Pod 时自动注入 Sidecar：

```
你创建 Deployment (1 个容器)
         │
         ↓
K8s API Server 接收请求
         │
         ↓
Istio Webhook 拦截 Pod 创建请求
         │
         ↓
修改 Pod Spec：
  - 添加 init 容器 (istio-init)：配置 iptables 规则
  - 添加 sidecar 容器 (istio-proxy)：运行 Envoy
  - 挂载配置卷（证书、配置等）
         │
         ↓
Pod 实际运行时变成了 3 个容器：
  ┌──────────────────────────┐
  │ istio-init (init 容器)    │  ← 设置 iptables 后退出
  ├──────────────────────────┤
  │ your-app (业务容器)       │  ← 你原来的容器
  ├──────────────────────────┤
  │ istio-proxy (sidecar)     │  ← Envoy 代理
  └──────────────────────────┘
```

#### iptables 流量劫持原理

init 容器会设置 iptables 规则，将所有进出 Pod 的流量重定向到 Envoy：

```
没有 Sidecar 时:
  App ──→ 目标服务

注入 Sidecar 后:
  App ──→ [iptables 重定向] ──→ Envoy (15001) ──→ 目标服务
  
  入站流量:
  外部请求 ──→ [iptables] ──→ Envoy (15006) ──→ App

  所有流量被透明拦截，App 完全无感知
```

> 💡 **透明代理的关键**：应用代码完全不需要修改。它以为自己直接发起了 HTTP 请求，实际上请求被 iptables 拦截、交给了 Envoy 处理。

#### Envoy 的关键功能

| 功能 | 说明 |
|------|------|
| **L4/L7 负载均衡** | 支持 TCP 和 HTTP/gRPC 的负载均衡 |
| **熔断（Circuit Breaking）** | 当上游服务错误率过高时自动熔断 |
| **超时与重试** | 可配置超时时间、重试次数和退避策略 |
| **流量分割** | 按权重或 header 路由到不同版本 |
| **故障注入** | 注入延迟或错误，用于混沌测试 |
| **TLS 终止/发起** | 支持 mTLS、TLS passthrough |
| **可观测性** | 输出 Metrics、Access Log、Trace |

### 2.3 控制面：Istiod

从 1.5 版本开始，Istio 将三个独立组件（Pilot + Citadel + Galley）合并为 **Istiod**。

#### Istiod 三大核心职责

**1. 配置分发（xDS API）**

Istiod 监听 K8s API Server 上的 CRD，将路由规则翻译成 Envoy 配置，通过 xDS 协议推送：

```
用户创建 VirtualService
         │
         ↓
K8s API Server 存储 CRD
         │
         ↓
Istiod 监听到变化
         │
         ↓
翻译为 Envoy 配置 (CDS/EDS/RDS/LDS)
         │
         ↓
通过 gRPC Stream 推送到所有 Envoy
         │
         ↓
Envoy 热更新路由表（无需重启）
```

xDS 协议核心 API：

| API | 全称 | 作用 |
|-----|------|------|
| LDS | Listener Discovery Service | 监听器配置（端口、TLS） |
| RDS | Route Discovery Service | 路由规则（URL → 集群） |
| CDS | Cluster Discovery Service | 集群定义（上游服务组） |
| EDS | Endpoint Discovery Service | 端点列表（Pod IP 列表） |
| SDS | Secret Discovery Service | 证书和密钥 |

**2. 证书管理（mTLS CA）**

Istiod 内置 CA，为每个服务身份（ServiceAccount）签发证书，默认 24 小时有效，到期前自动轮转。

**3. 配置验证**

用户提交 CRD 时进行语法和语义验证，防止错误配置导致网格故障。

### 2.4 核心 CRD 介绍

| CRD | 作用 | 类比 |
|-----|------|------|
| **VirtualService** | 定义路由规则（流量怎么走） | GPS 导航路线 |
| **DestinationRule** | 定义目标策略（负载均衡、熔断） | 到达目的地后的策略 |
| **Gateway** | 定义网格入口（外部流量怎么进来） | 高速公路入口 |
| **ServiceEntry** | 定义外部服务（网格外的服务怎么访问） | 通讯录中添加外部联系人 |

它们之间的关系：

```
外部用户
    │
    ↓
┌──────────┐     ┌──────────────────┐     ┌──────────────────┐
│ Gateway  │────→│ VirtualService   │────→│ DestinationRule  │
│          │     │                  │     │                  │
│ 接收外部  │     │ 路由匹配规则      │     │ 目标集群策略      │
│ 流量     │     │ host: myapp      │     │ 负载均衡方式      │
│ port:80  │     │ 匹配 header/uri  │     │ 熔断/连接池       │
│          │     │ 路由到目标服务    │     │ mTLS 模式        │
└──────────┘     └──────────────────┘     └──────────────────┘
                          │                          │
                          ↓                          ↓
                   ┌──────────────────────────────────┐
                   │         K8s Service               │
                   │    (myapp-svc: ClusterIP)         │
                   │    → Pod v1, Pod v2, Pod v3       │
                   └──────────────────────────────────┘
```

> ✅ **小结**：Istio 的架构很清晰——数据面（Envoy）负责执行，控制面（Istiod）负责管理。理解了这四个 CRD，你就掌握了 Istio 80% 的日常使用。

---

## 三、实战：安装 Istio 并注入 Sidecar

### 3.1 安装 istioctl

```bash
# 下载最新版 istioctl
curl -L https://istio.io/downloadIstio | sh -
cd istio-1.24.*
sudo cp bin/istioctl /usr/local/bin/

# 验证
istioctl version
```

### 3.2 安装 Istio 到集群

Istio 提供了几种内置 profile：

| Profile | 说明 | 适用场景 |
|---------|------|---------|
| `default` | 标准安装（推荐） | 生产/测试环境 |
| `demo` | 最小化安装，资源占用低 | 快速体验/学习 |
| `minimal` | 只有 Istiod，无 Gateway | 只需要内部网格 |
| `empty` | 空配置，完全自定义 | 高级用户 |

```bash
# 使用 demo profile 安装（学习推荐）
istioctl install --set profile=demo -y

# 验证安装
kubectl get pods -n istio-system
# NAME                                    READY   STATUS    RESTARTS   AGE
# istiod-5d4c6f5bc-xk8nm                  1/1     Running   0          30s
# istio-ingressgateway-7c4f8b6d6f-abc12   1/1     Running   0          30s
```

### 3.3 IstioOperator 自定义安装

```yaml
# istio-operator.yaml
apiVersion: install.istio.io/v1alpha1
kind: IstioOperator
metadata:
  namespace: istio-system
spec:
  components:
    pilot:
      enabled: true
      k8s:
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 1000m
            memory: 2Gi
        replicaCount: 2  # 高可用
    ingressGateways:
      - name: istio-ingressgateway
        enabled: true
        k8s:
          service:
            type: LoadBalancer
  meshConfig:
    accessLogFile: /dev/stdout
    accessLogEncoding: JSON
    defaultConfig:
      holdApplicationUntilProxyStarts: true
```

```bash
istioctl install -f istio-operator.yaml -y
```

### 3.4 Sidecar 注入

**方式一：Namespace 标签自动注入（推荐）**

```bash
# 创建 namespace
kubectl create namespace my-apps

# 打上注入标签
kubectl label namespace my-apps istio-injection=enabled

# 验证标签
kubectl get namespace my-apps --show-labels
```

此后该 namespace 下创建的所有 Pod 都会自动注入 Sidecar。

**方式二：手动注入**

```bash
# 使用 istioctl kube-inject
istioctl kube-inject -f my-deploy.yaml | kubectl apply -f -
```

### 3.5 验证 Sidecar 注入

部署一个测试应用：

```yaml
# deploy.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx
  namespace: my-apps
spec:
  replicas: 2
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
---
apiVersion: v1
kind: Service
metadata:
  name: nginx
  namespace: my-apps
spec:
  selector:
    app: nginx
  ports:
  - port: 80
    targetPort: 80
```

```bash
kubectl apply -f deploy.yaml

# 验证 Pod 中的容器数量
kubectl get pods -n my-apps
# NAME                     READY   STATUS    RESTARTS   AGE
# nginx-6d4cf56db4-abc12   2/2     Running   0          30s
#                          ↑
#                     2/2 = 业务容器 + istio-proxy

# 查看详细信息
kubectl describe pod -n my-apps -l app=nginx
# Containers:
#   nginx:        # 业务容器
#     Image: nginx:1.25
#   istio-proxy:  # Istio 注入的 Sidecar
#     Image: docker.io/istio/proxyv2:1.24.x
```

> ✅ **小结**：Istio 安装一步到位，Sidecar 注入通过 namespace 标签自动完成，业务部署文件完全不需要修改。这就是"无侵入"的力量。

---

## 四、流量管理实战

流量管理是 Istio 最常用、最有价值的功能。通过 VirtualService 和 DestinationRule，你可以实现精细化的流量控制。

### 4.1 VirtualService 详解

VirtualService 定义了**流量怎么路由**。它像一组 if-else 规则，根据请求特征将流量路由到不同的目标。

#### 基本路由

```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: myapp-route
  namespace: my-apps
spec:
  hosts:
  - myapp
  http:
  # 规则1：手机端用户路由到 v2
  - match:
    - headers:
        user-agent:
          regex: ".*Mobile.*"
    route:
    - destination:
        host: myapp
        subset: v2
  # 规则2：其他流量路由到 v1
  - route:
    - destination:
        host: myapp
        subset: v1
```

#### 请求重试

```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: retry-example
spec:
  hosts:
  - myapp
  http:
  - route:
    - destination:
        host: myapp
    retries:
      attempts: 3              # 最多重试 3 次
      perTryTimeout: 2s        # 每次尝试超时 2 秒
      retryOn: 5xx,reset,connect-failure
```

#### 请求超时

```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: timeout-example
spec:
  hosts:
  - myapp
  http:
  - route:
    - destination:
        host: myapp
    timeout: 5s       # 整个请求超时 5 秒（包含重试）
```

#### 故障注入（混沌测试）

```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: fault-injection
spec:
  hosts:
  - myapp
  http:
  - match:
    - headers:
        x-test-fault:
          exact: "true"
    fault:
      abort:
        percentage:
          value: 50
        httpStatus: 500           # 注入 50% 的 HTTP 500
      delay:
        percentage:
          value: 100
        fixedDelay: 3s            # 同时注入 3 秒延迟
    route:
    - destination:
        host: myapp
  - route:
    - destination:
        host: myapp
```

#### 请求镜像（影子流量）

```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: mirror-example
spec:
  hosts:
  - myapp
  http:
  - route:
    - destination:
        host: myapp
        subset: v1
    mirror:
      host: myapp
      subset: v2
    mirrorPercentage:
      value: 100.0    # 镜像 100% 的流量到 v2
```

> 💡 **请求镜像的使用场景**：上线新版本前，把生产流量复制一份发给新版本，观察新版本的处理结果但**不影响真实用户**。这比金丝雀发布更安全。

### 4.2 DestinationRule 详解

DestinationRule 定义了**路由到目标后的策略**——负载均衡、熔断、连接池等。

#### 负载均衡策略

```yaml
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: myapp-lb
  namespace: my-apps
spec:
  host: myapp
  trafficPolicy:
    loadBalancer:
      # 支持：ROUND_ROBIN / LEAST_CONN / RANDOM / PASSTHROUGH
      simple: LEAST_CONN
  subsets:
  - name: v1
    labels:
      version: v1
  - name: v2
    labels:
      version: v2
```

#### 连接池设置

```yaml
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: myapp-pool
spec:
  host: myapp
  trafficPolicy:
    connectionPool:
      tcp:
        maxConnections: 100       # 最大 TCP 连接数
      http:
        http2MaxRequests: 1000    # 最大 HTTP/2 请求数
        maxRequestsPerConnection: 10
        h2UpgradePolicy: UPGRADE
```

#### 熔断器（Circuit Breaker）

```yaml
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: myapp-circuit
spec:
  host: myapp
  trafficPolicy:
    outlierDetection:
      consecutive5xxErrors: 5     # 连续 5 次 5xx 触发熔断
      interval: 30s               # 检测间隔
      baseEjectionTime: 30s       # 冷却时间
      maxEjectionPercent: 50      # 最多踢出 50% 实例
```

熔断器的工作过程：

```
正常状态                     熔断状态
┌──────────────────┐        ┌──────────────────┐
│                  │  5次   │                  │
│  Pod1 ✓  Pod2 ✓  │ ────→  │  Pod1 ✓  Pod2 ✗  │
│  Pod3 ✓          │  5xx   │  Pod3 ✓          │
│                  │        │                  │
│  所有 Pod 正常    │        │  Pod2 被踢出30秒 │
└──────────────────┘        └──────────────────┘
                                    │
                              30秒后 │ 探测恢复
                                    ↓
                            ┌──────────────────┐
                            │  Pod1 ✓  Pod2 ✓  │
                            │  Pod3 ✓          │
                            │  恢复正常         │
                            └──────────────────┘
```

#### 一致性哈希（会话保持）

```yaml
trafficPolicy:
  loadBalancer:
    consistentHash:
      httpHeaderName: x-user-id   # 基于请求头做哈希
      # 或者基于 Cookie：
      # httpCookie:
      #   name: my-cookie
      #   ttl: 0s
      # 或者基于源 IP：
      # useSourceIp: true
```

### 4.3 实战：基于 Header 的金丝雀发布

**场景**：v1 是当前版本，v2 是新版本。需求是：
1. 内部测试人员（请求头 `x-canary: true`）的流量全部路由到 v2
2. 其他流量 90% 到 v1，10% 到 v2

首先部署两个版本：

```yaml
# v1 Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp-v1
  namespace: my-apps
  labels:
    app: myapp
    version: v1
spec:
  replicas: 3
  selector:
    matchLabels:
      app: myapp
      version: v1
  template:
    metadata:
      labels:
        app: myapp
        version: v1
    spec:
      containers:
      - name: myapp
        image: nginx:1.25
        ports:
        - containerPort: 80
---
# v2 Deployment（新版本）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp-v2
  namespace: my-apps
  labels:
    app: myapp
    version: v2
spec:
  replicas: 1
  selector:
    matchLabels:
      app: myapp
      version: v2
  template:
    metadata:
      labels:
        app: myapp
        version: v2
    spec:
      containers:
      - name: myapp
        image: nginx:1.26
        ports:
        - containerPort: 80
---
# Service（两个版本共用）
apiVersion: v1
kind: Service
metadata:
  name: myapp
  namespace: my-apps
spec:
  selector:
    app: myapp        # 注意：只选 app，不选 version
  ports:
  - port: 80
    targetPort: 80
```

然后配置 Istio 路由：

```yaml
# DestinationRule - 定义 subset
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: myapp-dr
  namespace: my-apps
spec:
  host: myapp
  subsets:
  - name: v1
    labels:
      version: v1
  - name: v2
    labels:
      version: v2
---
# VirtualService - 路由规则
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: myapp-vs
  namespace: my-apps
spec:
  hosts:
  - myapp
  http:
  # 规则1：测试人员 → 100% v2
  - match:
    - headers:
        x-canary:
          exact: "true"
    route:
    - destination:
        host: myapp
        subset: v2
        port:
          number: 80
  # 规则2：其他流量 → 90% v1 + 10% v2
  - route:
    - destination:
        host: myapp
        subset: v1
        port:
          number: 80
      weight: 90
    - destination:
        host: myapp
        subset: v2
        port:
          number: 80
      weight: 10
```

验证金丝雀发布效果：

```bash
# 发送 10 个普通请求，观察 v1/v2 比例
for i in $(seq 1 10); do
  kubectl exec -n my-apps deploy/myapp-v1 -c myapp -- \
    curl -s -o /dev/null -w "%{http_code}" http://myapp
  echo ""
done

# 发送测试人员请求（带 header），应该全部到 v2
kubectl exec -n my-apps deploy/myapp-v1 -c myapp -- \
  curl -s -H "x-canary: true" http://myapp
```

> ✅ **小结**：Istio 的流量管理完全通过 CRD 声明式配置，无需修改任何代码。VirtualService 控制路由方向，DestinationRule 控制到达后的策略。金丝雀发布、A/B 测试、混沌测试全部用 YAML 搞定。

---

## 五、安全：mTLS 与认证策略

### 5.1 mTLS 概念

**mTLS（双向 TLS）** 是指客户端和服务器**双方**都验证对方证书的 TLS 加密通信：

```
普通 TLS（单向）:
  客户端 ──→ 验证服务器证书 ──→ 服务器
  （客户端不提供证书，服务器不验证客户端）

mTLS（双向）:
  客户端 ←→ 互相验证证书 ←→ 服务器
  （双方都提供证书，互相验证身份）
```

在 Istio 中，每个服务都有一个基于 ServiceAccount 的身份标识，mTLS 确保服务间通信是加密且双向认证的。

### 5.2 自动 mTLS

Istio 默认开启 mTLS。当你注入 Sidecar 后，Envoy 会自动：

1. 向 Istiod 申请证书
2. 与其他服务通信时自动使用 mTLS
3. 证书到期前自动轮转

你**不需要修改任何代码或配置**——这就是 Istio 的安全魔法。

### 5.3 Strict vs Permissive 模式

Istio 提供两种 mTLS 模式：

| 模式 | 行为 | 适用场景 |
|------|------|---------|
| **PERMISSIVE** | 同时接受加密和明文流量 | 迁移期间（部分服务还没注入 Sidecar） |
| **STRICT** | 只接受加密流量，拒绝明文 | 所有服务都已注入 Sidecar 后 |

配置 PeerAuthentication：

```yaml
# 全局 mTLS Strict 模式
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: istio-system    # 在 istio-system 中定义 = 全局生效
spec:
  mtls:
    mode: STRICT
```

```yaml
# 某个 namespace 使用 PERMISSIVE 模式（覆盖全局）
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: permissive-ns
  namespace: my-apps
spec:
  mtls:
    mode: PERMISSIVE
```

```yaml
# 某个特定端口不使用 mTLS（如健康检查）
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: specific-port
  namespace: my-apps
spec:
  selector:
    matchLabels:
      app: myapp
  mtls:
    mode: STRICT
  portLevelMtls:
    8080:              # 这个端口允许明文
      mode: PERMISSIVE
```

### 5.4 从明文到 mTLS 的迁移策略

如果你有一个已有的集群，不能一次性给所有服务注入 Sidecar，可以按以下步骤迁移：

```
步骤1：安装 Istio，mTLS 模式设为 PERMISSIVE
         ↓
步骤2：逐个 namespace 注入 Sidecar
         ↓
步骤3：验证所有服务都注入完毕（kubectl get pods --all-namespaces）
         ↓
步骤4：将 mTLS 模式切换为 STRICT
```

### 5.5 AuthorizationPolicy（访问控制）

PeerAuthentication 解决了"通信是否加密"的问题，AuthorizationPolicy 解决了"谁能访问谁"的问题。

```yaml
# 示例1：只允许 my-apps namespace 访问 payment 服务
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: payment-policy
  namespace: my-apps
spec:
  selector:
    matchLabels:
      app: payment
  action: ALLOW
  rules:
  - from:
    - source:
        namespaces: ["my-apps"]
```

```yaml
# 示例2：只允许 GET 和 POST 请求，禁止 DELETE
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: method-restriction
  namespace: my-apps
spec:
  selector:
    matchLabels:
      app: myapp
  action: ALLOW
  rules:
  - to:
    - operation:
        methods: ["GET", "POST"]
        paths: ["/api/*"]
```

```yaml
# 示例3：拒绝特定 IP 的访问
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: deny-ip
  namespace: my-apps
spec:
  action: DENY
  rules:
  - from:
    - source:
        ipBlocks: ["10.0.0.0/8"]
```

访问控制的工作流程：

```
请求到达 Pod
     │
     ↓
Envoy 拦截请求
     │
     ↓
检查 mTLS 证书（PeerAuthentication）
     │
     ├── 不通过 → 拒绝连接（如果 STRICT 模式）
     │
     ↓
检查 AuthorizationPolicy
     │
     ├── ALLOW 规则
     │   ├── 匹配 → 放行
     │   └── 不匹配 → 继续检查
     │
     ├── DENY 规则
     │   ├── 匹配 → 拒绝
     │   └── 不匹配 → 继续检查
     │
     └── 无规则匹配 → 默认放行（如果没有 ALLOW 规则）
```

> ✅ **小结**：Istio 的安全能力是开箱即用的——mTLS 自动加密，AuthorizationPolicy 提供细粒度访问控制。从明文到加密的迁移也很平滑（PERMISSIVE → STRICT），不需要停服。

---

## 六、可观测性

在生产环境中运行微服务，"看得见"比"跑得快"更重要。Istio 通过 Sidecar 自动生成三类可观测性数据：**Metrics（指标）、Traces（追踪）、Logs（日志）**。

### 6.1 自动 Metrics

Istio 的 Sidecar 会自动为所有进出流量生成指标，无需修改应用代码。

核心指标：

| 指标 | 说明 |
|------|------|
| `istio_requests_total` | 请求总数（按状态码、方法、服务等维度） |
| `istio_request_duration_milliseconds` | 请求延迟分布 |
| `istio_request_bytes` | 请求 body 大小 |
| `istio_response_bytes` | 响应 body 大小 |
| `istio_tcp_connections_opened_total` | TCP 连接打开数 |

这些指标以 **Prometheus** 格式暴露，可以直接用 Grafana 展示：

```bash
# 安装 Prometheus 和 Grafana addon
kubectl apply -f istio-1.24.*/samples/addons/prometheus.yaml
kubectl apply -f istio-1.24.*/samples/addons/grafana.yaml
kubectl apply -f istio-1.24.*/samples/addons/kiali.yaml

# 端口转发访问 Grafana
kubectl port-forward -n istio-system svc/grafana 3000:3000

# 浏览器打开 http://localhost:3000
# Istio 仪表盘预置了多个面板：Mesh、Service、Workload
```

### 6.2 分布式追踪（Jaeger）

Istio 自动为请求注入追踪 header（B3 格式），配合 Jaeger 实现分布式追踪：

```bash
# 安装 Jaeger addon
kubectl apply -f istio-1.24.*/samples/addons/jaeger.yaml

# 端口转发
kubectl port-forward -n istio-system svc/tracing 16686:80

# 浏览器打开 http://localhost:16686
```

在 Jaeger UI 中，你可以看到完整的调用链：

```
用户请求 (trace-id: abc123)
    │
    ├─ Ingress Gateway (1ms)
    │   └─ myapp (12ms)
    │       └─ auth-svc (3ms)
    │       └─ order-svc (8ms)
    │           └─ inventory-svc (5ms)   ← 这里慢了
    │           └─ payment-svc (45ms)    ← 这里更慢！
    │
    总耗时: 68ms
```

> ⚠️ **注意**：Istio 会在请求间传播 trace header，但应用代码需要**将入站请求的 header 传播到出站请求**中。大多数 Web 框架有中间件可以自动完成这件事。

### 6.3 Kiali 服务拓扑图

Kiali 是 Istio 的可视化工具，能画出服务间的调用拓扑：

```bash
# 安装 Kiali（如果上面没装的话）
kubectl apply -f istio-1.24.*/samples/addons/kiali.yaml

# 端口转发
istioctl dashboard kiali

# 浏览器打开 http://localhost:20001
```

Kiali 提供的功能：

| 功能 | 说明 |
|------|------|
| **服务拓扑图** | 可视化展示服务间调用关系 |
| **流量动画** | 实时显示请求流动方向和延迟 |
| **健康状态** | 每个服务的错误率、延迟一目了然 |
| **配置验证** | 检测 Istio 配置冲突或错误 |
| **分布式追踪** | 内嵌 Jaeger 追踪视图 |

### 6.4 访问日志（Access Log）

在 meshConfig 中开启访问日志后，每个 Envoy 都会输出详细的请求日志：

```json
{
  "start_time": "2024-01-15T10:30:45.123Z",
  "method": "GET",
  "path": "/api/v1/products",
  "protocol": "HTTP/1.1",
  "response_code": 200,
  "response_flags": "-",
  "response_code_details": "via_upstream",
  "connection_termination_details": "-",
  "upstream_transport_failure_reason": "-",
  "bytes_received": 0,
  "bytes_sent": 1024,
  "duration": 15,
  "upstream_service_time": 14,
  "x_forwarded_for": "10.0.0.1",
  "user_agent": "Mozilla/5.0",
  "request_id": "abc123def456",
  "authority": "myapp.my-apps.svc.cluster.local",
  "upstream_host": "10.244.0.5:80",
  "upstream_cluster": "outbound|80||myapp.my-apps.svc.cluster.local",
  "upstream_local_address": "127.0.0.1:54321",
  "downstream_local_address": "10.244.0.3:80",
  "downstream_remote_address": "10.244.0.2:12345",
  "requested_server_name": "-",
  "route_name": "default"
}
```

> ✅ **小结**：Istio 的可观测性是**零侵入**的——不需要修改代码、不需要引入 SDK，Sidecar 自动完成所有数据采集。Metrics 看趋势，Traces 看链路，Logs 看详情，三者配合覆盖了排障的全流程。

---

## 七、Istio 的优缺点与选型建议

### 7.1 优点

| 优点 | 说明 |
|------|------|
| **业务无侵入** | 治理逻辑全部在 Sidecar 中，业务代码零修改 |
| **多语言支持** | Java、Go、Python、Node.js… 一视同仁 |
| **统一治理** | 所有服务使用相同的限流/重试/熔断策略 |
| **强大流量管理** | 金丝雀发布、A/B 测试、流量镜像开箱即用 |
| **安全自动化** | mTLS + 证书轮转 + 访问控制，全程自动化 |
| **生态丰富** | Prometheus、Jaeger、Kiali 等深度集成 |
| **社区活跃** | CNCF 毕业项目，Google/IBM 大厂背书 |

### 7.2 缺点

| 缺点 | 说明 |
|------|------|
| **资源开销大** | 每个 Pod 增加约 100-200MB 内存和 0.1-0.5 CPU |
| **学习曲线陡** | CRD 概念多，排错需要理解 Envoy 和 xDS |
| **Sidecar 延迟** | 每跳增加约 1-3ms 的处理延迟 |
| **运维复杂** | 升级 Istio 版本有风险，Sidecar 版本管理麻烦 |
| **排障困难** | 问题可能出在 iptables、Envoy 配置、Istiod 等多层 |

### 7.3 适用场景 vs 不适用场景

```
✅ 推荐使用 Istio                    ❌ 不推荐使用 Istio
┌──────────────────────────┐       ┌──────────────────────────┐
│ • 微服务数量 > 10 个      │       │ • 微服务数量 < 5 个       │
│ • 多语言技术栈           │       │ • 单一语言（如全 Java）    │
│ • 需要金丝雀/A/B 测试    │       │ • 简单的 CRUD 服务        │
│ • 安全合规要求高         │       │ • 资源极度受限的环境       │
│ • 有专职运维/SRE 团队    │       │ • 团队没有 K8s 经验        │
│ • 对可观测性要求高       │       │ • 超低延迟场景 (< 1ms)     │
└──────────────────────────┘       └──────────────────────────┘
```

### 7.4 轻量替代方案

如果 Istio 太重，可以考虑这些替代方案：

| 方案 | 特点 | 适用场景 |
|------|------|---------|
| **Linkerd** | 更轻量（Rust 写的 Sidecar），功能较少 | 只需要 mTLS 和基本可观测性 |
| **Cilium Service Mesh** | 基于 eBPF，无 Sidecar | 对性能要求高，内核版本 >= 5.4 |
| **Consul Connect** | HashiCorp 生态 | 已在使用 Consul 做服务发现 |
| **Kuma** | 基于 Envoy，多平台支持 | 需要 K8s + VM 混合部署 |

### 7.5 不用 Service Mesh 的替代方案

如果你的场景不需要 Service Mesh，也可以：

1. **K8s 原生 Gateway API**：K8s 1.25+ 内置的网关 API，能处理入口流量路由
2. **Nginx Ingress + 应用内治理**：入口层用 Nginx，服务间治理用 Spring Cloud / gin 等框架
3. **SMI（Service Mesh Interface）**：一个标准化的 Service Mesh API 规范，不被特定实现绑定

> 💡 **选型建议**：不要为了用 Service Mesh 而用。如果当前架构能很好地满足需求，引入 Service Mesh 只会增加复杂度。当你的微服务数量增长到治理成本开始失控时，再考虑 Service Mesh。

---

## 总结

### 核心要点回顾

```
┌────────────────────────────────────────────────────────────┐
│                   Istio 核心知识地图                        │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  架构                                                      │
│  ├── 数据面：Envoy (Sidecar 代理)                          │
│  └── 控制面：Istiod (Pilot + Citadel + Galley)             │
│                                                            │
│  核心 CRD                                                  │
│  ├── VirtualService - 路由规则 (重试/超时/故障注入)         │
│  ├── DestinationRule - 目标策略 (LB/熔断/连接池)           │
│  ├── Gateway - 网格入口                                    │
│  └── ServiceEntry - 外部服务                               │
│                                                            │
│  安全                                                      │
│  ├── mTLS 自动加密 (PERMISSIVE → STRICT 迁移)              │
│  └── AuthorizationPolicy 细粒度访问控制                    │
│                                                            │
│  可观测性                                                  │
│  ├── Metrics (Prometheus + Grafana)                       │
│  ├── Traces (Jaeger 分布式追踪)                            │
│  ├── Topology (Kiali 服务拓扑图)                           │
│  └── Access Log (JSON 格式访问日志)                        │
│                                                            │
│  流量管理                                                  │
│  ├── 金丝雀发布 (按权重路由)                                │
│  ├── A/B 测试 (按 Header 路由)                             │
│  ├── 请求镜像 (影子流量)                                   │
│  ├── 熔断器 (自动踢出不健康实例)                            │
│  └── 故障注入 (混沌测试)                                   │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### 学习路径建议

1. **第一步**：安装 Istio（demo profile），部署 Bookinfo 示例应用
2. **第二步**：练习 VirtualService 路由规则，实现 90/10 流量分割
3. **第三步**：开启 mTLS，配置 AuthorizationPolicy
4. **第四步**：安装 Kiali + Jaeger + Grafana，熟悉可观测性面板
5. **第五步**：尝试故障注入和请求镜像
6. **第六步**：研究 DestinationRule 的熔断和连接池配置

```bash
 # 快速开始：部署官方示例应用
 kubectl apply -f istio-1.24.*/samples/bookinfo/platform/kube/bookinfo.yaml -n my-apps
 
 # 部署后访问 Product Page
 kubectl port-forward -n my-apps svc/productpage 9080:9080
 # 浏览器打开 http://localhost:9080
```

Istio 的学习曲线确实陡峭，但它的核心价值——**让开发者只关注业务，让运维统一治理**——是值得投入的。当你第一次用几行 YAML 实现金丝雀发布，或者用 Kiali 看到服务拓扑图的那一刻，你会觉得这一切都是值得的。

---

> **下一篇预告**：我们将学习 K8s 中的 CI/CD 流水线，探讨如何用 ArgoCD 实现 GitOps 持续交付，让 K8s 的应用发布更加自动化和可靠。

---

*本文是「从零开始学 Kubernetes」系列第 33 篇，适合已经掌握 K8s 基础（Pod、Service、Ingress、Helm）的读者。*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

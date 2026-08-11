# Istio 实战：流量拆分 / 熔断 / 限流 / 故障注入

> **从零开始学 Kubernetes · 第 34 篇**
> **所属模块**：模块八 K8s 生态工具链

---

## 开篇场景

上一篇我们安装了 Istio，跑通了金丝雀发布，看了一眼 mTLS 和可观测性面板。你以为 Istio 就这？

场景升级——你们公司的电商系统正在经历 **618 大促**：

- **支付服务** 调用第三方银行接口，偶尔超时。你想自动剔除异常实例，但不想写代码。
- **商品详情页** 依赖推荐服务，推荐服务挂了不能让详情页也挂。你需要一种机制：推荐服务出问题时，自动走降级逻辑。
- **秒杀活动** 即将开始，预计 QPS 飙升 10 倍。你需要在入口处做 **限流**，保护后端不被打爆。
- **新版本 v3** 刚开发完，你想让 5% 的线上流量去打它，但不想影响真实用户。**流量镜像** 是答案。
- **混沌测试** 要求你模拟网络延迟和错误，验证系统的容错能力。

这些场景，**没有一行代码需要改**。全靠 Istio 的配置搞定。

本篇是 Istio 的实战深入，聚焦五个核心能力：**流量拆分、熔断限流、故障注入、入口网关、排错工具**。每个知识点都配完整 YAML，拿来即用。

---

## 本篇你将学到

| 章节 | 核心能力 | 配置资源 |
|------|---------|----------|
| 流量拆分进阶 | 权重路由 / Header 路由 / 路径路由 / 流量镜像 | VirtualService + DestinationRule |
| 熔断与限流 | 连接池 / 异常检测 / 全局限流 | DestinationRule + EnvoyFilter |
| 故障注入 | 延迟注入 / 错误注入 / 混沌测试 | VirtualService |
| 网关入口 | HTTPS 终止 / 多域名路由 | Gateway + VirtualService |
| 排错实战 | 配置检查 / Envoy 状态 / 日志分析 | istioctl 工具链 |
| 选型对比 | Istio vs Linkerd vs Cilium | 架构选型建议 |

> 💡 **阅读建议**：如果你只时间读一节，读「熔断与限流」——这是生产环境最高频的需求。如果你要做混沌工程，直跳「故障注入」。

---

## 前置准备

本文使用以下示例应用，确保你已完成第 33 篇的 Istio 安装：

```bash
# 确认 Istio 已安装
istioctl version
kubectl get pods -n istio-system

# 部署示例应用（Book Info 或自定义服务）
kubectl create ns production
kubectl label namespace production istio-injection=enabled

# 部署三个版本的产品服务
cat <<'EOF' | kubectl apply -n production -f -
apiVersion: apps/v1
kind: Deployment
metadata:
  name: product-v1
spec:
  replicas: 2
  selector:
    matchLabels:
      app: product
      version: v1
  template:
    metadata:
      labels:
        app: product
        version: v1
    spec:
      containers:
      - name: product
        image: istio/examples-bookinfo-productpage:1.18.0
        ports:
        - containerPort: 9080
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: product-v2
spec:
  replicas: 1
  selector:
    matchLabels:
      app: product
      version: v2
  template:
    metadata:
      labels:
        app: product
        version: v2
    spec:
      containers:
      - name: product
        image: istio/examples-bookinfo-productpage:1.18.0
        ports:
        - containerPort: 9080
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: product-v3
spec:
  replicas: 1
  selector:
    matchLabels:
      app: product
      version: v3
  template:
    metadata:
      labels:
        app: product
        version: v3
    spec:
      containers:
      - name: product
        image: istio/examples-bookinfo-productpage:1.18.0
        ports:
        - containerPort: 9080
---
apiVersion: v1
kind: Service
metadata:
  name: product
spec:
  selector:
    app: product  # 匹配所有版本
  ports:
  - port: 9080
    targetPort: 9080
EOF
```

三个版本的 Deployment 共用一个 Service（`selector: app=product`），Istio 通过 Pod label 中的 `version` 区分版本。这是后续所有流量管理的基础。

---

## 一、流量拆分进阶

流量拆分是 Istio 最常用的能力。上一篇我们做了基础的金丝雀发布（90% v1 + 10% v2），本节深入更复杂的路由场景。

### 1.1 流量管理的两个核心 CRD

先明确 Istio 流量管理的两个核心资源类型：

| CRD | 作用 | 类比 |
|-----|------|------|
| **VirtualService** | 定义流量**怎么路由**——匹配什么条件、发到哪、各占多少比例 | 导航地图：指定路线 |
| **DestinationRule** | 定义到目标后的**策略**——负载均衡方式、连接池、熔断规则 | 派送策略：选哪个快递员 |

```
请求流入
  │
  ↓
┌─────────────────────────────┐
│     VirtualService          │
│  匹配条件 → 路由到目标       │
│  - 按路径: /api/pay → pay   │
│  - 按头: gold → v2          │
│  - 按权重: 90% v1, 10% v2  │
└──────────┬──────────────────┘
           │
           ↓
┌─────────────────────────────┐
│     DestinationRule         │
│  到目标后的策略              │
│  - subset: v1, v2, v3       │
│  - 负载均衡: ROUND_ROBIN     │
│  - 连接池: maxConnections    │
│  - 熔断: outlierDetection   │
└─────────────────────────────┘
```

> 💡 **关键理解**：VirtualService 定义"去哪"，DestinationRule 定义"到了之后怎么选"。两者配合使用。

### 1.2 基于版本的权重路由（回顾 + 进阶）

#### 场景：三版本灰度发布

v1 是稳定版，v2 是候选版，v3 是实验版。你要把流量分成 **80% v1 + 15% v2 + 5% v3**。

首先用 DestinationRule 定义三个 subset：

```yaml
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: product-dr
  namespace: production
spec:
  host: product  # 目标 Service 名
  subsets:
  - name: v1
    labels:
      version: v1  # 匹配 Pod label
  - name: v2
    labels:
      version: v2
  - name: v3
    labels:
      version: v3
  trafficPolicy:
    loadBalancer:
      simple: ROUND_ROBIN  # 默认负载均衡策略
```

然后 VirtualService 控制权重：

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: product-vs
  namespace: production
spec:
  hosts:
  - product  # 目标 Service
  http:
  - name: "canary-routing"
    route:
    - destination:
        host: product
        subset: v1  # 引用 DestinationRule 的 subset
      weight: 80
    - destination:
        host: product
        subset: v2
      weight: 15
    - destination:
        host: product
        subset: v3
      weight: 5
```

> ⚠️ **注意**：所有 route 的 weight 之和必须等于 100。

验证路由效果：

```bash
# 发送 100 个请求，观察版本分布
for i in $(seq 1 100); do
  kubectl exec -it deploy/sleep -c sleep -- curl -s product:9080 | grep -o 'version=[a-z0-9]*'
done | sort | uniq -c

# 期望输出（大致比例）：
# 80 version=v1
# 15 version=v2
#  5 version=v3
```

#### 权重切换操作流程

灰度发布的实际操作就是改 weight，然后 apply：

```bash
# 从 80/15/5 → 50/40/10
# 修改 VirtualService 的 weight 后重新 apply
kubectl apply -f product-vs.yaml

# 或者直接 patch
kubectl patch virtualservice product-vs -n production --type='json' \
  -p='[{"op":"replace","path":"/spec/http/0/route/0/weight","value":50},
       {"op":"replace","path":"/spec/http/0/route/1/weight","value":40},
       {"op":"replace","path":"/spec/http/0/route/2/weight","value":10}]'

# 最终全量到 v2：100/0/0
# 然后清理旧版本 Deployment
kubectl scale deploy product-v1 -n production --replicas=0
```

### 1.3 基于请求头的路由

#### 场景：按用户特征路由

产品经理说："内部测试人员（header 中 `x-user-group: internal`）走 v2 新版本，普通用户走 v1。"

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: product-header-routing
  namespace: production
spec:
  hosts:
  - product
  http:
  # 规则 1：匹配内部测试用户 → v2
  - name: "internal-users"
    match:
    - headers:
        x-user-group:
          exact: "internal"  # 精确匹配
    route:
    - destination:
        host: product
        subset: v2
  # 规则 2：移动端用户 → v3（实验性移动端体验）
  - name: "mobile-users"
    match:
    - headers:
        x-platform:
          regex: "iOS|Android"  # 正则匹配
    route:
    - destination:
        host: product
        subset: v3
  # 规则 3：默认路由 → v1
  - name: "default-route"
    route:
    - destination:
        host: product
        subset: v1
      weight: 100
```

> 💡 **规则求值顺序**：VirtualService 中 `http` 数组的顺序就是匹配优先级。**第一个匹配成功的规则生效**，后续规则不再求值。所以把最具体的规则放前面，默认路由放最后。

测试基于 header 的路由：

```bash
# 普通用户 → v1
kubectl exec deploy/sleep -c sleep -- curl -s product:9080

# 内部测试用户 → v2
kubectl exec deploy/sleep -c sleep -- curl -s -H "x-user-group: internal" product:9080

# 移动端用户 → v3
kubectl exec deploy/sleep -c sleep -- curl -s -H "x-platform: iOS" product:9080
```

#### 常用的 match 条件

| 匹配维度 | 字段 | 说明 | 示例 |
|----------|------|------|------|
| **URI** | `uri.path` | 精确路径匹配 | `/api/v1/products` |
| **URI 前缀** | `uri.prefix` | 前缀匹配 | `/api` |
| **URI 正则** | `uri.regex` | 正则匹配 | `/api/v[0-9]+/.*` |
| **Header** | `headers.xxx` | 请求头匹配 | `x-user-group: internal` |
| **Method** | `method` | HTTP 方法 | `GET`、`POST` |
| **端口** | `port` | 目标端口 | `9080` |
| **查询参数** | `queryParams.xxx` | URL 参数 | `debug: true` |

### 1.4 基于路径前缀的路由

#### 场景：API 网关式路由

一个典型的微服务系统，不同路径路由到不同后端服务：

```
                    ┌──────────────────────────────┐
                    │        VirtualService         │
                    │     /product  → product-svc   │
                    │     /order    → order-svc     │
                    │     /payment  → payment-svc   │
                    │     /review   → review-svc    │
                    │     *         → default-svc   │
                    └──────────────────────────────┘
```

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: api-gateway-routing
  namespace: production
spec:
  hosts:
  - api-gateway  # 外部入口或内部 gateway
  gateways:
  - mesh  # 仅网格内部生效（mesh 是保留字，表示所有 Istio Sidecar）
  http:
  # /product/* → product 服务
  - name: "product-route"
    match:
    - uri:
        prefix: "/product"
    rewrite:
      uri: "/"  # 重写路径：去掉 /product 前缀
    route:
    - destination:
        host: product
        port:
          number: 9080

  # /order/* → order 服务
  - name: "order-route"
    match:
    - uri:
        prefix: "/order"
    rewrite:
      uri: "/"
    route:
    - destination:
        host: order
        port:
          number: 9080

  # /payment/* → payment 服务，超时 3 秒
  - name: "payment-route"
    match:
    - uri:
        prefix: "/payment"
    rewrite:
      uri: "/"
    timeout: "3s"  # ⚠️ 支付服务超时配置
    route:
    - destination:
        host: payment
        port:
          number: 9080

  # 默认路由 → 404 服务或前端
  - name: "default-route"
    route:
    - destination:
        host: frontend
        port:
          number: 80
```

> 💡 **路径重写**：`rewrite.uri` 可以去掉路径前缀。比如外部请求 `/product/detail`，重写成 `/detail` 再发给后端。后端服务不需要感知 `/product` 前缀。

#### 在每个路由上配置不同的策略

注意上面 payment 路由的 `timeout: "3s"`——Istio 允许在**每条路由规则**上设置独立的超时、重试和故障注入策略：

```yaml
  # 支付路由：严格超时 + 有限重试
  - name: "payment-route"
    match:
    - uri:
        prefix: "/payment"
    route:
    - destination:
        host: payment
    timeout: "3s"          # ⏱️ 整体超时 3 秒（包含重试时间）
    retries:
      attempts: 1            # 只允许 1 次重试（支付不能重复！）
      perTryTimeout: "2s"    # 每次尝试超时 2 秒
      retryOn: "5xx"         # 只在 5xx 错误时重试

  # 商品浏览路由：宽松超时 + 多次重试
  - name: "product-route"
    match:
    - uri:
        prefix: "/product"
    route:
    - destination:
        host: product
    timeout: "10s"
    retries:
      attempts: 3
      perTryTimeout: "2s"
      retryOn: "gateway-error,connect-failure,refused-stream"
```

**为什么支付服务只允许重试 1 次？** 因为支付是幂等敏感操作——重复请求可能导致重复扣款。生产环境中支付服务应该实现幂等 token，Istio 层面的重试策略是额外的安全网。

### 1.5 流量镜像实战

#### 场景：零风险验证新版本

v3 刚开发完，你想用**真实的生产流量去测试它**，但不影响任何真实用户。

**流量镜像（Traffic Mirroring）** 是终极方案：Envoy 把每条请求复制一份发给 v3，v3 的响应被丢弃。用户只看到 v1 的响应，v3 就像一个影子。

```
用户请求 ──→ Envoy ──→ v1（主流量）──→ 响应给用户
                │
                └──→ v3（镜像流量）──→ 响应被丢弃
                     ↑
                  真实流量但无影响
```

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: product-mirror
  namespace: production
spec:
  hosts:
  - product
  http:
  - name: "mirror-to-v3"
    route:
    - destination:
        host: product
        subset: v1
      weight: 100  # 主流量全部走 v1
    mirror:         # 🔑 镜像流量到 v3
      host: product
      subset: v3
    mirror_percentage:
      value: 100.0  # 镜像 100% 的流量（可以调低，比如 10%）
```

验证镜像效果：

```bash
# 查看 v3 的日志，确认收到了镜像请求
kubectl logs -l app=product,version=v3 -n production --tail=20

# 查看 v1 的日志，确认主流量正常
kubectl logs -l app=product,version=v1 -n production --tail=20
```

> ⚠️ **镜像注意事项**：
> 1. 镜像请求的响应被忽略，不会影响用户
> 2. 镜像请求会带 `x-envoy-mirror` header，后端可以识别
> 3. 如果镜像服务有数据库写入操作，注意**数据污染**问题——建议镜像请求使用独立的数据库或 mock 数据

### 1.6 流量拆分全景图

```
┌──────────── 请求进入 ────────────┐
│                                  │
│  ┌─── match ────────────────┐    │
│  │ headers.x-user=internal? │    │
│  └───────┬──────────────────┘    │
│     Yes  │  No                   │
│     ┌────┘  └──────────┐         │
│     ↓                   ↓         │
│  subset=v2         ┌─ match ──┐  │
│                │ /payment  │  │
│                │ prefix?   │  │
│                └───┬───────┘  │
│               Yes  │   No     │
│              ┌─────┘   └────┐  │
│              ↓              ↓  │
│          payment-svc     ┌─ weight ─┐
│          timeout=3s   │ 80% v1    │
│          retry=1      │ 15% v2    │
│                        │  5% v3    │
│                        └──────────┘
│                              │
│                    ┌─── mirror ───┐
│                    │ copy → v3    │
│                    │ (shadow)     │
│                    └──────────────┘
└──────────────────────────────────┘
```

---

### 1.7 VirtualService 的 match 优先级详解

很多初学者在配置多条路由规则时会被优先级绕晕。这里系统地讲清楚。

Istio 的 `http` 数组是**有序的**，匹配逻辑类似 switch-case：

```yaml
http:
# 规则 A：最具体
- name: "rule-a"
  match:
  - headers:
      x-user-group:
        exact: "internal"
      uri:
        prefix: "/admin"
  route: [...]

# 规则 B：中等具体
- name: "rule-b"
  match:
  - headers:
      x-user-group:
        exact: "internal"
  route: [...]

# 规则 C：默认（无 match = 匹配所有）
- name: "rule-c"
  route: [...]
```

匹配逻辑：
```
请求进入 → 遍历 http 数组
  ├─ 规则 A 的所有 match 条件都满足？→ Yes → 执行 A，停止
  │                                   → No → 继续
  ├─ 规则 B 的所有 match 条件都满足？→ Yes → 执行 B，停止
  │                                   → No → 继续
  └─ 规则 C（无 match）→ 总是匹配 → 执行 C
```

> ⚠️ **常见错误**：把默认路由放在第一条。这样所有请求都会匹配第一条，后续规则永远不会执行。

**正确做法**：
1. 最具体的规则放最前面
2. 最通用的规则放最后面
3. 如果没有无 match 的规则，不匹配任何规则的请求会走 K8s Service 的默认轮询

#### match 中的 `exact` vs `prefix` vs `regex`

```yaml
match:
- uri:
    # 三选一
    exact: "/api/v1/products"     # 精确匹配：只有这个路径
    prefix: "/api/v1"              # 前缀匹配：/api/v1/* 都行
    regex: "/api/v[0-9]+/.*"      # 正则匹配：/api/v1/、/api/v2/ 都行
```

性能提示：`exact` 最快，`prefix` 次之，`regex` 最慢。能用 `exact` 或 `prefix` 就别用 `regex`。

### 1.8 跨服务流量管理

实际场景中，流量管理往往涉及多个服务的协作。举个例子：

```
用户请求 → API Gateway → 产品服务 → 评论服务
                       → 推荐服务
                       → 库存服务
```

你需要为每个服务配置独立的 VirtualService：

```yaml
# product 服务的 VirtualService
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: product-vs
  namespace: production
spec:
  hosts: ["product"]
  http:
  - route:
    - destination:
        host: product
        subset: v1
      weight: 90
    - destination:
        host: product
        subset: v2
      weight: 10
    timeout: "5s"
    retries:
      attempts: 3
---
# review 服务的 VirtualService
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: review-vs
  namespace: production
spec:
  hosts: ["review"]
  http:
  - route:
    - destination:
        host: review
        subset: v1
    timeout: "2s"  # 评论服务超时设短一些，挂了不影响主流程
    retries:
      attempts: 2
      retryOn: "5xx,reset"
```

> 💡 **超时层级**：如果一个请求路径是 Gateway → product → review，那么各层的超时会叠加。假设 Gateway 超时 10s，product 超时 5s，review 超时 2s。当 review 超时 2s 后返回错误，product 可以选择重试或降级，只要总时间不超过 Gateway 的 10s 限制。

---

## 二、熔断与限流

流量拆分解决了"请求往哪走"的问题。但生产环境更头疼的问题是：**后端扛不住了怎么办？**

熔断（Circuit Breaking）的核心思想：**快速失败，优于慢速等待**。当一个服务实例持续返回错误或超时，Envoy 会暂时将它从负载均衡池中剔除，让流量集中到健康的实例上。

### 2.1 连接池配置：DestinationRule 的 trafficPolicy

#### 场景：限制对下游服务的并发连接

你的订单服务调用支付服务，平时风平浪静。大促时支付服务处理变慢，订单服务的请求堆积，连接池被打满，最终两个服务一起雪崩。

**防护策略**：限制每个 Envoy 到支付服务的**最大连接数**和**最大挂起请求数**。

```yaml
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: payment-circuit-breaker
  namespace: production
spec:
  host: payment
  trafficPolicy:
    connectionPool:
      tcp:
        maxConnections: 50         # 🔑 最大 TCP 连接数（默认无限）
      http:
        http1MaxPendingRequests: 20  # 🔑 最大等待队列（HTTP/1.1，默认无限）
        maxRequestsPerConnection: 10 # 每个连接最大请求数（用完关连接，防粘连）
        maxRetries: 1                # 最大重试次数（防止重试风暴）
        http2MaxRequests: 100        # HTTP/2 最大并发请求
        idleTimeout: "30s"           # 空闲连接超时
    loadBalancer:
      simple: LEAST_REQUEST  # 负载均衡策略：最少连接数（比 ROUND_ROBIN 更适合负载不均的场景）
  subsets:
  - name: v1
    labels:
      version: v1
  - name: v2
    labels:
      version: v2
```

各参数的含义：

| 参数 | 默认值 | 推荐值 | 说明 |
|------|--------|--------|------|
| `maxConnections` | 2³²-1（无限） | 50-200 | 单个 Envoy 到目标服务的最大 TCP 连接数 |
| `http1MaxPendingRequests` | 2³²-1 | 10-50 | HTTP/1.1 等待队列长度。超过后返回 503 |
| `maxRequestsPerConnection` | 无限 | 10 | 达到后关闭连接，防止长连接占用 |
| `maxRetries` | 2³²-1 | 1-2 | 限制重试次数，**防止重试风暴** |
| `idleTimeout` | 1h | 30s | 空闲连接回收时间 |

> 💡 **连接池是"每 Envoy"的**：如果有 10 个 Pod 调用 payment，每个 Envoy 最大 50 连接，理论上 payment 可能收到 10×50=500 条连接。这不是全局限制。

验证连接池效果：

```bash
# 启动 50 个并发请求，观察行为
kubectl exec deploy/sleep -c sleep -- bash -c \
  'for i in $(seq 1 100); do curl -s -o /dev/null -w "%{http_code}\n" payment:9080 & done; wait'

# 超过 maxConnections 的请求会收到 503
# 日志中可以看到：upstream overflow
```

### 2.2 outlierDetection：自动熔断异常实例

连接池限制了总量，但如果有某个 Pod 持续返回 500 怎么办？不能让流量继续打到它。

**outlierDetection**（异常检测）让 Envoy 自动监控每个实例的健康状况，发现问题就自动剔除。

#### 场景：支付服务中某个 Pod 异常

假设 payment 有 3 个 Pod，其中 1 个因为内存泄漏开始返回 500。outlierDetection 配置如下：

```yaml
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: payment-outlier-detection
  namespace: production
spec:
  host: payment
  trafficPolicy:
    connectionPool:
      tcp:
        maxConnections: 50
      http:
        http1MaxPendingRequests: 20
        maxRetries: 1
    # 🔑 异常检测 / 熔断配置
    outlierDetection:
      consecutive5xxErrors: 5      # 连续 5 次 5xx 错误 → 标记为异常
      interval: "10s"              # 每 10 秒检测一次
      baseEjectionTime: "30s"      # 基础驱逐时间 30 秒（实际 = baseEjectionTime × 被驱逐次数）
      maxEjectionPercent: 50       # 最多驱逐 50% 的实例（防止全部被驱逐导致无可用实例）
      minHealthPercent: 50         # 当健康实例低于 50% 时，停止驱逐
```

完整配置说明：

```yaml
outlierDetection:
  consecutive5xxErrors: 5       # 连续 N 次 5xx → 触发熔断（也可用 consecutiveGatewayErrors）
  consecutiveGatewayErrors: 0   # 连续 N 次 gateway error（502/503/504）→ 触发熔断
  interval: "10s"               # 检测间隔
  baseEjectionTime: "30s"       # 基础驱逐时长。第 N 次被驱逐时，时长 = N × baseEjectionTime
  maxEjectionPercent: 50        # 最多驱逐实例百分比（默认 10%）
  minHealthPercent: 50          # 最少健康实例百分比。低于此值时停止驱逐
  splitExternalLocalOriginErrors: false  # 是否区分本地错误和远端错误
```

#### 熔断生命周期

```
正常状态                异常检测中              被驱逐（熔断）
    │                      │                       │
    │  连续 5 次 5xx       │  满足条件             │  30 秒后
    ├─────────────────────→├──────────────────────→├────────────────>
    │                      │                       │  恢复检测
    │                      │                       │
    │                      │                       │  如果再次 5xx
    │                      │                       │  → 驱逐时间翻倍
    │                      │                       │  （60 秒）
```

> 💡 **驱逐时间递增机制**：`baseEjectionTime` 是基础值，实际驱逐时间 = 被驱逐次数 × baseEjectionTime。如果同一个实例反复被驱逐，每次的驱逐时间会递增（30s → 60s → 90s...）。这是一种**渐进式保护**机制。

#### 验证熔断效果

```bash
# 先确认 payment 的 Pod 数量
kubectl get pods -l app=payment -n production -o wide

# 手动制造故障（向某个 Pod 注入错误）
# 方法 1：直接修改某个 Pod 的响应
kubectl exec -it <payment-pod-2> -c payment -- \
  curl -X POST localhost:9080/break

# 方法 2：用 fault injection（见下一节）

# 观察熔断状态
# 用 istioctl 查看 Envoy 的集群状态
istioctl proxy-config cluster deploy/sleep -n production \
  --fqdn product.production.svc.cluster.local -o json \
  | jq '.stats'
```

### 2.3 全局限流：EnvoyFilter + Envoy Rate Limit

outlierDetection 是**分布式**的——每个 Envoy 独立判断。如果需要**全局**的 QPS 限制（比如整个集群对 payment 服务的调用不超过 1000 QPS），需要额外的全局限流组件。

> ⚠️ **全局限流是 Istio 中最复杂的配置之一**，需要部署独立的 Rate Limit Service。如果你只是想限制单个 Envoy 的并发，用连接池就够了。以下是一个完整可运行的全局限流配置。

#### 第 1 步：部署 Rate Limit Service

```yaml
---
# 1. Redis（存储限流计数器）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis
  namespace: istio-system
spec:
  replicas: 1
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
        image: redis:7-alpine
        ports:
        - containerPort: 6379
---
apiVersion: v1
kind: Service
metadata:
  name: redis
  namespace: istio-system
spec:
  selector:
    app: redis
  ports:
  - port: 6379
---
# 2. Envoy Rate Limit Service
apiVersion: v1
kind: ConfigMap
metadata:
  name: ratelimit-config
  namespace: istio-system
data:
  config.yaml: |
    domain: product-ratelimit
    descriptors:
    - key: PATH
      value: "/checkout"
      rate_limit:
        unit: minute
        requests_per_unit: 100   # ⚠️ /checkout 路径每分钟限 100 次
    - key: PATH
      rate_limit:
        unit: second
        requests_per_unit: 500   # 全局每秒限 500 次
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ratelimit
  namespace: istio-system
spec:
  replicas: 2
  selector:
    matchLabels:
      app: ratelimit
  template:
    metadata:
      labels:
        app: ratelimit
    spec:
      containers:
      - name: ratelimit
        image: envoyproxy/ratelimit:latest
        ports:
        - containerPort: 8080
        - containerPort: 8081
        env:
        - name: REDIS_SOCKET_TYPE
          value: tcp
        - name: REDIS_URL
          value: redis:6379
        - name: RUNTIME_ROOT
          value: /data
        - name: RUNTIME_SUBDIRECTORY
          value: ratelimit
        - name: LOG_LEVEL
          value: info
        volumeMounts:
        - name: config
          mountPath: /data/ratelimit/config
      volumes:
      - name: config
        configMap:
          name: ratelimit-config
---
apiVersion: v1
kind: Service
metadata:
  name: ratelimit
  namespace: istio-system
spec:
  selector:
    app: ratelimit
  ports:
  - name: grpc
    port: 8081  # gRPC 接口（Envoy 用这个）
    targetPort: 8081
  - name: http
    port: 8080  # HTTP 接口（调试用）
    targetPort: 8080
```

#### 第 2 步：配置 EnvoyFilter（告诉 Envoy 调用 Rate Limit Service）

```yaml
apiVersion: networking.istio.io/v1alpha3
kind: EnvoyFilter
metadata:
  name: ratelimit-filter
  namespace: istio-system
spec:
  workloadSelector:
    labels:
      istio: ingressgateway  # 应用到 Ingress Gateway
  configPatches:
  # 配置 Rate Limit Service 连接
  - applyTo: NETWORK_FILTER
    match:
      context: GATEWAY
      listener:
        filterChain:
          filter:
            name: "envoy.filters.network.http_connection_manager"
    patch:
      operation: MERGE
      value:
        name: envoy.filters.network.http_connection_manager
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
          rds:
            route_config_name: "default"
          http_filters:
          - name: envoy.filters.http.ratelimit
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.ratelimit.v3.RateLimit
              domain: product-ratelimit  # 与 ConfigMap 中的 domain 对应
              request_type: both
              failure_mode_deny: false   # Rate Limit Service 挂了不阻断流量
              rate_limit_service:
                transport_api_version: V3
                grpc_service:
                  envoy_grpc:
                    cluster_name: rate_limit_cluster
                  timeout: "0.25s"
          - name: envoy.filters.http.router
  # 配置 Rate Limit Service 的 Cluster
  - applyTo: CLUSTER
    match:
      context: GATEWAY
    patch:
      operation: ADD
      value:
        name: rate_limit_cluster
        type: STRICT_DNS
        connect_timeout: "0.25s"
        lb_policy: ROUND_ROBIN
        http2_protocol_options: {}
        load_assignment:
          cluster_name: rate_limit_cluster
          endpoints:
          - lb_endpoints:
            - endpoint:
                address:
                  socket_address:
                    address: ratelimit.istio-system.svc.cluster.local
                    port_value: 8081
```

#### 第 3 步：在 VirtualService 中添加 rate_limits 配置

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: product-with-ratelimit
  namespace: production
spec:
  hosts:
  - "*"
  gateways:
  - product-gateway
  http:
  - name: "product"
    match:
    - uri:
        prefix: "/"
    route:
    - destination:
        host: product
        port:
          number: 9080
    # 🔑 告诉 Envoy 按 PATH 维度限流
    rate_limits:
    - actions:
      - request_headers:
          header_name: ":path"
          descriptor_key: "PATH"
```

验证限流效果：

```bash
# 快速发送 200 个请求（1 分钟内超过 100 的限制）
for i in $(seq 1 200); do
  curl -s -o /dev/null -w "%{http_code} " https://your-gateway/product
done

# 前 100 个返回 200，之后返回 429 (Too Many Requests)
```

> 💡 **限流策略建议**：
> - **秒杀场景**：按秒限流，拒绝多余流量，前端展示"排队中"
> - **API 保护**：按分钟限流，平滑突发流量
> - **租户隔离**：按 `x-tenant-id` header 限流，每个租户独立配额

### 2.4 熔断 vs 限流 vs 重试的关系

这三个概念容易混淆，一张表说清楚：

| 机制 | 解决什么问题 | 配置位置 | 作用范围 |
|------|-------------|----------|----------|
| **连接池** | 防止连接堆积 | DestinationRule | 单个 Envoy |
| **熔断** | 剔除异常实例 | DestinationRule | 单个 Envoy |
| **限流** | 控制 QPS 上限 | EnvoyFilter + RateLimitService | 全局（集群级） |
| **重试** | 处理临时故障 | VirtualService | 单次请求 |
| **超时** | 防止长时间等待 | VirtualService | 单次请求 |

它们的协作关系：

```
请求 → ┌─ 限流（全局）─→ 超过配额？→ 429 拒绝
       │
       ├─ 连接池（Envoy）─→ 连接满？→ 503 排队/拒绝
       │
       ├─ 路由到实例 ─→ 实例被熔断？→ 跳过该实例
       │
       ├─ 发送请求 ─→ 超时？→ 重试
       │
       └─ 重试次数用完？→ 返回错误
```

---

### 2.5 雪崩效应与防护策略

为什么需要这么多层防护？因为微服务最怕的就是**雪崩效应**（Cascading Failure）：

```
正常状态：
  用户 → Gateway → product(2ms) → review(5ms) → 返回
  总耗时：~10ms ✅

异常开始（review 变慢）：
  用户 → Gateway → product(2ms) → review(5000ms) → 返回
  总耗时：~5002ms ⚠️
  连锁反应：product 中的请求线程被阻塞，等待 review 返回

雪崩（连接池耗尽）：
  大量请求堆积在 product 等待 review →
  product 的线程池耗尽 →
  product 无法处理新请求 →
  Gateway 调用 product 也超时 →
  整条链路崩溃 ❌
```

防护策略分层：

```
 ┌─ Gateway 层 ─────────────────────────────────────┐
 │  • 全局限流（防猝发流量冲爆系统）                     │
 │  • 超时 10s（防外层请求无限等待）                     │
 └──────────────────────────────────────────────────┘
 ┌─ product 层 ─────────────────────────────────────┐
 │  • 到 review 的连接池 max=20（防线程耗尽）          │
 │  • 超时 3s + 重试 2 次（容错临时故障）              │
 │  • outlierDetection（剔除异常 review 实例）        │
 └──────────────────────────────────────────────────┘
 ┌─ review 层 ──────────────────────────────────────┐
 │  • 到 DB 的连接池（防 DB 连接耗尽）               │
 │  • 自身 Pod 健康检查（自动重启挂掉的实例）        │
 └──────────────────────────────────────────────────┘
```

每一层都有独立的防护策略，形成**纵深防御**。单层防护不够，多层配合才能抵御复杂的故障场景。

---

## 三、故障注入与混沌测试

在正常运行的系统中，你想验证：如果支付服务延迟 5 秒，你的系统会怎样？

传统做法：登录到 Pod，执行 `tc netem delay 5s` 或修改代码模拟延迟。

Istio 的做法：**一条 VirtualService 配置搞定**。

### 3.1 延迟注入（HTTPDelay）

#### 场景：模拟支付服务网络延迟

你想测试：当 payment 服务响应慢（延迟 5 秒）时，订单页面是否能正确显示"支付处理中"。

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: payment-delay-inject
  namespace: production
spec:
  hosts:
  - payment
  http:
  # 规则 1：仅对测试用户的请求注入延迟
  - name: "inject-delay-for-test"
    match:
    - headers:
        x-user-group:
          exact: "internal"  # 只影响测试流量
    fault:
      delay:
        percentage:
          value: 100.0   # 100% 的匹配请求都注入延迟
        fixedDelay: "5s"  # 🔑 固定延迟 5 秒
    route:
    - destination:
        host: payment
        subset: v1
  # 规则 2：正常流量不注入
  - name: "default"
    route:
    - destination:
        host: payment
        subset: v1
```

验证延迟注入：

```bash
# 普通用户：正常响应
time kubectl exec deploy/sleep -c sleep -- curl -s -o /dev/null -w "%{http_code}" payment:9080
# 期望：< 1 秒

# 测试用户：延迟 5 秒
time kubectl exec deploy/sleep -c sleep -- \
  curl -s -o /dev/null -w "%{http_code}" -H "x-user-group: internal" payment:9080
# 期望：约 5 秒
```

> ⚠️ **故障注入只影响匹配的流量**。上面的配置中，只有带 `x-user-group: internal` header 的请求才会被注入延迟，生产用户完全不受影响。这是 Istio 故障注入的核心优势——**精准控制影响范围**。

#### 故障注入 + 超时 + 重试的协作

延迟注入单独使用意义不大，它的价值在于**配合超时和重试策略**，验证系统的容错行为：

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: payment-chaos-test
  namespace: production
spec:
  hosts:
  - payment
  http:
  - name: "chaos-test"
    match:
    - headers:
        x-chaos-test:
          exact: "true"
    fault:
      delay:
        percentage:
          value: 50.0    # 只对 50% 的请求注入延迟（模拟部分实例慢）
        fixedDelay: "8s"  # 延迟 8 秒（超过下面的 timeout）
    timeout: "3s"        # ⏱️ 超时 3 秒
    retries:
      attempts: 2          # 重试 2 次
      perTryTimeout: "3s"
      retryOn: "gateway-error,connect-failure,refused-stream"
    route:
    - destination:
        host: payment
        subset: v1
```

这段配置的含义：

1. 50% 的测试请求被延迟 8 秒
2. 3 秒后超时触发 → 重试
3. 重试时有 50% 概率再次遇到延迟 → 可能再次超时
4. 重试 2 次后放弃 → 返回 503

这就是一个真实的混沌测试场景：**验证在部分请求超时的情况下，客户端能否正确降级**。

### 3.2 错误注入（HTTPAbort）

#### 场景：模拟支付服务崩溃

你想验证：当支付服务返回 500 时，商品页是否显示"支付暂时不可用"的降级 UI。

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: payment-abort-inject
  namespace: production
spec:
  hosts:
  - payment
  http:
  - name: "inject-500-for-test"
    match:
    - headers:
        x-user-group:
          exact: "internal"
    fault:
      abort:
        percentage:
          value: 100.0    # 100% 返回错误
        httpStatus: 500     # 🔑 返回 500
        percentageError: 100
    route:
    - destination:
        host: payment
        subset: v1
```

更精细的控制——模拟 30% 的请求失败（接近真实的部分故障场景）：

```yaml
    fault:
      abort:
        percentage:
          value: 30.0     # 30% 的请求返回 500
        httpStatus: 500
```

常见的错误注入场景：

| HTTP Status | 模拟场景 | 预期系统行为 |
|-------------|---------|-------------|
| **500** | 服务内部错误 | 降级处理，显示友好错误页 |
| **503** | 服务不可用 | 切换到备份服务或缓存 |
| **429** | 限流触发 | 客户端退避重试（exponential backoff）|
| **502** | 网关错误 | 重试或切换网关 |

### 3.3 组合故障：延迟 + 错误

更真实的故障场景通常是**延迟和错误并存**：

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: payment-combined-fault
  namespace: production
spec:
  hosts:
  - payment
  http:
  - name: "combined-chaos"
    match:
    - headers:
        x-chaos-test:
          exact: "true"
    # 🔑 延迟优先于错误执行
    fault:
      delay:
        percentage:
          value: 30.0     # 30% 的请求先延迟 2 秒
        fixedDelay: "2s"
      abort:
        percentage:
          value: 20.0     # 在延迟的请求中，20% 再返回 503
        httpStatus: 503
    timeout: "5s"
    retries:
      attempts: 2
      perTryTimeout: "3s"
      retryOn: "5xx,reset,connect-failure"
    route:
    - destination:
        host: payment
        subset: v1
```

> 💡 **fault 执行顺序**：当一个 http 规则同时配置了 delay 和 abort 时，**delay 先执行**，然后再判断是否 abort。如果 abort 的 percentage 是 20%，是在已经 delay 的请求中再取 20%。

### 3.4 混沌测试实战清单

基于故障注入，你可以构建一套完整的混沌测试流程：

```
混沌测试流程
├── 1. 定义稳态指标（SLI）
│   ├── P99 延迟 < 500ms
│   └── 错误率 < 1%
├── 2. 注入故障
│   ├── 支付服务延迟 5s（delay fault）
│   ├── 商品服务 10% 503（abort fault）
│   └── 数据库网络抖动（delay + abort 组合）
├── 3. 监控系统行为
│   ├── 用户端是否正常降级？
│   ├── 重试是否生效？
│   ├── 熔断是否触发？
│   └── 链路追踪是否清晰？
├── 4. 验证恢复能力
│   ├── 撤销故障注入后多久恢复？
│   └── 是否有级联故障？
└── 5. 记录和改进
    ├── 发现的瓶颈和弱点
    └── 修复方案和验证
```

混沌测试的 YAML 模板（可直接用于 CI/CD pipeline）：

```yaml
# chaos-test.yaml - 用于自动化混沌测试流水线
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: chaos-suite
  namespace: production
spec:
  hosts:
  - payment
  http:
  - name: "payment-chaos"
    match:
    - headers:
        x-chaos-test:
          exact: "true"
    fault:
      delay:
        percentage:
          value: 50.0
        fixedDelay: "3s"
      abort:
        percentage:
          value: 10.0
        httpStatus: 503
    timeout: "5s"
    retries:
      attempts: 3
      perTryTimeout: "2s"
    route:
    - destination:
        host: payment
---
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: chaos-suite-product
  namespace: production
spec:
  hosts:
  - product
  http:
  - name: "product-chaos"
    match:
    - headers:
        x-chaos-test:
          exact: "true"
    fault:
      abort:
        percentage:
          value: 20.0
        httpStatus: 500
    route:
    - destination:
        host: product
```

CI/CD 中使用方式：

```bash
#!/bin/bash
# chaos-pipeline.sh
set -e

# 1. 注入故障
kubectl apply -f chaos-test.yaml

# 2. 运行测试
# 发送带 x-chaos-test: true header 的测试流量
pytest tests/e2e/test_payment_under_fault.py

# 3. 检查 SLI 指标
ERROR_RATE=$(curl -s prometheus:9090/api/v1/query \
  --data-urlencode 'query=rate(istio_requests_total{response_code=~"5..",destination_service="payment.production.svc.cluster.local"}[1m])' |
  jq -r '.data.result[0].value[1]')

echo "Error rate during chaos: $ERROR_RATE"
if (( $(echo "$ERROR_RATE > 0.01" | bc -l) )); then
  echo "❌ SLI violation: error rate > 1%"
  exit 1
fi

# 4. 清理故障注入
kubectl delete -f chaos-test.yaml

echo "✅ Chaos test passed"
```

---

## 四、网关入口配置

前面的章节主要讲网格内部的服务间通信（east-west 流量）。但外部用户怎么访问你的服务？这需要 Istio Ingress Gateway。

### 4.1 Istio Gateway vs Kubernetes Ingress

| 维度 | K8s Ingress | Istio Gateway |
|------|------------|---------------|
| **配置方式** | Ingress 资源 | Gateway + VirtualService |
| **协议支持** | HTTP/HTTPS | HTTP/HTTPS/TCP/UDP/gRPC/MongoDB |
| **高级路由** | 基本路径和主机路由 | header、权重、镜像、故障注入 |
| **TLS 管理** | 手动管理证书 | 自动 mTLS + cert-manager 集成 |
| **可观测性** | 依赖 Ingress Controller | 统一接入 Istio 可观测性栈 |

### 4.2 Gateway 配置

#### 场景：为电商系统配置外部入口

```yaml
apiVersion: networking.istio.io/v1beta1
kind: Gateway
metadata:
  name: ecommerce-gateway
  namespace: production
spec:
  selector:
    istio: ingressgateway  # 使用默认的 ingressgateway Pod
  servers:
  # HTTPS 服务
  - port:
      number: 443
      name: https
      protocol: HTTPS
    tls:
      mode: SIMPLE          # 🔑 单向 TLS（客户端验证服务端）
      credentialName: ecommerce-cert  # K8s Secret 名（包含 TLS 证书）
    hosts:
    - "shop.example.com"
    - "api.example.com"
  # HTTP 服务（重定向到 HTTPS）
  - port:
      number: 80
      name: http
      protocol: HTTP
    tls:
      httpsRedirect: true   # 🔑 自动 301 重定向到 HTTPS
    hosts:
    - "shop.example.com"
    - "api.example.com"
```

TLS 证书管理（使用 K8s Secret）：

```bash
# 方式 1：手动创建 TLS Secret
kubectl create secret tls ecommerce-cert \
  --cert=fullchain.pem \
  --key=privkey.pem \
  -n production

# 方式 2（推荐）：使用 cert-manager 自动管理
# 安装 cert-manager 后，创建 Certificate 资源
kubectl apply -f - <<EOF
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: ecommerce-cert
  namespace: production
spec:
  secretName: ecommerce-cert
  dnsNames:
  - shop.example.com
  - api.example.com
  issuerRef:
    name: letsencrypt-prod
    kind: ClusterIssuer
EOF
```

### 4.3 Gateway + VirtualService 配合

Gateway 只定义了入口监听，具体路由规则需要 VirtualService 配合：

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: ecommerce-routing
  namespace: production
spec:
  hosts:
  - "shop.example.com"
  - "api.example.com"
  gateways:
  - ecommerce-gateway      # 🔑 绑定到上面定义的 Gateway
  - mesh                   # 同时对网格内部生效（可选）
  http:
  # shop.example.com → 前端
  - name: "frontend"
    match:
    - uri:
        prefix: "/"
      authority:
        exact: "shop.example.com"  # 按域名区分
    route:
    - destination:
        host: frontend
        port:
          number: 80

  # api.example.com/product/* → 产品服务
  - name: "api-product"
    match:
    - uri:
        prefix: "/product"
      authority:
        exact: "api.example.com"
    rewrite:
      uri: "/"
    route:
    - destination:
        host: product
        port:
          number: 9080
    timeout: "5s"
    retries:
      attempts: 3
      perTryTimeout: "2s"

  # api.example.com/order/* → 订单服务
  - name: "api-order"
    match:
    - uri:
        prefix: "/order"
      authority:
        exact: "api.example.com"
    rewrite:
      uri: "/"
    route:
    - destination:
        host: order
        port:
          number: 9080
    timeout: "10s"
    retries:
      attempts: 2
```

### 4.4 流量路径全景

```
外部用户
    │
    ↓
┌──────────────────────────────────────────────┐
│           Istio Ingress Gateway              │
│  ┌──────────────────────────────────────┐    │
│  │  Listener: 443 (HTTPS)               │    │
│  │  TLS: ecommerce-cert                 │    │
│  │  hosts: shop/api.example.com         │    │
│  └──────────────┬───────────────────────┘    │
└─────────────────┼────────────────────────────┘
                  │
    ┌─────────────┴──────────────┐
    ↓                            ↓
 shop.example.com          api.example.com
    │                            │
    ↓                            ↓
 VirtualService             VirtualService
 ├ / → frontend             ├ /product → product-svc
 │                          ├ /order → order-svc
 │                          ├ /payment → payment-svc
 │                          └ /review → review-svc
 └ DestinationRule            │
   (subset/lb/cb)             └ DestinationRule
                                 (subset/lb/cb)
```

### 4.5 获取 Gateway 外部 IP

```bash
# 获取 Ingress Gateway 的外部 IP
kubectl get svc istio-ingressgateway -n istio-system

# 如果 EXTERNAL-IP 是 <pending>，说明你的集群不支持 LoadBalancer
# 可以使用 NodePort 或 port-forward
kubectl port-forward -n istio-system svc/istio-ingressgateway 8080:80

# 测试
curl -H "Host: shop.example.com" http://localhost:8080/
```

---

### 4.6 mTLS 内部网格入口

除了外部流量入口，Gateway 还可以用于网格内部的 mTLS 终止。默认情况下，Istio 会自动为网格内服务启用 mTLS。但如果某些旧服务不支持 mTLS，你可以用 DestinationRule 关闭：

```yaml
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: legacy-service
  namespace: production
spec:
  host: legacy-service
  trafficPolicy:
    tls:
      mode: DISABLE  # 关闭 mTLS（旧服务不支持）
```

mTLS 三种模式：

| 模式 | 说明 | 场景 |
|------|------|------|
| **DISABLE** | 关闭 mTLS | 旧服务不支持 TLS |
| **PERMISSIVE** | 同时接受加密和明文 | 迁移过渡期 |
| **STRICT** | 只接受加密 | 生产环境推荐 |

迁移到 Istio 的推荐流程：
```
1. 新服务加入网格 → PERMISSIVE 模式（新旧都能通信）
2. 逐步升级旧服务 → 继续保持 PERMISSIVE
3. 所有服务都支持 mTLS → 切换到 STRICT
```

---

## 五、排错实战

Istio 配置一旦复杂，出问题时排查难度不小。好在 Istio 提供了一套强大的诊断工具。

### 5.1 istioctl analyze：配置静态检查

`istioctl analyze` 是最常用的诊断命令，它会检查你集群中所有 Istio 配置的一致性和常见问题。

```bash
# 分析整个命名空间
istioctl analyze -n production

# 分析所有命名空间
istubectl analyze -A

# 输出示例：
# ✔ No validation issues found when analyzing namespace: production.
# ⚠ VirtualService product-vs references destination host product
#   that has no matching Service. This may lead to routing failures.
# ❌ DestinationRule product-dr references subset v3,
#   but no pods match the labels version=v3.
```

常见分析结果：

| 级别 | 说明 | 处理方式 |
|------|------|----------|
| **❌ Error** | 严重问题，必须修复 | 配置错误，流量会受影响 |
| **⚠️ Warning** | 潜在风险 | 可能导致非预期行为，建议修复 |
| **ℹ️ Info** | 提示信息 | 仅通知，非问题 |
| **✔ OK** | 一切正常 | 无需处理 |

```bash
# 分析特定资源
istioctl analyze product-vs.yaml -n production

# 输出 JSON 格式（方便脚本处理）
istioctl analyze -n production -o json
```

### 5.2 istioctl proxy-status：查看数据面同步状态

当 Envoy 没有收到最新配置时，`proxy-status` 可以快速发现问题。

```bash
# 查看所有 Sidecar 的同步状态
istioctl proxy-status

# 输出示例：
# NAME           NAMESPACE    CLUSTER   CDS        LDS        EDS        RDS        ECDS         ISTIOD                            VERSION
# product-v1...  production   Kubernetes SYNCED     SYNCED     SYNCED     SYNCED     ---          istiod-xxx-xxx                    1.18.0
# product-v2...  production   Kubernetes SYNCED     SYNCED     STALE      SYNCED     ---          istiod-xxx-xxx                    1.18.0
# sleep...       production   Kubernetes SYNCED     SYNCED     SYNCED     SYNCED     ---          istiod-xxx-xxx                    1.18.0
```

状态含义：

| 状态 | 说明 | 严重程度 |
|------|------|----------|
| **SYNCED** | 配置已同步 | ✅ 正常 |
| **NOT SENT** | Istiod 还没推送 | ⚠️ 可能正常（没有更新） |
| **STALE** | 配置过期，Envoy 没收到最新版本 | ❌ 需要排查 |
| **ERROR** | 同步出错 | ❌ 需要立即处理 |

如果看到 STALE：

```bash
# 查看某个 Pod 的详细配置同步状态
istioctl proxy-status product-v1-xxx.production

# 强制 Envoy 重新获取配置（重启 Sidecar）
kubectl exec -it product-v1-xxx -c istio-proxy -n production -- \
  curl -X POST localhost:15000/quitquitquit
```

### 5.3 istioctl proxy-config：查看 Envoy 实际配置

Envoy 收到的配置可能与你的期望不符。用 `proxy-config` 查看 Envoy 的真实配置。

```bash
# 查看集群（Cluster）配置
istioctl proxy-config cluster deploy/product-v1 -n production

# 查看路由（Route）配置
istioctl proxy-config route deploy/product-v1 -n production

# 查看监听器（Listener）配置
istubectl proxy-config listener deploy/product-v1 -n production

# 查看指定集群的详细信息（JSON 格式）
istioctl proxy-config cluster deploy/product-v1 -n production \
  --fqdn product.production.svc.cluster.local -o json
```

#### 关键排查命令

```bash
# 查看 Envoy 完整的 Listener 配置
istioctl proxy-config listener deploy/sleep -n production -o json | jq '.listeners[] | .name'

# 查看 Cluster 的 outlier/eject 状态
istioctl proxy-config cluster deploy/sleep -n production \
  --fqdn product.production.svc.cluster.local -o json \
  | jq '.loadAssignment.endpoints[].lbEndpoints[].healthStatus'

# 查看 Route 配置中实际的路由规则
istioctl proxy-config route deploy/sleep -n production -o json \
  | jq '.routeConfig[].virtualHosts[] | {name, domains, routes}'
```

### 5.4 istioctl proxy-log：调整 Envoy 日志级别

默认情况下 Envoy 的日志级别比较高（只记 WARN 以上），排查问题时需要调低：

```bash
# 查看当前日志级别
istioctl proxy-log product-v1-xxx.production --level info

# 临时调整日志级别（调试完记得调回来）
istioctl proxy-log product-v1-xxx.production --level debug

# 只调试路由部分
istioctl proxy-log product-v1-xxx.production --level router:debug,upstream:debug
```

Envoy 的日志可以通过 `kubectl logs` 查看：

```bash
# 查看 Envoy（istio-proxy 容器）的日志
kubectl logs product-v1-xxx -c istio-proxy -n production --tail=50

# 过滤错误日志
kubectl logs product-v1-xxx -c istio-proxy -n production \
  --tail=100 | grep -E "\[error\]|\[warn\]"
```

### 5.5 常见问题排查清单

#### 问题 1：流量没有按权重分配

**症状**：配置了 90/10 权重，但所有流量都到了 v1。

**排查步骤**：

```bash
# 1. 检查 VirtualService 是否正确 apply
kubectl get virtualservice product-vs -n production -o yaml

# 2. 检查 DestinationRule 的 subset 是否匹配到 Pod
istioctl analyze -n production
# 看是否有 "no pods match labels" 警告

# 3. 检查 Envoy 实际的路由配置
istioctl proxy-config route deploy/sleep -n production -o json \
  | jq '.routeConfig[].virtualHosts[].routes[] | .route.weightedClusters'

# 4. 确认 Service selector 匹配到所有版本的 Pod
kubectl get endpoints product -n production
kubectl get pods -l app=product -n production --show-labels
```

**常见根因**：
- DestinationRule 的 subset label 与 Pod label 不匹配
- VirtualService 引用了错误的 subset 名称
- Service 的 selector 只匹配到 v1 的 Pod

#### 问题 2：熔断没有触发

**症状**：配置了 outlierDetection，但异常实例仍在接收流量。

**排查步骤**：

```bash
# 1. 检查 DestinationRule 是否正确
kubectl get destinationrule product-dr -n production -o yaml

# 2. 查看 Envoy 集群的熔断状态
istioctl proxy-config cluster deploy/sleep -n production \
  --fqdn product.production.svc.cluster.local -o json \
  | jq '.loadAssignment.endpoints[].lbEndpoints[] | {endpoint: .endpoint.address, healthStatus: .healthStatus, healthStatusMap: .healthStatusMap}'

# 3. 确认 5xx 错误是否真的产生了
kubectl logs deploy/sleep -c istio-proxy -n production \
  --tail=100 | grep "50[0-9]"
```

**常见根因**：
- `consecutive5xxErrors` 设得太高（比如 100），实际没触发
- `maxEjectionPercent` 太低，加上实例太少，没到阈值
- 错误码不是 5xx（比如 4xx 不触发熔断）

#### 问题 3：故障注入不生效

**症状**：配置了 delay fault，但请求没有延迟。

**排查步骤**：

```bash
# 1. 确认 VirtualService 的 match 条件
# fault 必须在 match 匹配的 http 规则中
kubectl get virtualservice payment-delay-inject -n production -o yaml

# 2. 确认请求真的匹配了 match 条件
# 比如 match headers x-user-group: internal
# 请求必须带这个 header

# 3. 检查 fault 配置的 percentage
# percentage: 0 → 不注入
# percentage: 100 → 全部注入
```

#### 问题 4：外部访问不通

**症状**：通过 Ingress Gateway 访问返回 404 或 503。

```bash
# 1. 检查 Gateway 和 VirtualService 是否绑定
istioctl analyze -n production
# 看 "VirtualService references gateway that doesn't exist" 错误

# 2. 确认 hosts 匹配
# Gateway 的 hosts 必须和 VirtualService 的 hosts 有交集

# 3. 检查目标 Service 是否有 Endpoint
kubectl get endpoints product -n production
# 如果 ENDPOINTS 为 <none>，说明没有 Pod 匹配 Service selector

# 4. 直接访问 Gateway Pod 的日志
kubectl logs -l istio=ingressgateway -n istio-system --tail=50
```

### 5.6 排错工具速查表

| 工具 | 用途 | 常用命令 |
|-----|------|---------|
| **istioctl analyze** | 静态配置检查 | `istioctl analyze -A` |
| **istioctl proxy-status** | 数据面同步状态 | `istioctl proxy-status` |
| **istioctl proxy-config** | Envoy 实际配置 | `istioctl proxy-config cluster/route/listener <pod>` |
| **istioctl proxy-log** | 调整日志级别 | `istioctl proxy-log <pod> --level debug` |
| **kubectl logs** | Sidecar 日志 | `kubectl logs <pod> -c istio-proxy` |
| **Kiali** | 可视化流量图 | 浏览器访问 Kiali Dashboard |
| **Jaeger** | 分布式追踪 | 浏览器访问 Jaeger UI |

---

## 六、Istio vs Linkerd vs Cilium Service Mesh 对比

服务网格领域不只有 Istio。**Linkerd** 和 **Cilium**（基于 eBPF）也是有力的竞争者。选哪个？下面是一个务实的对比。

### 6.1 架构对比

```
Istio                          Linkerd                    Cilium Service Mesh
┌────────────────────┐    ┌──────────────────┐    ┌───────────────────────┐
│   Istiod (控制面)   │    │  linkerd-cli     │    │  Cilium Agent (eBPF)  │
│   Envoy (数据面)    │    │  linkerd2-proxy  │    │  无 Sidecar (内核态)   │
│                    │    │  (Rust 写的轻量) │    │                       │
│   功能最全          │    │  极简，易上手     │    │  性能最好，无资源开销   │
│   配置复杂          │    │  功能够用         │    │  功能仍在完善中        │
└────────────────────┘    └──────────────────┘    └───────────────────────┘
```

### 6.2 功能对比表

| 维度 | Istio | Linkerd | Cilium SM |
|------|-------|---------|-----------|
| **数据面** | Envoy (C++) | linkerd2-proxy (Rust) | eBPF (内核态) |
| **Sidecar 资源开销** | 中等（~100-200MB/Pod） | 极低（~10-30MB/Pod） | **零**（无 Sidecar） |
| **安装难度** | 中等 | ⭐ 极简 | 中等 |
| **流量管理** | ⭐ 最全面 | 基础路由 | 基础路由 |
| **熔断/限流** | ⭐ 完善 | 基础 | 基础 |
| **故障注入** | ⭐ 完善 | 不支持 | 不支持 |
| **mTLS** | ✅ 自动 | ✅ 自动 | ✅ 自动 |
| **可观测性** | ⭐ 丰富（Kiali+Jaeger+Prometheus） | 内置 Dashboard | Hubble（很强大） |
| **多集群** | ⭐ 支持 | 支持 | ⭐ 原生支持 |
| **社区活跃度** | ⭐ 最高 | 活跃 | 快速增长 |
| **适合规模** | 大规模（100+ 服务） | 中小规模 | 任何规模 |
| **学习曲线** | 陡峭 | 平缓 | 中等 |

### 6.3 选型建议

```
你的场景是什么？

├── 大型微服务系统（100+ 服务）
│   ├── 需要复杂流量管理（金丝雀/镜像/故障注入）→ Istio
│   ├── 需要全局限流 → Istio
│   └── 有专职运维团队 → Istio
│
├── 中小规模系统（< 50 服务）
│   ├── 想要简单易用 → Linkerd
│   ├── 只需要 mTLS + 基础可观测性 → Linkerd
│   └── 团队小，不想维护复杂基础设施 → Linkerd
│
├── 性能敏感场景
│   ├── 每一点延迟都重要 → Cilium Service Mesh
│   ├── 不想加 Sidecar → Cilium Service Mesh
│   └── 已经在用 Cilium CNI → Cilium Service Mesh
│
└── 混合策略
    ├── 核心服务用 Istio（精细管控）
    └── 边缘服务用 Cilium（零开销 mTLS）
```

> 💡 **务实建议**：如果你正在学习服务网格，**从 Istio 开始**。它的概念和配置模型最全面，学会了 Istio 再转其他会很快。如果你在生产环境中追求简单可靠，Linkerd 是更好的起点。

---

## 七、生产环境最佳实践

### 7.1 Sidecar 资源规划

每个注入 Sidecar 的 Pod 会额外消耗 CPU 和内存。生产环境必须合理规划：

```yaml
# 通过 Sidecar 资源注解控制
apiVersion: apps/v1
kind: Deployment
metadata:
  name: product-v1
  namespace: production
  annotations:
    # Sidecar 资源限制
    sidecar.istio.io/proxyCPU: "500m"
    sidecar.istio.io/proxyMemory: "256Mi"
    sidecar.istio.io/proxyCPULimit: "1000m"
    sidecar.istio.io/proxyMemoryLimit: "512Mi"
# ...
spec:
  # ...
```

资源规划建议：

| 集群规模 | CPU/Pod | 内存/Pod | 说明 |
|---------|---------|---------|------|
| 小规模（< 20 Pod） | 100m | 128Mi | 开发测试环境 |
| 中规模（20-200 Pod） | 500m | 256Mi | 生产环境 |
| 大规模（200+ Pod） | 1000m | 512Mi | 高流量生产环境 |

### 7.2 只注入需要的命名空间

```bash
# 只给需要的 namespace 开启注入
kubectl label namespace production istio-injection=enabled
kubectl label namespace staging istio-injection=enabled

# kube-system、monitoring 等 namespace 不要注入
kubectl label namespace kube-system istio-injection=disabled
```

### 7.3 配置渐进式灰度

```yaml
# 推荐的灰度发布流程
# Phase 1: 内部测试
# weight: 0% v2, 100% v1, mirror: 100% to v2
# → 验证 v2 能否正常处理真实流量

# Phase 2: 小流量
# weight: 5% v2, 95% v1
# → 观察 5% 的真实用户体验

# Phase 3: 扩大流量
# weight: 20% v2, 80% v1
# → 收集更多样本

# Phase 4: 半量
# weight: 50% v2, 50% v1
# → 关键验证点

# Phase 5: 全量
# weight: 100% v2, 0% v1
# → 回收 v1 资源
```

---

## 总结

本篇我们从第 33 篇的基础安装出发，深入了 Istio 的五大实战能力：

| 能力 | 核心资源 | 关键配置 | 典型场景 |
|-----|---------|---------|---------|
| **流量拆分** | VirtualService + DestinationRule | weight / match / mirror | 金丝雀发布、A/B 测试、流量镜像 |
| **熔断** | DestinationRule | outlierDetection | 自动剔除异常实例 |
| **限流** | EnvoyFilter + RateLimitService | descriptors / actions | 全局 QPS 控制、租户配额 |
| **故障注入** | VirtualService | fault.delay / fault.abort | 混沌测试、容错验证 |
| **入口网关** | Gateway + VirtualService | servers / hosts / tls | 外部流量入口、HTTPS 终止 |

**核心原则回顾**：

1. **VirtualService 定义路由规则，DestinationRule 定义目标策略**——两者配合使用
2. **连接池是单 Envoy 限制，outlierDetection 是自动熔断，全局限流需要额外组件**
3. **故障注入只影响匹配的流量，生产用户不受影响**
4. **istioctl analyze 是你最好的朋友**——配置出问题先跑一遍
5. **从 Istio 入门服务网格，然后根据实际需求选择是否简化**

Istio 的学习曲线确实陡峭，但它的配置模型一旦理解，你会发现微服务治理的复杂度被大幅降低了。没有 Istio 之前，这些治理逻辑散布在每个服务的代码里；有了 Istio，它们统一变成了 YAML 配置——可审计、可版本控制、可一键回滚。

---

## 下一篇预告

**第 35 篇：K8s Operator 开发实战 —— 自定义资源与控制器模式**

到目前为止，我们一直在使用别人写好的资源类型：Deployment、Service、Ingress…… 但如果你的公司有一个自研中间件，或者有一套标准化的应用部署流程，你想让运维同事只需要写一个 YAML 就能完成复杂的部署、升级、备份操作，怎么办？

答案是 **Operator**——用代码封装运维知识的终极方案。

- **CRD（自定义资源定义）**：定义你自己的 API 资源类型
- **Controller（控制器）**：编写 Reconcile 循环，让集群自动将期望状态变成实际状态
- **Operator SDK**：不用从零写样板代码，脚手架一键生成
- **真实案例**：从零写一个 MySQL Operator，实现自动主从切换和备份

下一篇我们将从 CRD 概念讲起，用 Operator SDK 创建项目，编写完整的 Reconcile 逻辑，并打包成 Helm Chart 部署到集群。

> **推荐阅读**：
> - [Istio 官方文档 - Traffic Management](https://istio.io/latest/docs/concepts/traffic-management/)
> - [Envoy Proxy 文档 - Circuit Breakers](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream_circuit_breaking)
> - [Istio 最佳实践 - Production Checklist](https://istio.io/latest/docs/ops/deployment/deployment-guide/)

---

> 📢 **我是小王，正在连载「从零开始学 Kubernetes」系列，目前已更新 34 篇。**
> 如果你觉得这篇有帮助，**点赞 + 在看** 是对我最大的鼓励 👍
> 关注本公众号，K8s 实战干货持续更新中！
> 有问题欢迎在评论区留言，我会逐个回复~

---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

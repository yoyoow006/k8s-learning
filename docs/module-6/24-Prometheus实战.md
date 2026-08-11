# Prometheus + K8s 深度实战：自定义指标采集 + 告警规则配置

> 本文是「从零开始学 Kubernetes」系列第 **24** 篇，模块六 · K8s 可观测性的第二篇。
>
> [上一篇（第 23 篇）](#)我们俯瞰了 K8s 监控的全景：Prometheus 架构、监控四维度、ServiceMonitor 概念、kube-prometheus-stack 一键部署、Grafana 可视化、黄金指标、RED/USE 方法论、告警最佳实践……如果说第 23 篇是"看地图"，那这篇就是"上路开车"。
>
> 本文约 12000 字，预计阅读 40 分钟。**代码量大，建议收藏后跟着实操。**

---

## 一、开篇：从"看别人的仪表盘"到"造自己的"

上一篇我们用 kube-prometheus-stack 一键部署了完整的监控体系，打开 Grafana 看着一堆漂亮的 Dashboard，感觉一切尽在掌握。但很快你就会发现一个问题：

**Dashboard 上都是 K8s 自己的指标——节点 CPU、Pod 重启次数、Deployment 副本数。你的业务指标呢？你的 API 延迟、订单处理量、用户在线数呢？**

打个比方：K8s 自带的监控就像汽车仪表盘——速度、油量、发动机温度都有了。但如果你想知道"今天拉了多少乘客""每单平均多少钱"，你得自己装个打车软件的终端。

**Prometheus 给你提供了"装终端"的标准接口，但代码得你自己写。**

本篇我们就来解决五个核心问题：

| 问题 | 本篇解答 |
|------|---------|
| 我的业务代码怎么暴露指标？ | 三种语言实战：Java / Python / Go |
| 暴露了指标怎么让 Prometheus 自动采集？ | ServiceMonitor / PodMonitor 完整配置 |
| 采集到的数据怎么查？ | PromQL 四维度实战查询 |
| 怎么把查询结果变成告警？ | PrometheusRule 从设计到上线 |
| 生产环境有哪些坑？ | 高基数标签、内存爆炸、采集风暴 |

---

## 二、应用暴露 Prometheus 指标：三种语言实战

### 2.1 指标暴露的基本原理

Prometheus 采集指标的方式非常简单粗暴：**HTTP GET 拉取你的 `/metrics` 端点，解析文本格式的数据。**

一个 `/metrics` 端点的原始响应长这样：

```text
# HELP http_requests_total Total number of HTTP requests
# TYPE http_requests_total counter
http_requests_total{method="GET",status="200"} 1027
http_requests_total{method="POST",status="500"} 3
# HELP go_goroutines Number of goroutines that currently exist
# TYPE go_goroutines gauge
go_goroutines 15
```

格式规则：
- `# HELP` 注释：指标说明
- `# TYPE` 注释：指标类型（counter / gauge / histogram / summary）
- 每行一个指标值：`指标名{标签1="值1",标签2="值2"} 数值`
- **文本协议，纯字符串解析**——你可以用 `curl` 直接看

你的应用需要做的就是：**暴露一个 HTTP 端点，按这个格式输出指标数据。**

当然，手写文本格式太原始了。各语言的官方/社区客户端库帮你把这件事变得优雅：

| 语言 | 客户端库 | 引入方式 |
|------|---------|---------|
| Java | `io.prometheus:simpleclient` + Micrometer | Maven 依赖 |
| Python | `prometheus-client` | pip 安装 |
| Go | `github.com/prometheus/client_golang` | go get |

下面我们逐个语言来实战。

---

### 2.2 Spring Boot (Java) 指标暴露

Spring Boot 生态通过 **Micrometer** 对接 Prometheus，这是最省心的方式——你几乎不用手写代码，框架自动帮你暴露几十个指标。

#### Step 1: 添加依赖

```xml
<!-- pom.xml -->
<dependencies>
    <!-- Spring Boot Actuator: 健康检查 + 指标暴露 -->
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-actuator</artifactId>
    </dependency>

    <!-- Micrometer Prometheus Registry: 把指标转成 Prometheus 格式 -->
    <dependency>
        <groupId>io.micrometer</groupId>
        <artifactId>micrometer-registry-prometheus</artifactId>
    </dependency>

    <!-- 如果用 Spring Boot WebFlux，这个替代 spring-boot-starter-web -->
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
</dependencies>
```

#### Step 2: 配置 application.yml

```yaml
# src/main/resources/application.yml
management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus,metrics  # 暴露这些端点
  endpoint:
    prometheus:
      enabled: true                                # 启用 /actuator/prometheus
    health:
      show-details: always                          # 健康检查显示详情
  metrics:
    tags:
      application: order-service                    # 给所有指标加上 application 标签
    distribution:
      percentiles-histogram:
        http.server.requests: true                  # 为 HTTP 请求启用直方图
      percentiles:
        http.server.requests: 0.5, 0.95, 0.99       # 计算 P50/P95/P99 分位数

server:
  port: 8080
```

#### Step 3: 启动应用，验证指标

```bash
# 启动 Spring Boot 应用
mvn spring-boot:run

# 访问 Prometheus 指标端点
curl http://localhost:8080/actuator/prometheus
```

你会看到大量指标输出：

```text
# HELP http_server_requests_seconds  HTTP 请求延迟分布
# TYPE http_server_requests_seconds histogram
http_server_requests_seconds_bucket{method="GET",status="200",uri="/api/orders",le="0.05"} 823
http_server_requests_seconds_bucket{method="GET",status="200",uri="/api/orders",le="0.1"} 956
http_server_requests_seconds_bucket{method="GET",status="200",uri="/api/orders",le="+Inf"} 1027
http_server_requests_seconds_count{method="GET",status="200",uri="/api/orders"} 1027
http_server_requests_seconds_sum{method="GET",status="200",uri="/api/orders"} 45.82

# HELP jvm_memory_used_bytes  JVM 内存使用
# TYPE jvm_memory_used_bytes gauge
jvm_memory_used_bytes{area="heap",id="G1 Old Gen"} 134217728
jvm_memory_used_bytes{area="heap",id="G1 Young Gen"} 33554432

# HELP process_cpu_usage  进程 CPU 使用率
# TYPE process_cpu_usage gauge
process_cpu_usage 0.152
```

**到这里你一行 Java 代码都没写**，就有了：
- ✅ HTTP 请求 QPS、延迟分布（P50/P95/P99）
- ✅ JVM 内存、GC、线程数
- ✅ 进程 CPU 使用率
- ✅ 数据库连接池使用情况（如果用了 HikariCP）

#### Step 4: 自定义业务指标

框架自带的不够用？来写一个自定义指标——**统计订单创建量和订单金额**：

```java
package com.example.order;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import org.springframework.stereotype.Component;

@Component
public class OrderMetrics {

    private final Counter orderCreatedCounter;      // 订单创建计数器
    private final Counter orderFailedCounter;       // 订单失败计数器
    private final Timer orderProcessTimer;          // 订单处理耗时

    public OrderMetrics(MeterRegistry registry) {
        // 订单创建总数（Counter: 只增不减）
        this.orderCreatedCounter = Counter.builder("order_created_total")
                .description("Total number of orders created")
                .tag("type", "normal")
                .register(registry);

        // 订单失败总数
        this.orderFailedCounter = Counter.builder("order_failed_total")
                .description("Total number of failed orders")
                .tag("type", "normal")
                .register(registry);

        // 订单处理耗时（Timer: 内部用 Histogram 实现，支持分位数查询）
        this.orderProcessTimer = Timer.builder("order_process_duration")
                .description("Time taken to process an order")
                .publishPercentiles(0.5, 0.95, 0.99)
                .register(registry);
    }

    public void recordOrderCreated() {
        orderCreatedCounter.increment();
    }

    public void recordOrderFailed() {
        orderFailedCounter.increment();
    }

    public Timer.Sample startTimer() {
        return Timer.start();
    }

    public void recordProcessDuration(Timer.Sample sample) {
        sample.stop(orderProcessTimer);
    }
}
```

在业务代码中使用：

```java
@RestController
@RequestMapping("/api/orders")
public class OrderController {

    private final OrderService orderService;
    private final OrderMetrics orderMetrics;

    public OrderController(OrderService orderService, OrderMetrics orderMetrics) {
        this.orderService = orderService;
        this.orderMetrics = orderMetrics;
    }

    @PostMapping
    public Order createOrder(@RequestBody OrderRequest request) {
        Timer.Sample timer = orderMetrics.startTimer();   // 开始计时
        try {
            Order order = orderService.createOrder(request);
            orderMetrics.recordOrderCreated();             // 记录成功
            return order;
        } catch (Exception e) {
            orderMetrics.recordOrderFailed();              // 记录失败
            throw e;
        } finally {
            orderMetrics.recordProcessDuration(timer);     // 记录耗时
        }
    }
}
```

验证自定义指标：

```bash
curl http://localhost:8080/actuator/prometheus | grep order
```

```text
# HELP order_created_total  Total number of orders created
# TYPE order_created_total counter
order_created_total{type="normal"} 42.0

# HELP order_failed_total  Total number of failed orders
# TYPE order_failed_total counter
order_failed_total{type="normal"} 3.0

# HELP order_process_duration  Time taken to process an order
# TYPE order_process_duration histogram
order_process_duration_seconds_bucket{le="0.05"} 35.0
order_process_duration_seconds_bucket{le="0.1"} 39.0
order_process_duration_seconds_bucket{le="+Inf"} 42.0
order_process_duration_seconds_count 42.0
order_process_duration_seconds_sum 2.31
```

> 💡 **Micrometer 的优势**：它是"监控界的 SLF4J"——一套 API 对接多个监控系统（Prometheus、Datadog、New Relic）。今天用 Prometheus，明天换 Datadog，业务代码一行不用改。

---

### 2.3 Python (Flask / FastAPI) 指标暴露

Python 生态用官方的 `prometheus-client` 库，轻量直接。

#### 方式一：Flask

```bash
pip install flask prometheus-client
```

```python
# app.py - Flask + Prometheus 指标暴露
from flask import Flask, request, jsonify
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
import time
import random

app = Flask(__name__)

# === 定义指标 ===

# Counter: HTTP 请求总数（按方法和状态码分标签）
REQUESTS = Counter(
    'flask_http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

# Histogram: 请求延迟分布（用于计算 P99）
REQUEST_LATENCY = Histogram(
    'flask_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint'],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10)  # 自定义桶
)

# Gauge: 当前活跃连接数（可增可减）
ACTIVE_CONNECTIONS = Gauge(
    'flask_active_connections',
    'Number of active connections'
)

# Counter: 业务指标 - 订单创建
ORDERS_CREATED = Counter(
    'orders_created_total',
    'Total orders created',
    ['product_type']  # 按产品类型分类
)


# === 中间件：自动记录每个请求的指标 ===
@app.before_request
def before_request():
    request.start_time = time.time()
    ACTIVE_CONNECTIONS.inc()  # 活跃连接 +1


@app.after_request
def after_request(response):
    ACTIVE_CONNECTIONS.dec()  # 活跃连接 -1

    # 记录请求延迟
    latency = time.time() - getattr(request, 'start_time', time.time())
    REQUEST_LATENCY.labels(
        method=request.method,
        endpoint=request.endpoint or 'unknown'
    ).observe(latency)

    # 记录请求总数
    REQUESTS.labels(
        method=request.method,
        endpoint=request.endpoint or 'unknown',
        status=str(response.status_code)
    ).inc()

    return response


# === 业务路由 ===
@app.route('/api/orders', methods=['POST'])
def create_order():
    product_type = request.json.get('product_type', 'normal')
    # 模拟处理
    time.sleep(random.uniform(0.01, 0.2))
    ORDERS_CREATED.labels(product_type=product_type).inc()
    return jsonify({'status': 'ok', 'order_id': random.randint(10000, 99999)})


# === 指标暴露端点 ===
@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
```

```bash
python app.py

# 验证
curl http://localhost:5000/metrics
```

#### 方式二：FastAPI

```bash
pip install fastapi uvicorn prometheus-client
```

```python
# main.py - FastAPI + Prometheus
from fastapi import FastAPI, Request, Response
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
import time
import random

app = FastAPI()

# === 定义指标 ===
REQUESTS = Counter(
    'fastapi_http_requests_total',
    'Total HTTP requests',
    ['method', 'path', 'status']
)

REQUEST_LATENCY = Histogram(
    'fastapi_request_duration_seconds',
    'HTTP request latency',
    ['method', 'path']
)

IN_PROGRESS = Gauge(
    'fastapi_in_progress',
    'Number of in-progress requests'
)


# === 中间件 ===
@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    """每个请求自动记录指标"""
    IN_PROGRESS.inc()                          # 正在处理的请求 +1
    start_time = time.time()

    try:
        response = await call_next(request)
        status_code = response.status_code
    except Exception as e:
        status_code = 500
        raise e
    finally:
        IN_PROGRESS.dec()                      # 正在处理的请求 -1
        latency = time.time() - start_time

        path = request.url.path
        # 对于路径参数，做简单规整，避免高基数
        # /api/orders/123 → /api/orders/:id
        # 这里用简单示例，生产环境建议用更完善的路由模板
        REQUEST_LATENCY.labels(
            method=request.method,
            path=path
        ).observe(latency)

        REQUESTS.labels(
            method=request.method,
            path=path,
            status=str(status_code)
        ).inc()

    return response


# === 业务路由 ===
@app.post("/api/orders")
async def create_order(product_type: str = "normal"):
    """创建订单"""
    await asyncio.sleep(random.uniform(0.01, 0.1))
    return {"status": "ok", "order_id": random.randint(10000, 99999)}


# === 指标端点 ===
@app.get("/metrics")
def get_metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


if __name__ == "__main__":
    import uvicorn
    import asyncio
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

> ⚠️ **注意 FastAPI 的路径参数问题**：如果你的路由是 `/api/orders/{order_id}`，每个不同的 order_id 会产生一个独立的 label 值。这意味着 `/api/orders/1`、`/api/orders/2`、`/api/orders/3` 会被当作三个不同的指标——这是**高基数标签**陷阱，后面踩坑章节会详细讲。

---

### 2.4 Go 指标暴露

Go 作为云原生第一语言，Prometheus 官方客户端最成熟。

```bash
go get github.com/prometheus/client_golang/prometheus
go get github.com/prometheus/client_golang/prometheus/promhttp
```

```go
// main.go - Go + Prometheus 指标暴露
package main

import (
    "math/rand"
    "net/http"
    "time"

    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/promhttp"
)

var (
    // Counter: HTTP 请求总数
    httpRequestsTotal = prometheus.NewCounterVec(
        prometheus.CounterOpts{
            Name: "goapp_http_requests_total",
            Help: "Total number of HTTP requests",
        },
        []string{"method", "path", "status"},
    )

    // Histogram: 请求延迟分布
    httpRequestDuration = prometheus.NewHistogramVec(
        prometheus.HistogramOpts{
            Name:    "goapp_request_duration_seconds",
            Help:    "HTTP request latency distribution",
            Buckets: []float64{0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5},
        },
        []string{"method", "path"},
    )

    // Gauge: 当前活跃连接数
    activeConnections = prometheus.NewGauge(
        prometheus.GaugeOpts{
            Name: "goapp_active_connections",
            Help: "Number of active connections",
        },
    )

    // Counter: 业务指标 - 订单创建总数
    ordersCreated = prometheus.NewCounterVec(
        prometheus.CounterOpts{
            Name: "goapp_orders_created_total",
            Help: "Total orders created",
        },
        []string{"product_type"},
    )
)

func init() {
    // 注册指标到默认注册表
    prometheus.MustRegister(httpRequestsTotal)
    prometheus.MustRegister(httpRequestDuration)
    prometheus.MustRegister(activeConnections)
    prometheus.MustRegister(ordersCreated)
}

// metricsMiddleware 中间件：自动记录每个请求的指标
func metricsMiddleware(next http.HandlerFunc) http.HandlerFunc {
    return func(w http.ResponseWriter, r *http.Request) {
        start := time.Now()
        activeConnections.Inc()
        defer activeConnections.Dec()

        // 用 responseWriter 包装器捕获 status code
        wrapped := &statusWriter{ResponseWriter: w, status: 200}
        next(wrapped, r)

        duration := time.Since(start).Seconds()

        httpRequestsTotal.WithLabelValues(r.Method, r.URL.Path, http.StatusText(wrapped.status)).Inc()
        httpRequestDuration.WithLabelValues(r.Method, r.URL.Path).Observe(duration)
    }
}

// statusWriter 包装 http.ResponseWriter 以捕获状态码
type statusWriter struct {
    http.ResponseWriter
    status int
}

func (w *statusWriter) WriteHeader(status int) {
    w.status = status
    w.ResponseWriter.WriteHeader(status)
}

func createOrder(w http.ResponseWriter, r *http.Request) {
    // 模拟处理延迟
    time.Sleep(time.Duration(rand.Intn(100)) * time.Millisecond)
    productType := r.URL.Query().Get("type")
    if productType == "" {
        productType = "normal"
    }
    ordersCreated.WithLabelValues(productType).Inc()
    w.WriteHeader(http.StatusCreated)
    w.Write([]byte(`{"status":"ok"}`))
}

func main() {
    http.HandleFunc("/api/orders", metricsMiddleware(createOrder))
    http.Handle("/metrics", promhttp.Handler()) // Prometheus 指标端点

    http.ListenAndServe(":8080", nil)
}
```

```bash
go run main.go

# 验证
curl http://localhost:8080/metrics
```

### 2.5 三种语言对比总结

| 维度 | Java (Spring Boot) | Python (FastAPI) | Go |
|------|-------------------|-----------------|-----|
| 客户端库 | Micrometer + Prometheus Registry | prometheus-client | client_golang |
| 自动指标 | ✅ 最丰富（JVM、Tomcat、连接池等） | ❌ 需手动定义 | ✅ runtime 指标（GC、goroutine） |
| 自定义指标 | 简单（注入 MeterRegistry） | 简单（直接定义） | 简单（定义+注册） |
| 中间件 | 自动（Actuator 处理） | 需手写 | 需手写 |
| 性能开销 | 低（JIT 优化） | 中等 | 极低 |
| 推荐场景 | 企业级 Java 应用 | AI / 数据服务 | 云原生微服务 |

> 💡 **选择建议**：不管用哪种语言，核心原则是**"自动采集 + 业务补充"**——先利用框架自动暴露基础指标（HTTP、JVM/runtime），再针对核心业务逻辑添加自定义指标。

---

## 三、ServiceMonitor / PodMonitor 深度配置

应用暴露了 `/metrics`，下一步就是告诉 Prometheus："去采集它"。在 Prometheus Operator 世界里，这件事用 **ServiceMonitor** 或 **PodMonitor** 来声明。

### 3.1 ServiceMonitor vs PodMonitor：选哪个？

| 维度 | ServiceMonitor | PodMonitor |
|------|---------------|------------|
| 采集目标 | 通过 **Service** 发现 Pod | 直接发现 **Pod**（绕过 Service） |
| 适用场景 | 大多数情况 | Headless Service、不需要经过 Service 的场景 |
| 网络路径 | Prometheus → Service → Pod | Prometheus → Pod IP |
| 配置复杂度 | 中等 | 稍简单 |
| **推荐度** | ⭐⭐⭐⭐⭐ 生产首选 | ⭐⭐⭐ 特殊场景 |

**经验法则**：有 Service 就用 ServiceMonitor，没有 Service 或不想创建 Service 时才用 PodMonitor。

### 3.2 ServiceMonitor 完整配置实战

先给应用创建 Service：

```yaml
# order-service.yaml — 应用部署 + Service
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
  namespace: production
  labels:
    app: order-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: order-service
  template:
    metadata:
      labels:
        app: order-service
    spec:
      containers:
        - name: order-service
          image: registry.example.com/order-service:v1.2.0
          ports:
            - name: web       # 端口命名，ServiceMonitor 会引用
              containerPort: 8080
            - name: metrics    # 指标端口单独命名
              containerPort: 9100
          resources:
            requests:
              cpu: 200m
              memory: 512Mi
            limits:
              cpu: 500m
              memory: 1Gi
          # 就绪探针包含 /metrics 端点
          readinessProbe:
            httpGet:
              path: /metrics
              port: 9100
            initialDelaySeconds: 15
            periodSeconds: 10

---
apiVersion: v1
kind: Service
metadata:
  name: order-service
  namespace: production
  labels:
    app: order-service
spec:
  selector:
    app: order-service
  ports:
    - name: web
      port: 80
      targetPort: 8080
    - name: metrics            # Service 暴露 metrics 端口
      port: 9100
      targetPort: 9100
```

然后创建 ServiceMonitor：

```yaml
# order-service-monitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: order-service
  namespace: production        # 和应用同一个 namespace
  labels:
    release: kube-prometheus-stack  # ⚠️ 关键！必须匹配 Prometheus 的 label selector
spec:
  selector:
    matchLabels:
      app: order-service       # 匹配上面的 Service label
  namespaceSelector:
    matchNames:
      - production              # 只在这个 namespace 找 Service
  endpoints:
    - port: metrics             # 采集 Service 中名为 metrics 的端口
      path: /metrics            # 默认就是 /metrics，显式写更清晰
      interval: 30s             # 每 30 秒采集一次
      scrapeTimeout: 10s        # 采集超时时间
      # --- 高级配置 ---
      honorLabels: true         # 当指标标签冲突时，保留应用自己的标签
      scheme: http              # 采集协议（http / https）
      # TLS 配置（如果 scheme: https）
      # tlsConfig:
      #   caFile: /etc/prom-certs/ca.crt
      #   certFile: /etc/prom-certs/client.crt
      #   keyFile: /etc/prom-certs/client.key
      #   insecureSkipVerify: false
      # Basic Auth 认证
      # basicAuth:
      #   username:
      #     name: metrics-auth
      #     key: username
      #   password:
      #     name: metrics-auth
      #     key: password
      # Bearer Token 认证
      # bearerTokenSecret:
      #   name: metrics-token
      #   key: token
```

```bash
kubectl apply -f order-service.yaml
kubectl apply -f order-service-monitor.yaml

# 验证 ServiceMonitor 是否被 Prometheus 识别
kubectl get servicemonitor -n production

# 在 Prometheus Web UI 查看 Targets
# 访问 http://localhost:9090/targets
# 应该能看到 order-service 出现在采集目标列表中
```

### 3.3 Relabeling：采集前的标签加工

这是 ServiceMonitor 最强大也最容易让人困惑的功能。**Relabeling 允许你在 Prometheus 采集之前，对目标的标签进行增、删、改。**

#### 两个阶段：`relabel_configs` vs `metric_relabel_configs`

| 阶段 | 执行时机 | 作用 |
|------|---------|------|
| **relabel_configs** (target relabeling) | 发现目标之后、采集之前 | 控制采不采集、改 target 标签 |
| **metric_relabel_configs** | 采集完数据之后、存入 TSDB 之前 | 过滤或修改指标本身的标签 |

来看一个完整的 relabeling 配置：

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: order-service-advanced
  namespace: production
  labels:
    release: kube-prometheus-stack
spec:
  selector:
    matchLabels:
      app: order-service
  namespaceSelector:
    matchNames:
      - production
  endpoints:
    - port: metrics
      interval: 30s
      path: /metrics

      # === 阶段 1: Target Relabeling ===
      # 在采集之前，对 target 标签做加工

      relabelings:
        # 1. 从 K8s Service 的 label 中提取环境信息
        - sourceLabels: [__meta_kubernetes_namespace]
          targetLabel: environment         # 创建 environment 标签
          # 可以做映射：production → prod
          replacement: prod

        # 2. 从 Pod label 提取版本号
        - sourceLabels: [__meta_kubernetes_pod_label_version]
          targetLabel: version             # 指标会带上 version="v1.2.0"

        # 3. 丢弃不需要采集的 namespace（如 test）
        - sourceLabels: [__meta_kubernetes_namespace]
          action: drop
          regex: test|staging

        # 4. 保留完整的目标来源信息
        - targetLabel: cluster
          replacement: prod-cluster-1

      # === 阶段 2: Metric Relabeling ===
      # 采集完之后，对指标本身做过滤/修改

      metricRelabelings:
        # 1. 丢弃不需要的指标（减少存储压力）
        - sourceLabels: [__name__]
          action: drop
          regex: 'go_.*'                   # 不存 Go runtime 指标

        # 2. 把过长的标签值截短
        - sourceLabels: [__name__]
          action: replace
          targetLabel: metric_name
          regex: '(.*)'

        # 3. 过滤掉调试用的临时指标
        - sourceLabels: [__name__]
          action: keep
          regex: 'http_.*|order_.*|jvm_.*|process_.*'
```

> 💡 **Relabeling 心智模型**：把它想象成流水线上的"质检工"。第一道（relabel_configs）在原材料进流水线之前检查——这批货要不要收？把标签改一下。第二道（metric_relabel_configs）在成品出流水线时检查——这个指标要不要存？标签值要不要改？

#### 常用 Relabeling Action 速查

| Action | 含义 | 典型用法 |
|--------|------|---------|
| `replace`（默认） | 替换或新增标签值 | 从 meta label 提取信息 |
| `keep` | 只保留匹配的 target/指标 | 过滤不需要的内容 |
| `drop` | 丢弃匹配的 target/指标 | 去掉噪音 |
| `labeldrop` | 删除某个标签 | 去掉高基数标签 |
| `labelkeep` | 只保留指定标签 | 精简标签集 |
| `hashmod` | 哈希分片 | Prometheus 分片采集 |
| `lowercase` / `uppercase` | 大小写转换 | 标准化标签值 |

#### `__meta_kubernetes_*` 元标签一览

Prometheus 服务发现会自动给每个 target 打上一批"元标签"（meta label），你在 relabeling 时可以利用它们：

| 元标签 | 含义 |
|--------|------|
| `__meta_kubernetes_namespace` | Pod/Service 所在的 namespace |
| `__meta_kubernetes_pod_name` | Pod 名 |
| `__meta_kubernetes_pod_ip` | Pod IP |
| `__meta_kubernetes_pod_label_<X>` | Pod 的 label X 的值 |
| `__meta_kubernetes_pod_annotation_<X>` | Pod 的 annotation X 的值 |
| `__meta_kubernetes_pod_node_name` | Pod 所在节点名 |
| `__meta_kubernetes_service_name` | Service 名 |
| `__meta_kubernetes_service_label_<X>` | Service 的 label X 的值 |

---

### 3.4 PodMonitor 配置示例

如果不想经过 Service，用 PodMonitor 直接采集 Pod：

```yaml
apiVersion: monitoring.coreos.com/v1
kind: PodMonitor
metadata:
  name: order-service-pods
  namespace: production
  labels:
    release: kube-prometheus-stack
spec:
  podMetricsEndpoints:
    - port: metrics              # 直接从 Pod 的 containerPort 采集
      path: /metrics
      interval: 30s
      # PodMonitor 也支持 relabelings 和 metricRelabelings
      relabelings:
        - sourceLabels: [__meta_kubernetes_pod_node_name]
          targetLabel: node
  selector:
    matchLabels:
      app: order-service         # 选择带这个 label 的 Pod
  namespaceSelector:
    matchNames:
      - production
```

### 3.5 常见排错清单

ServiceMonitor 配好了但 Prometheus 不采集？按这个清单查：

| 排查项 | 检查方式 |
|-------|---------|
| **Label selector 匹配** | ServiceMonitor 的 `release` label 是否匹配 Prometheus 的 selector？ |
| **Service label 匹配** | ServiceMonitor 里的 `matchLabels` 是否和 Service 的 label 一致？ |
| **端口名对应** | `endpoints.port` 的值是否和 Service/Deployment 里的 port name 一致？ |
| **Pod 正常运行** | 目标 Pod 是否 Running 且 Ready？ |
| **/metrics 可达** | `kubectl exec` 进 Pod 能 `curl localhost:<port>/metrics` 吗？ |
| **NetworkPolicy** | 是否有 NetworkPolicy 阻止了 Prometheus 到 Pod 的流量？ |
| **Prometheus 日志** | `kubectl logs -n monitoring prometheus-xxx` 有没有报错？ |

```bash
# 快速排查命令：在 Prometheus Web UI 检查 ServiceMonitor 是否被发现
# 访问 http://localhost:9090/service-discovery

# 命令行查看 Prometheus 的 scrape config（自动生成的）
kubectl exec -n monitoring prometheus-kube-prometheus-stack-prometheus-0 \
  -- cat /etc/prometheus/config_out/prometheus.env.yaml | grep -A 20 order-service
```

---

## 四、PromQL 查询实战：四维度查询手册

数据采集到了，接下来是最有意思的部分——**用 PromQL 把数据挖出来**。

PromQL 是 Prometheus 的查询语言，它不是 SQL，而是一种**面向时间序列的函数式查询语言**。刚开始可能不太习惯，但一旦理解了它的数据模型，你会发现它对时序数据的处理非常优雅。

### 4.1 PromQL 基础语法回顾

先快速过一下基础，如果你已经熟悉可以跳过这一节。

**四种数据类型：**

| 类型 | 说明 | 示例 |
|------|------|------|
| **瞬时向量** (Instant Vector) | 某一时刻的一组时间序列 | `http_requests_total` |
| **区间向量** (Range Vector) | 一段时间内的一组时间序列 | `http_requests_total[5m]` |
| **标量** (Scalar) | 一个纯数字 | `42` |
| **字符串** (String) | 一个字符串（不常用） | `"hello"` |

**最常用的操作符和函数：**

```promql
# rate(): 计算 Counter 的增长率（最常用！）
rate(http_requests_total[5m])          # 过去 5 分钟的每秒请求率

# increase(): 计算 Counter 在一段时间内的总增长量
increase(http_requests_total[1h])      # 过去 1 小时新增的请求总数

# sum(): 按所有维度聚合
sum(rate(http_requests_total[5m]))     # 所有实例的 QPS 汇总

# by(): 按指定标签分组聚合
sum(rate(http_requests_total[5m])) by (method)   # 按 method 分组

# histogram_quantile(): 从 Histogram 计算分位数
histogram_quantile(0.99, rate(http_duration_seconds_bucket[5m]))  # P99 延迟

# avg_over_time(): 计算区间平均值
avg_over_time(node_load1[10m])         # 过去 10 分钟平均负载
```

> 💡 **一个常见的初学者错误**：对 Counter 直接用 `sum()` 汇总——Counter 是累积值，直接加起来没意义。**永远要先 `rate()` 再 `sum()`。**

---

### 4.2 集群维度查询

**1. 集群总览：有多少节点、Pod、CPU 使用率？**

```promql
# === 集群节点数量 ===
count(kube_node_info)

# === 集群 Pod 总数 ===
count(kube_pod_info)

# === 集群平均 CPU 使用率 ===
# 方法 1：用 node-exporter（更准确，包含系统开销）
100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# 方法 2：用 cAdvisor（只看容器使用量）
sum(rate(container_cpu_usage_seconds_total{id="/"}[5m])) /
sum(machine_cpu_cores) * 100

# === 集群内存使用率 ===
(sum(container_memory_working_set_bytes{id="/"}) /
 sum(machine_memory_bytes)) * 100

# === 每个节点的 Pod 数量 ===
count by (node) (kube_pod_info)
```

**2. 节点资源排行：哪个节点最忙？**

```promql
# === CPU 使用率 Top 5 节点 ===
topk(5,
  100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)
)

# === 内存使用率 Top 5 节点 ===
topk(5,
  (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100
)

# === 磁盘使用率 ===
(1 - node_filesystem_avail_bytes{mountpoint="/",fstype=~"ext4|xfs"} /
      node_filesystem_size_bytes{mountpoint="/",fstype=~"ext4|xfs"}) * 100

# === 节点网络 I/O ===
rate(node_network_receive_bytes_total{device=~"eth.*"}[5m])  # 入站
rate(node_network_transmit_bytes_total{device=~"eth.*"}[5m]) # 出站
```

**3. K8s 控制面健康度**

```promql
# === API Server 请求延迟 P99 ===
histogram_quantile(0.99,
  sum(rate(apiserver_request_duration_seconds_bucket{verb!="WATCH"}[5m])) by (le, verb)
)

# === API Server 错误率 ===
sum(rate(apiserver_request_total{code=~"5.."}[5m])) /
sum(rate(apiserver_request_total[5m])) * 100

# === 调度器延迟（Pod 从创建到调度的耗时）===
histogram_quantile(0.99,
  sum(rate(scheduler_e2e_scheduling_duration_seconds_bucket[5m])) by (le)
)

# === etcd 提交延迟 ===
histogram_quantile(0.99,
  rate(etcd_disk_wal_fsync_duration_seconds_bucket[5m])
)
```

---

### 4.3 Pod / 容器维度查询

```promql
# === 某 Pod 的 CPU 使用率（占 limit 的百分比）===
sum(rate(container_cpu_usage_seconds_total{namespace="production",pod=~"order-service-.*"}[5m])) by (pod) /
sum(kube_pod_container_resource_limits{resource="cpu",namespace="production",pod=~"order-service-.*"}) by (pod) * 100

# === 某 Pod 的内存使用 ===
container_memory_working_set_bytes{namespace="production",pod=~"order-service-.*"}

# === CPU 使用 Top 10 Pod ===
topk(10,
  sum(rate(container_cpu_usage_seconds_total{namespace!="kube-system"}[5m])) by (pod, namespace)
)

# === 内存使用 Top 10 Pod ===
topk(10,
  sum(container_memory_working_set_bytes{namespace!="kube-system"}) by (pod, namespace)
)

# === Pod 重启次数 ===
increase(kube_pod_container_status_restarts_total{namespace="production"}[1h])

# === Pod 状态分布（有多少 Pending / Running / Failed）===
sum by (phase) (kube_pod_status_phase)

# === OOMKilled 事件 ===
increase(container_oom_events_total[1h])
```

---

### 4.4 应用维度查询

这是最贴合业务的查询——直接看你的服务表现如何。

```promql
# === 服务 QPS（每秒请求数）===
# Spring Boot / Micrometer 风格
sum(rate(http_server_requests_seconds_count{application="order-service"}[1m])) by (method, uri)

# 通用风格
sum(rate(http_requests_total{job="order-service"}[1m])) by (method)

# === 错误率（5xx 占比）===
sum(rate(http_requests_total{job="order-service",status=~"5.."}[5m])) /
sum(rate(http_requests_total{job="order-service"}[5m])) * 100

# === P99 / P95 / P50 延迟===
# Micrometer 暴露的 Histogram 指标
histogram_quantile(0.99,
  sum(rate(http_server_requests_seconds_bucket{application="order-service"}[5m])) by (le, uri)
)

histogram_quantile(0.95,
  sum(rate(http_server_requests_seconds_bucket{application="order-service"}[5m])) by (le, uri)
)

# === 延迟分布（直方图面板用）===
sum(rate(http_server_requests_seconds_bucket{application="order-service"}[5m])) by (le)

# === RED 方法一键查询 ===
# R - Rate
sum(rate(http_requests_total{job="order-service"}[1m]))
# E - Errors
sum(rate(http_requests_total{job="order-service",status=~"5.."}[1m]))
# D - Duration P99
histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket{job="order-service"}[5m])) by (le))
```

### 4.5 高级 PromQL 技巧

**1. 多标签过滤**

```promql
# 同时过滤多个条件
http_requests_total{job="order-service",method="POST",status=~"2.."}

# 排除某些值
http_requests_total{job!="kubelet",method!="GET"}
```

**2. 一元运算和算术运算**

```promql
# CPU 使用率 = (1 - 空闲率) * 100
(1 - rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100

# GB 转换
node_memory_MemTotal_bytes / 1024 / 1024 / 1024
```

**3. 时间偏移（offset）**

```promql
# 查一周前的数据
rate(http_requests_total[5m] offset 7d)

# 和今天对比（周同比）
rate(http_requests_total[5m]) -
rate(http_requests_total[5m] offset 7d)
```

**4. 记录规则（Recording Rule）**

频繁使用的复杂查询，可以预先计算好：

```yaml
# 在 PrometheusRule 中定义记录规则
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: recording-rules
  namespace: monitoring
  labels:
    release: kube-prometheus-stack
spec:
  groups:
    - name: precomputed
      interval: 1m              # 每 1 分钟计算一次
      rules:
        # 预计算各服务 QPS
        - record: service:qps
          expr: sum by (job) (rate(http_requests_total[1m]))

        # 预计算 P99 延迟
        - record: service:p99_latency
          expr: |
            histogram_quantile(0.99,
              sum by (le, job) (
                rate(http_request_duration_seconds_bucket[5m])
              )
            )
```

> 💡 **Recording Rule 是性能优化的利器**：Grafana 面板里那个"加载很慢"的查询，很可能就是每次都实时计算一个复杂的 PromQL。预计算成记录规则后，面板秒开。

---

## 五、告警规则从设计到上线

有了指标和查询能力，最后一环就是**告警**——在问题影响用户之前发现它。

### 5.1 告警的工作流程

```
┌─────────────┐    触发条件     ┌──────────────┐   分组/路由   ┌──────────────┐
│ Prometheus  │ ────────────→ │ Alertmanager  │ ──────────→ │ 通知渠道     │
│             │               │               │             │ 钉钉/飞书/   │
│ (评估规则)   │               │ (去重/分组/   │             │ 邮件/电话    │
│             │               │  抑制/静默)   │             │              │
└─────────────┘               └──────────────┘             └──────────────┘
```

**核心流程**：
1. **Prometheus** 持续评估告警规则（默认每 15 秒评估一次）
2. 规则条件满足时进入 `pending` 状态
3. 持续满足 `for` 指定的时间后，进入 `firing` 状态
4. Alertmanager 收到 firing 告警，按配置进行分组、抑制、静默处理
5. 最终通过 webhook 发送到钉钉/飞书/邮件等通知渠道

### 5.2 告警规则分级设计

一套好的告警体系应该像医院的分诊系统——心脏骤停直接送急救室，感冒去普通门诊。我们把告警分成四级：

| 级别 | 含义 | 响应时间 | 通知方式 | 典型场景 |
|------|------|---------|---------|---------|
| **P0 - Critical** | 系统不可用 | **立即**（24x7） | 电话 + IM | 全部节点 NotReady、API Server 挂了 |
| **P1 - High** | 严重影响服务 | **15 分钟** | IM 群 @全员 | 错误率 > 10%、服务完全不可达 |
| **P2 - Warning** | 部分功能受影响 | **1 小时** | IM 群 | PVC 使用率 > 85%、P99 延迟 > 2s |
| **P3 - Info** | 需关注 | **4 小时** | IM 群（不 @） | 磁盘 > 70%、Pod 重启 > 3 次 |

### 5.3 完整 PrometheusRule 配置

下面是一套可以直接用在生产环境的告警规则集：

```yaml
# prometheus-rules.yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: production-alerts
  namespace: monitoring
  labels:
    release: kube-prometheus-stack    # 必须匹配 Prometheus selector
spec:
  groups:

    # ============================================
    # Group 1: 集群基础设施告警（P0/P1）
    # ============================================
    - name: k8s-infrastructure
      interval: 30s
      rules:

        # P0: 节点宕机
        - alert: NodeDown
          expr: up{job="node-exporter"} == 0
          for: 3m                         # 持续 3 分钟才告警（避免网络抖动）
          labels:
            severity: critical
            level: P0
          annotations:
            summary: "节点 {{ $labels.instance }} 宕机"
            description: "节点 {{ $labels.instance }} 已经离线超过 3 分钟，请立即检查！"
            runbook_url: "https://wiki.example.com/runbooks/node-down"

        # P0: 多节点宕机（可能影响集群稳定性）
        - alert: MultipleNodesDown
          expr: count(up{job="node-exporter"} == 0) > 1
          for: 1m
          labels:
            severity: critical
            level: P0
          annotations:
            summary: "{{ $value }} 个节点同时宕机"
            description: "集群中有多个节点离线，存在雪崩风险！"

        # P1: 节点磁盘即将写满（> 90%）
        - alert: NodeDiskAlmostFull
          expr: |
            (1 - node_filesystem_avail_bytes{fstype=~"ext4|xfs",mountpoint!~"/var/lib/docker/.*"} /
             node_filesystem_size_bytes{fstype=~"ext4|xfs",mountpoint!~"/var/lib/docker/.*"}) * 100 > 90
          for: 5m
          labels:
            severity: high
            level: P1
          annotations:
            summary: "节点 {{ $labels.instance }} 磁盘使用率 > 90%"
            description: "挂载点 {{ $labels.mountpoint }} 使用率已达 {{ printf \"%.1f\" $value }}%，请立即清理或扩容！"

        # P2: 节点磁盘使用率偏高
        - alert: NodeDiskHigh
          expr: |
            (1 - node_filesystem_avail_bytes{fstype=~"ext4|xfs"} /
             node_filesystem_size_bytes{fstype=~"ext4|xfs"}) * 100 > 80
          for: 30m
          labels:
            severity: warning
            level: P2
          annotations:
            summary: "节点 {{ $labels.instance }} 磁盘使用率 > 80%"

        # P1: 节点内存压力
        - alert: NodeMemoryPressure
          expr: |
            (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100 > 90
          for: 5m
          labels:
            severity: high
            level: P1
          annotations:
            summary: "节点 {{ $labels.instance }} 内存使用率 > 90%"
            description: "可用内存不足，可能导致 Pod 被驱逐"

        # P2: CPU 负载过高
        - alert: NodeCPULoadHigh
          expr: |
            load_average(node_load1) / count by (instance) (node_cpu_seconds_total{mode="idle"}) > 2
          for: 10m
          labels:
            severity: warning
            level: P2
          annotations:
            summary: "节点 {{ $labels.instance }} CPU load1 过高"

    # ============================================
    # Group 2: K8s 对象状态告警（P1/P2）
    # ============================================
    - name: k8s-resources
      interval: 30s
      rules:

        # P1: Deployment 副本不足
        - alert: DeploymentReplicasMismatch
          expr: |
            kube_deployment_spec_replicas != kube_deployment_status_available_replicas
          for: 10m
          labels:
            severity: high
            level: P1
          annotations:
            summary: "Deployment {{ $labels.namespace }}/{{ $labels.deployment }} 副本数不足"
            description: "期望 {{ printf `%.0f` $value }} 个副本，但可用副本不匹配。"

        # P1: Pod 处于 CrashLoopBackOff
        - alert: PodCrashLoopBackOff
          expr: |
            increase(kube_pod_container_status_restarts_total[1h]) > 5
          for: 5m
          labels:
            severity: high
            level: P1
          annotations:
            summary: "Pod {{ $labels.namespace }}/{{ $labels.pod }} 频繁重启"
            description: "容器 {{ $labels.container }} 过去 1 小时重启了 {{ printf \"%.0f\" $value }} 次"

        # P2: 大量 Pod Pending
        - alert: PodsPending
          expr: |
            sum by (namespace) (kube_pod_status_phase{phase="Pending"}) > 5
          for: 15m
          labels:
            severity: warning
            level: P2
          annotations:
            summary: "namespace {{ $labels.namespace }} 有 {{ $value }} 个 Pod 处于 Pending 状态"

        # P1: PVC 存储空间不足
        - alert: PVCAlmostFull
          expr: |
            1 - (kubelet_volume_stats_available_bytes / kubelet_volume_stats_capacity_bytes) > 0.85
          for: 5m
          labels:
            severity: high
            level: P1
          annotations:
            summary: "PVC {{ $labels.namespace }}/{{ $labels.persistentvolumeclaim }} 使用率 > 85%"
            description: "当前使用率 {{ printf \"%.1f\" $value }}，请扩容或清理数据"

        # P0: HPA 达到最大副本数（可能无法继续扩容应对流量）
        - alert: HPAMaxedOut
          expr: |
            kube_horizontalpodautoscaler_spec_max_replicas ==
            kube_horizontalpodautoscaler_status_current_replicas
            and
            kube_horizontalpodautoscaler_status_current_replicas > 1
          for: 30m
          labels:
            severity: warning
            level: P2
          annotations:
            summary: "HPA {{ $labels.namespace }}/{{ $labels.horizontalpodautoscaler }} 已达最大副本数"
            description: "已扩到上限 {{ $value }} 个副本，但可能仍不够用"

    # ============================================
    # Group 3: 应用层告警（RED 方法论）
    # ============================================
    - name: application-alerts
      interval: 30s
      rules:

        # P0: 服务错误率 > 10%
        - alert: HighErrorRate
          expr: |
            sum(rate(http_requests_total{job!~"kube-.*"}{status=~"5.."}[5m])) by (job, namespace) /
            sum(rate(http_requests_total{job!~"kube-.*"}[5m])) by (job, namespace) > 0.10
          for: 5m
          labels:
            severity: critical
            level: P0
          annotations:
            summary: "服务 {{ $labels.job }} 错误率 > 10%"
            description: "{{ $labels.namespace }}/{{ $labels.job }} 的 5xx 错误率持续 5 分钟超过 10%，当前 {{ printf \"%.1f\" (multiply $value 100) }}%"

        # P1: P99 延迟 > 2 秒
        - alert: HighLatencyP99
          expr: |
            histogram_quantile(0.99,
              sum by (le, job) (
                rate(http_request_duration_seconds_bucket{job!~"kube-.*"}[5m])
              )
            ) > 2
          for: 5m
          labels:
            severity: high
            level: P1
          annotations:
            summary: "服务 {{ $labels.job }} P99 延迟 > 2s"
            description: "当前 P99 延迟 {{ printf \"%.2f\" $value }}s，用户可能感到明显卡顿"

        # P1: 服务完全没有请求（可能挂了）
        - alert: ServiceNoTraffic
          expr: |
            sum(rate(http_requests_total{job!~"kube-.*"}[5m])) by (job) == 0
          for: 10m
          labels:
            severity: high
            level: P1
          annotations:
            summary: "服务 {{ $labels.job }} 过去 10 分钟无流量"
            description: "可能是服务完全不可用，或上游调用方出了问题"

        # P2: QPS 异常下降（低于历史均值的 50%）
        - alert: TrafficAnomaly
          expr: |
            sum(rate(http_requests_total{job!~"kube-.*"}[5m])) by (job) <
            (avg_over_time(sum(rate(http_requests_total{job!~"kube-.*"}[5m])) by (job)[1h:5m]) * 0.5)
          for: 10m
          labels:
            severity: warning
            level: P2
          annotations:
            summary: "服务 {{ $labels.job }} 流量异常下降"
            description: "当前 QPS 低于过去 1 小时均值的 50%"

    # ============================================
    # Group 4: 提前预警（Info 级别，不打扰）
    # ============================================
    - name: early-warnings
      interval: 1m
      rules:

        # P3: 节点 CPU 使用率 > 70%
        - alert: NodeCPUHigh
          expr: |
            100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 70
          for: 30m
          labels:
            severity: info
            level: P3
          annotations:
            summary: "节点 {{ $labels.instance }} CPU 使用率 > 70%"

        # P3: Pod 内存接近 limit
        - alert: PodMemoryNearLimit
          expr: |
            container_memory_working_set_bytes /
            container_spec_memory_limit_bytes > 0.85
          for: 10m
          labels:
            severity: info
            level: P3
          annotations:
            summary: "Pod {{ $labels.pod }} 内存使用接近 limit"

        # P3: 证书即将过期
        - alert: CertExpiringSoon
          expr: |
            (kube_secret_metadata_resource_version{namespace="kube-system"} * 0) +
            (time() - openssl_cert_expiry_timestamp > 0)  # 伪查询，实际需根据证书监控工具调整
          # 实际可用：probe_ssl_earliest_cert_expiry < 7*24*3600
          for: 1h
          labels:
            severity: info
            level: P3
          annotations:
            summary: "TLS 证书即将过期"
```

### 5.4 Alertmanager 配置：分组、路由、通知

告警规则触发后，Alertmanager 负责"最后一公里"——决定怎么发、发给谁。

```yaml
# alertmanager-config.yaml
apiVersion: v1
kind: Secret
metadata:
  name: alertmanager-kube-prometheus-stack-alertmanager
  namespace: monitoring
stringData:
  alertmanager.yaml: |
    global:
      resolve_timeout: 5m           # 告警恢复后等 5 分钟再发恢复通知

    # === 模板 ===
    templates:
      - '/etc/alertmanager/templates/*.tmpl'

    # === 路由规则 ===
    route:
      group_by: ['alertname', 'namespace', 'cluster']  # 按 alert 名+namespace 分组
      group_wait: 30s              # 第一次告警等 30 秒（收集同组告警一起发）
      group_interval: 5m          # 同组告警每 5 分钟最多发一次
      repeat_interval: 4h         # 同一告警 4 小时不重复发送
      receiver: 'default-im'      # 默认接收者

      routes:
        # P0 告警：电话 + IM 群
        - matchers:
            - level = "P0"
          receiver: 'phone-and-im'
          group_wait: 0s           # P0 不等待，立即发送
          repeat_interval: 30m     # 30 分钟重复一次（持续提醒）

        # P1 告警：IM 群 @全员
        - matchers:
            - level = "P1"
          receiver: 'im-at-all'
          group_wait: 10s
          repeat_interval: 1h

        # P3 告警：只发到值班群
        - matchers:
            - level = "P3"
          receiver: 'im-info-only'
          group_wait: 5m           # 不紧急，多等一会儿
          repeat_interval: 12h     # 半天提醒一次就行

    # === 抑制规则 ===
    # 节点宕机时，不再单独告警上面的 Pod
    inhibit_rules:
      - source_matchers:
          - alertname = "NodeDown"
        target_matchers:
          - alertname =~ "PodCrashLoopBackOff|DeploymentReplicasMismatch"
        equal: ['instance']

      # 集群不可用时，不再告警各服务
      - source_matchers:
          - alertname = "APIServerDown"
        target_matchers:
          - alertname =~ "HighErrorRate|HighLatencyP99|ServiceNoTraffic"
        equal: ['cluster']

    # === 静默规则（可选，也可在 Web UI 动态设置）===
    # 维护期间静默所有告警
    #mute_time_intervals:
    #  - name: maintenance-window
    #    time_intervals:
    #      - times: ['22:00-23:00']
    #        weekdays: ['sunday']
    #        location: 'Asia/Shanghai'

    # === 接收者配置 ===
    receivers:
      # 默认：飞书/钉钉 IM 通知
      - name: 'default-im'
        webhook_configs:
          - url: 'https://open.feishu.cn/open-apis/bot/v2/hook/your-feishu-webhook'
            send_resolved: true      # 恢复了也通知

      # P0：电话 + IM
      - name: 'phone-and-im'
        webhook_configs:
          - url: 'https://open.feishu.cn/open-apis/bot/v2/hook/your-p0-feishu-webhook'
            send_resolved: true
        # 电话通知（如使用 PagerDuty / OpsGenie）
        # pagerduty_configs:
        #   - routing_key: 'your-pagerduty-key'
        #     severity: critical

      # P1：IM 群 @全员
      - name: 'im-at-all'
        webhook_configs:
          - url: 'https://open.feishu.cn/open-apis/bot/v2/hook/your-p1-feishu-webhook'
            send_resolved: true

      # P3：IM 信息（不打扰）
      - name: 'im-info-only'
        webhook_configs:
          - url: 'https://open.feishu.cn/open-apis/bot/v2/hook/your-p3-feishu-webhook'
            send_resolved: false     # 恢复了不用通知
```

### 5.5 飞书/钉钉 Webhook 消息模板

Alertmanager 原生的消息格式比较"素"。你可以自定义模板，让告警消息更直观：

```yaml
# 飞书通知模板（在 Alertmanager ConfigMap 中挂载）
# templates/feishu.tmpl
{{ define "feishu.text" }}
【{{ .Status | toUpper }}】{{ .CommonLabels.alertname }}

级别: {{ .CommonLabels.level | default "unknown" }}
命名空间: {{ .CommonLabels.namespace | default "N/A" }}
{{ range .Alerts }}
---
告警: {{ .Labels.alertname }}
详情: {{ .Annotations.description }}
触发时间: {{ .StartsAt.Format "2006-01-02 15:04:05" }}
{{ if eq .Status "resolved" }}
恢复时间: {{ .EndsAt.Format "2006-01-02 15:04:05" }}
{{ end }}
{{ end }}
{{ end }}
```

### 5.6 告警上线 Checklist

| 步骤 | 检查项 | ✅ |
|------|-------|---|
| 1 | PrometheusRule 的 label 匹配 Prometheus selector | ☐ |
| 2 | 告警规则在 Prometheus Web UI → Alerts 页面可见 | ☐ |
| 3 | 模拟触发告警（如压测提高错误率），确认告警正常触发 | ☐ |
| 4 | Alertmanager 收到告警并按预期路由 | ☐ |
| 5 | 通知渠道（飞书/钉钉）收到消息且格式正确 | ☐ |
| 6 | 测试恢复通知（告警消除后收到 Resolved 消息） | ☐ |
| 7 | 测试抑制规则（触发上层告警时，下层告警被抑制） | ☐ |
| 8 | 设置值班排班，确保 P0/P1 有人响应 | ☐ |
| 9 | 为每个告警编写 Runbook（处置手册）链接 | ☐ |
| 10 | 运行一周后 Review：哪些告警无用？哪些需要调整阈值？ | ☐ |

---

## 六、生产踩坑经验：这些坑我都替你踩过了

理论的都讲完了，但生产环境永远比想象中复杂。下面是六个真实踩过的坑，每个都附带**诊断方法和修复方案**。

### 坑 1：高基数标签——让 Prometheus 内存爆炸

**现象**：Prometheus 内存从 2GB 飙升到 16GB，TSDB 写入越来越慢，最终 OOMKilled。

**原因**：某个指标的 label 值太多，导致时间序列数量爆炸。

```text
# ❌ 致命错误：把 user_id 作为标签
http_requests_total{user_id="1001"} 5
http_requests_total{user_id="1002"} 3
http_requests_total{user_id="1003"} 7
...  # 10 万个 user_id = 10 万条时间序列
```

Prometheus 的数据模型是：**每一条唯一的时间序列（metric name + label set 组合）都占用独立的内存和存储**。10 万个 user_id 就意味着 10 万条独立的时间序列，每条都需要索引、采样、压缩。

**高基数标签的常见来源**：

| 来源 | 示例 | 序列数量 |
|------|------|--------|
| 用户 ID | `user_id="12345"` | 数十万 |
| 请求 ID / Trace ID | `request_id="abc-def-ghi"` | 无限 |
| URL 路径参数 | `path="/api/orders/123"` | 数千 |
| 时间戳 | `timestamp="1698765432"` | 无限 |
| 异常消息 | `error="NullPointerException at com.example..."` | 无限 |

**诊断方法**：

```bash
# 在 Prometheus Web UI 查询：哪些指标的时间序列最多
topk(10, count by (__name__)({__name__=~".*"}))

# 或者用 promtool 分析 TSDB
kubectl exec -n monitoring prometheus-0 -- promtool tsdb analyze /prometheus/wal
```

**修复方案**：

```python
# ❌ 错误做法
REQUESTS = Counter('requests_total', 'Total requests', ['user_id', 'path'])
REQUESTS.labels(user_id=user.id, path=request.path).inc()

# ✅ 正确做法：只保留低基数的分组标签
REQUESTS = Counter('requests_total', 'Total requests', ['method', 'endpoint', 'status'])
# endpoint 用路由模板，不是实际 URL
# request.path "/api/orders/123" → endpoint "/api/orders/:id"
REQUESTS.labels(
    method=request.method,
    endpoint=request.url_rule.rule if request.url_rule else 'unknown',
    status=str(response.status_code)
).inc()
```

> 💡 **经验法则**：一个标签的 unique 值如果超过 100 个，就要警惕了。超过 1000 个几乎一定有问题。**Counter 和 Histogram 的标签基数影响最大**，因为每个桶都会乘上标签组合数。

---

### 坑 2：采集间隔太短，把服务打挂

**现象**：被监控服务 QPS 上升、响应变慢，甚至 503。

**原因**：`scrape_interval` 设置为 5s 甚至 1s，如果有 100 个 target，每秒 20-100 次 HTTP 请求打到各服务上。低性能服务（如 Python Flask）的 `/metrics` 端点本身消耗就不小。

**诊断**：

```bash
# 查看 Prometheus 的采集间隔配置
kubectl get servicemonitor -A -o yaml | grep interval

# 查看 /metrics 端点本身的响应时间
curl -w "\n%{time_total}s\n" -o /dev/null -s http://order-service:9100/metrics
```

**修复**：

| 场景 | 推荐采集间隔 | 说明 |
|------|------------|------|
| K8s 核心组件 | 15-30s | kubelet、API Server 等 |
| 基础设施（node-exporter） | 15-30s | CPU/内存变化不会太快 |
| 业务应用 | 30-60s | 大多数微服务足够 |
| 批处理/CronJob | 60s | 不需要太频繁 |

```yaml
spec:
  endpoints:
    - port: metrics
      interval: 30s         # 默认 30 秒
      scrapeTimeout: 10s     # 超时时间不能大于 interval
```

> 💡 **进阶**：如果确实需要更细粒度的数据（如秒级），考虑用 **Pushgateway**（短生命周期任务）或者 **OpenTelemetry SDK + OTLP**（推送模式，避免 pull 的开销）。

---

### 坑 3：Histogram 桶配置不合理，P99 全是 +Inf

**现象**：Grafana 面板显示 P99 延迟 = 10 秒（就是你 Histogram 的最大桶边界），但实际用户反馈延迟只有 200ms。或者反过来，所有请求都落在第一个桶里，P99 = 1ms。

**原因**：默认桶边界不适合你的业务场景。

```text
# Prometheus client 默认桶：0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10
# 如果你的 API 延迟都在 1-5ms（超快），那大部分请求都落在 le="0.005" 这个桶里
# histogram_quantile(0.99) 算出来就是 0.005s = 5ms，严重偏低

# 如果你的 API 延迟在 12-15s（超慢），所有请求都落在 le="+Inf" 桶里
# histogram_quantile(0.99) 算出来就是 +Inf 或 10s（最大有限桶），严重偏高
```

**修复**：根据实际延迟分布自定义桶边界。

```python
# Python: 自定义 Histogram 桶
from prometheus_client import Histogram

# 快 API（延迟 < 100ms）
FAST_BUCKETS = (0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5)

# 慢 API（延迟可能到几秒）
SLOW_BUCKETS = (0.1, 0.25, 0.5, 1, 2, 5, 10, 30)

REQUEST_LATENCY = Histogram(
    'request_duration_seconds',
    'HTTP request latency',
    ['method', 'path'],
    buckets=FAST_BUCKETS   # 选择适合你场景的桶
)
```

```java
// Java (Micrometer): 自定义 SLO 分布
@Timed(value = "order.process", percentiles = {0.5, 0.95, 0.99})
// 或在 application.yml 中全局配置
management.metrics.distribution.slo:
  http.server.requests: 50ms, 100ms, 200ms, 500ms, 1s, 2s
```

> 💡 **桶设置原则**：先看一眼你当前的延迟分布（用 Grafana 的 Heatmap），然后选择**8-12 个桶**，覆盖从最小到最大延迟的范围。每个桶之间大约 2-3 倍递增。

---

### 坑 4：Prometheus 磁盘满了，数据丢失

**现象**：Prometheus Pod 重启后发现最近的数据没了，或者直接因为磁盘满而无法写入。

**原因**：默认保留 15 天，没有做容量规划。或者 PVC 没配自动扩容。

**容量估算公式**：

```text
每个采样点 ≈ 1-2 字节（压缩后）
每天数据量 ≈ 采样点数 × 每点大小 × 时间序列数

示例：
- 时间序列数: 100,000
- 采集间隔: 30s（每天 2880 次采样）
- 每点大小: 1.5 字节
- 每天数据量: 100000 × 2880 × 1.5 ≈ 432 MB/天
- 15 天保留: ~6.5 GB
- 加上索引和 WAL 开销: ~15 GB
```

| 集群规模 | 时间序列估计 | 建议磁盘 | 保留时间 |
|---------|------------|---------|---------|
| < 30 节点 | ~20K | 50 GB | 15 天 |
| 30-100 节点 | ~50K-100K | 200 GB | 15 天 |
| 100-300 节点 | ~100K-500K | 500 GB-1TB | 15 天 |
| > 300 节点 | 500K+ | 用 Thanos/Cortex/Mimir | 长期存储 |

**修复**：

```yaml
# Helm values.yaml
prometheus:
  prometheusSpec:
    retention: 15d                    # 本地保留 15 天
    retentionSize: 80GB              # 磁盘使用超过 80GB 时自动清理旧数据
    storageSpec:
      volumeClaimTemplate:
        spec:
          storageClassName: fast-ssd
          accessModes: ["ReadWriteOnce"]
          resources:
            requests:
              storage: 200Gi
    # 开启压缩和降采样（减少历史数据占用）
    enableFeatures:
      - memory-snapshot-on-shutdown   # 重启时保存内存状态，加快恢复
```

---

### 坑 5：告警风暴——凌晨 3 点收到 200 条告警

**现象**：某个核心节点出问题，上面的 50 个 Pod 全部异常，每个 Pod 触发 3-4 条告警，瞬间收到 200 条飞书消息。

**原因**：没有配置告警分组和抑制规则。

**修复**：

1. **Alertmanager 分组**：把相关的告警合并成一条通知。

```yaml
route:
  group_by: ['alertname', 'namespace']   # 按 alert 名和 namespace 分组
  group_wait: 30s                          # 等 30 秒收集同组告警
  group_interval: 5m                       # 每 5 分钟最多发一条
```

2. **抑制规则**：上层告警触发时，自动静默下层告警。

```yaml
inhibit_rules:
  # 节点宕机时，不告警上面的 Pod 问题
  - source_matchers:
      - alertname = "NodeDown"
    target_matchers:
      - alertname =~ "PodCrashLoopBackOff|DeploymentReplicasMismatch|ServiceNoTraffic"
    equal: ['instance']

  # API Server 不可用时，不告警各服务错误率
  - source_matchers:
      - alertname = "APIServerDown"
    target_matchers:
      - alertname =~ "HighErrorRate|HighLatencyP99"
```

3. **维护期静默**：在计划维护期间临时静默告警。

```bash
# 在 Alertmanager Web UI 创建静默规则
# 访问 http://localhost:9093/#/silences
# 点击 New Silence，设置匹配条件和持续时间
```

---

### 坑 6：kube-state-metrics 指标延迟，告警误报

**现象**：Deployment 刚滚动更新时，告警 `DeploymentReplicasMismatch` 误报。

**原因**：kube-state-metrics 从 API Server list/watch 资源，有一定的传播延迟。滚动更新期间，期望副本数和可用副本数短暂不匹配是正常的。

**修复**：调整告警的 `for` 持续时间，给系统足够的缓冲。

```yaml
# ❌ 太敏感：1 分钟就告警
- alert: DeploymentReplicasMismatch
  expr: kube_deployment_spec_replicas != kube_deployment_status_available_replicas
  for: 1m

# ✅ 合理：给滚动更新 10 分钟缓冲期
- alert: DeploymentReplicasMismatch
  expr: kube_deployment_spec_replicas != kube_deployment_status_available_replicas
  for: 10m
```

> 💡 **通用原则**：`for` 时间至少要是你正常运维操作（部署、扩缩容、节点维护）持续时间的 2-3 倍。宁可晚 5 分钟告警，也不要频繁误报。

---

## 七、可观测性工具链全景：Prometheus 的位置

在本篇结束之前，我们拉远视角，看看 Prometheus 在整个 K8s 可观测性体系中的位置：

```
┌───────────────────────────────────────────────────────────────┐
│                    K8s 可观测性三大支柱                         │
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │   Metrics    │  │    Logs      │  │   Traces     │        │
│  │  (指标)       │  │   (日志)      │  │  (链路追踪)   │        │
│  │              │  │              │  │              │        │
│  │ Prometheus   │  │ Loki / EFK   │  │ Jaeger /     │        │
│  │ ↓            │  │ ↓            │  │ Tempo /      │        │
│  │ Grafana      │  │ Kibana       │  │ SkyWalking   │        │
│  │              │  │              │  │              │        │
│  │ "发生了什么" │  │ "细节是什么"│  │ "在哪断裂的"│        │
│  └──────────────┘  └──────────────┘  └──────────────┘        │
│                                                               │
│  ┌───────────────────────────────────────────────────────┐   │
│  │              Event (事件)                               │   │
│  │  K8s Events → 为什么 Pod 被驱逐？为什么调度失败？        │   │
│  └───────────────────────────────────────────────────────┘   │
└───────────────────────────────────────────────────────────────┘
```

- **Metrics（指标）**：告诉你 **发生了什么**——CPU 高了、错误率升了
- **Logs（日志）**：告诉你 **细节是什么**——异常堆栈、请求参数
- **Traces（链路追踪）**：告诉你 **在哪断裂的**——一个请求经过 5 个服务，第 3 个超时了
- **Events（事件）**：告诉你 **K8s 层面的原因**——为什么 Pod 被 OOMKilled、为什么调度失败

Prometheus 解决了 Metrics 这一环。接下来的文章会逐步覆盖 Logs 和 Traces。

---

## 总结

我们来把本篇的核心知识点浓缩成一张表：

| 知识点 | 关键内容 |
|-------|---------|
| **应用指标暴露** | Java 用 Micrometer、Python 用 prometheus-client、Go 用 client_golang |
| **ServiceMonitor** | 声明式管理采集目标，通过 Service 发现 Pod |
| **PodMonitor** | 直接从 Pod 采集，不需要经过 Service |
| **Relabeling** | target relabeling（采集前）+ metric relabeling（存储前），加工/过滤标签 |
| **PromQL 基础** | rate() → Counter 增长率；histogram_quantile() → 分位数 |
| **四维度查询** | 集群 → 节点 → Pod → 应用，从宏观到微观 |
| **Recording Rule** | 预计算复杂查询，加速 Grafana 面板 |
| **告警分级** | P0(立即) / P1(15min) / P2(1h) / P3(4h) |
| **PrometheusRule** | 声明式告警规则，用 K8s YAML 管理 |
| **Alertmanager** | 分组(group_by)、抑制(inhibit)、静默(silence)、路由(routing) |
| **高基数标签** | ⚠️ 绝不要用 user_id / trace_id / request_id 作为标签 |
| **Histogram 桶** | 必须匹配实际延迟分布，否则分位数计算全是错的 |
| **容量规划** | 估算时间序列数 × 采样频率 × 保留天数 |

**本篇实战命令速查**：

```bash
# 查看 Prometheus 采集的所有 target
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090
# 浏览器打开 http://localhost:9090/targets

# 查看当前加载的告警规则
kubectl get prometheusrule -A

# 查看 Alertmanager 状态
kubectl port-forward -n monitoring svc/kube-prometheus-stack-alertmanager 9093:9093
# 浏览器打开 http://localhost:9093

# 查看 Prometheus 时间序列数量
curl -s 'http://localhost:9090/api/v1/query?query=count(%7B__name__%3D~".*%22%7D)' | jq

# 分析 TSDB 占用
kubectl exec -n monitoring prometheus-0 -- ls -lh /prometheus/wal/
```

---

> **下一篇预告**：[第 25 篇：K8s 日志管理 —— EFK vs Loki，该选谁？]()
>
> 监控（Metrics）解决了"发生了什么"的问题，但还缺一块拼图——**日志**。当告警告诉你"错误率飙升"时，你需要的下一步就是看日志，找到具体的异常信息。
>
> 下一篇我们将深入 K8s 日志管理：
> - **EFK Stack**（Elasticsearch + Fluentd + Kibana）：老牌方案，功能全面但资源消耗大
> - **Grafana Loki**：轻量级新秀，与 Prometheus/Grafana 完美集成
> - 容器日志采集方案对比（Fluentd vs Fluent Bit vs Promtail）
> - 日志结构化最佳实践
> - 实战：从日志采集到查询分析的全流程
>
> 敬请期待 🚀
>
> ---
>
> **系列导航**：
> - [第 23 篇：K8s 监控全景——Prometheus + Grafana]()
> - **第 24 篇：Prometheus + K8s 深度实战（本篇）**
> - [第 25 篇：K8s 日志管理——EFK vs Loki]()（下一篇）

---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

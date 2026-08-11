# Ingress：一个域名搞定多服务路由

> 前情回顾：上一篇我们聊了 **ConfigMap 与 Secret**——配置管理的双剑客。我们学会了如何将应用配置与代码分离，如何安全地管理敏感信息，以及如何在 Pod 中注入配置。配置管理搞定了，但还有一个关键问题没解决——**外部流量如何进入集群？多个服务如何统一暴露？**

> 这就引出了 Kubernetes 集群入口的「守门人」——**Ingress**。

---

## 为什么要学 Ingress？

想象一下，你开了一家大型企业，总部在一栋写字楼的 50 层。

现在有客户要来访，你该怎么安排？

**方案一：NodePort——给每个部门开个侧门**

```
财务部：客户从 30001 侧门进
人事部：客户从 30002 侧门进
技术部：客户从 30003 侧门进
市场部：客户从 30004 侧门进
```

问题来了：客户哪记得住这么多门牌号？而且每开一个新部门，就得新开一扇门，大楼管理员（K8s 运维）要累死。

**方案二：LoadBalancer——给每个部门配专线**

```
财务部：专线 IP 1.2.3.4
人事部：专线 IP 5.6.7.8
技术部：专线 IP 9.10.11.12
...
```

更糟糕：每条专线都要向运营商申请，每个月还要付专线费。财务部门会先把你裁掉。

**方案三：Ingress——统一前台接待**

```
客户来访流程：
1. 客户只认一个地址：企业总部大楼（域名）
2. 到达前台（Ingress Controller）
3. 前台问："您找谁？"
   - 找财务？→ 转接到财务部（Service）
   - 找技术？→ 转接到技术部（Service）
   - 找 CEO？→ 转接到总裁办（Service）
```

完美！客户只需要记住一个地址，前台自动转接到对应部门。

这就是 Ingress 的核心价值：**一个入口（域名），智能路由到多个后端服务**。

```text
用户 → api.example.com/api/v1/users  → Ingress → api-service:8080
用户 → web.example.com/               → Ingress → web-service:80
用户 → app.example.com/admin           → Ingress → admin-service:3000
```

> 💡 **一句话理解**：Ingress 就是 Kubernetes 的「反向代理网关」——像 Nginx、Apache 那样，根据域名和路径把 HTTP(S) 请求路由到不同的 Service。但比手动配置 Nginx 更强大，因为它是**声明式**的，写个 YAML 就自动配置好路由规则。

---

# Block 1：Ingress 核心概念

## 1.1 什么是 Ingress？

Ingress 是 Kubernetes 中用于**管理外部访问集群内服务的 API 对象**。它提供了一种基于域名和路径的 HTTP(S) 路由机制。

核心特征：

| 特征 | 说明 |
|------|------|
| **API 资源** | Ingress 本身只是路由规则的声明 |
| **七层代理** | 工作在 OSI 模型应用层（HTTP/HTTPS） |
| **域名路由** | 基于 Host header 进行路由 |
| **路径路由** | 基于 URL path 进行路由 |
| **TLS 终止** | 统一管理 HTTPS 证书 |
| **需要 Controller** | Ingress 资源本身不干活，需要 Ingress Controller 执行 |

> ⚠️ **重要区分**：Ingress 资源 ≠ Ingress Controller
> - **Ingress 资源**：你写的 YAML，声明「我要怎么路由」
> - **Ingress Controller**：实际运行的组件（如 Nginx），读取 Ingress 资源并配置自己

## 1.2 Ingress vs Service 对比

Service 和 Ingress 都是 Kubernetes 的网络组件，但它们解决的问题不同：

```text
┌─────────────────────────────────────────────────────────────┐
│                         外部世界                             │
│                        (用户浏览器)                          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
         ┌───────────────────────┐
         │   Ingress Controller   │  ← 统一入口：域名 + 路径路由
         │      (Nginx/Traefik)   │
         └───────────┬───────────┘
                     │
      ┌──────────────┼──────────────┐
      ▼              ▼              ▼
┌──────────┐  ┌──────────┐  ┌──────────┐
│ Service A│  │ Service B│  │ Service C│  ← Service：集群内负载均衡
└─────┬────┘  └─────┬────┘  └─────┬────┘
      │             │             │
      ▼             ▼             ▼
  Pod 1,2,3     Pod 1,2,3     Pod 1,2,3  ← Pod：实际运行的容器
```

详细对比表：

| 维度 | Service (NodePort) | Service (LoadBalancer) | Ingress |
|------|-------------------|----------------------|---------|
| **工作层级** | 四层（TCP/UDP） | 四层（TCP/UDP） | 七层（HTTP/HTTPS） |
| **端口数量** | 每个 Service 一个端口 | 每个 Service 一个端口 | **全部共用 80/443** |
| **路由能力** | 只能按 IP + 端口 | 只能按 IP + 端口 | **域名 + 路径** |
| **访问方式** | `NodeIP:30001` | `LoadBalancerIP` | `api.example.com` |
| **TLS/HTTPS** | 每个 Service 自己配 | 每个 Service 自己配 | **统一配证书**，按域名分发 |
| **配置方式** | YAML | YAML | YAML（自动生成 Nginx 配置） |
| **成本** | 免费（用 NodePort） | 云厂商按 LoadBalancer 计费 | 免费（只需一个 LoadBalancer 或 NodePort） |
| **适用场景** | 简单测试、临时暴露 | 单个服务对外暴露 | **多服务统一入口，生产环境标准方案** |

> 💡 **关键认知**：Ingress **不替代 Service**！
> - Ingress 是「集群入口」——把外部流量接进来
> - Service 是「内部负载均衡」——把流量分发给 Pod
> - 它们是**协作关系**，不是替代关系
> - 流量路径：用户 → Ingress → Service → Pod

## 1.3 Ingress 解决的痛点

### 痛点一：端口爆炸

没有 Ingress 时：

```bash
# 10 个服务就要开 10 个 NodePort
$ kubectl get svc
SERVICE           TYPE        PORT(S)
api-service       NodePort    30001:30080/TCP
web-service       NodePort    30002:30080/TCP
admin-service     NodePort    30003:30080/TCP
blog-service      NodePort    30004:30080/TCP
# ... 还要记 6 个端口号
```

有了 Ingress：

```bash
# 只需要一个 Service（Ingress Controller 的 Service）
$ kubectl get svc -n ingress-nginx
NAME                       TYPE           PORT(S)
ingress-nginx-controller   LoadBalancer   80:30890/TCP,443:30891/TCP
```

用户只需要记住域名：`api.example.com`、`web.example.com`...

### 痛点二：用户体验差

没有 Ingress 时，用户访问：

```
http://192.168.1.100:30001/api/v1/users
http://192.168.1.100:30002/
http://192.168.1.100:30003/admin
```

问题：
- IP 地址不友好，不专业
- 端口号难记
- 无法使用 HTTPS（每个端口都要配证书，成本高）

有了 Ingress：

```
https://api.example.com/api/v1/users
https://web.example.com/
https://admin.example.com/admin
```

完美：专业域名、自动 HTTPS、无需记端口。

### 痛点三：证书管理噩梦

没有 Ingress 时，每个服务要单独配 HTTPS：

```nginx
# 每个服务一个 Nginx 配置
server {
    server_name api.example.com;
    ssl_certificate /certs/api.pem;
    ssl_certificate_key /certs/api.key;
    location / {
        proxy_pass http://api-service:30001;
    }
}

server {
    server_name web.example.com;
    ssl_certificate /certs/web.pem;
    ssl_certificate_key /certs/web.key;
    location / {
        proxy_pass http://web-service:30002;
    }
}
# ... 10 个服务就要 10 份配置
```

有了 Ingress，证书统一管理：

```yaml
# 一个 Ingress 配置搞定所有域名
spec:
  tls:
    - hosts:
        - api.example.com
        - web.example.com
        - admin.example.com
      secretName: tls-secret  # 一个证书覆盖多个域名
```

---

# Block 2：Ingress Controller 详解

## 2.1 Ingress Controller 是什么？

Ingress 资源本身只是一个「声明」，实际干活的是 **Ingress Controller**。

**工作流程：**

```text
1. 你写入 Ingress YAML
         │
         ▼
2. API Server 存储到 etcd
         │
         ▼
3. Ingress Controller 通过 Watch API 监听 Ingress 资源变化
         │
         ▼
4. Controller 读取 Ingress 规则，生成配置文件（如 nginx.conf）
         │
         ▼
5. Controller 重载配置，开始按规则路由流量
         │
         ▼
6. 外部请求到达 Controller，按规则转发到对应 Service
```

> 💡 **比喻**：Ingress 是「点菜单」，Ingress Controller 是「厨师」。
> - 你写下 Ingress YAML = 在菜单上写了菜品
> - Ingress Controller 看到菜单 = 开始做菜
> - 顾客请求 = 品尝菜品

## 2.2 Ingress Controller 选型

Kubernetes 支持多种 Ingress Controller，每个都有其特点：

| Controller | 特点 | 推荐场景 | GitHub Stars |
|------------|------|----------|-------------|
| **Nginx Ingress Controller** | 最成熟、文档全、社区大、功能丰富 | 通用首选，90% 场景够用 | ⭐ 16k+ |
| **Traefik** | 自动发现服务、配置热更新、内置 Dashboard | 微服务频繁变化、喜欢自动化 | ⭐ 48k+ |
| **Kong** | API 网关功能全（认证、限流、日志） | 需要 API 网关能力 | ⭐ 39k+ |
| **HAProxy Ingress** | 高性能、配置灵活 | 高性能要求场景 | ⭐ 2.6k |
| **Contour** | 基于 Envoy、支持 HTTPProxy | 需要高级路由功能 | ⭐ 3.5k |
| **Istio Gateway** | 服务网格集成、金丝雀发布 | 已用 Istio 的项目 | ⭐ 35k+ |

### Nginx Ingress Controller 详解

**为什么推荐 Nginx？**

1. **成熟稳定**：Kubernetes 官方维护，经过大量生产验证
2. **功能全面**：支持大部分 Ingress Annotation
3. **社区活跃**：问题容易找到解决方案
4. **性能良好**：Nginx 本身就是高性能反向代理
5. **文档丰富**：官方文档完善，社区文章多

**架构图：**

```text
                    ┌─────────────────┐
                    │   外部请求       │
                    │  HTTPS://域名    │
                    └────────┬────────┘
                             │
                             ▼
              ┌──────────────────────────┐
              │   LoadBalancer/NodePort  │  ← 对外暴露的 Service
              │     (80/443 端口)       │
              └────────────┬────────────┘
                           │
                           ▼
              ┌──────────────────────────┐
              │  Nginx Ingress Controller │  ← 实际处理路由
              │    (Pod × N 副本)       │
              └────────────┬────────────┘
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
    ┌──────────┐     ┌──────────┐     ┌──────────┐
    │Service A │     │Service B │     │Service C │
    └──────────┘     └──────────┘     └──────────┘
```

### Traefik 详解

**为什么选 Traefik？**

1. **自动服务发现**：自动监听 Service/Ingress 变化，无需重载
2. **配置热更新**：修改配置立即生效，无需重启
3. **内置 Dashboard**：可视化管理界面
4. **中间件丰富**：自带限流、重试、熔断等功能
5. **Let's Encrypt 集成**：自动签发和续期证书

**适合场景：**
- 微服务架构，服务频繁变更
- 需要可视化的流量管理界面
- 希望自动管理 HTTPS 证书

### Kong 详解

**为什么选 Kong？**

1. **API 网关功能**：内置认证、限流、日志、监控
2. **插件生态**：丰富的第三方插件
3. **高性能**：基于 Nginx/OpenResty
4. **企业级功能**：API 分析、开发者门户

**适合场景：**
- 需要完整的 API 网关能力
- 需要复杂的认证（OAuth2/JWT）
- 需要 API 限流和监控

## 2.3 安装 Nginx Ingress Controller

### 方式一：kubectl apply 一键安装（推荐）

```bash
# 安装 Nginx Ingress Controller（v1.10.0 版本）
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.10.0/deploy/static/provider/cloud/deploy.yaml

# 查看安装状态
kubectl get pods -n ingress-nginx
kubectl get svc -n ingress-nginx
```

预期输出：

```text
NAME                                        READY   STATUS    RESTARTS   AGE
ingress-nginx-controller-7b8f6b8c9-x2k4w   1/1     Running   0          2m

NAME                       TYPE           EXTERNAL-IP      PORT(S)
ingress-nginx-controller   LoadBalancer   203.0.113.10    80:30890/TCP,443:30891/TCP
```

### 方式二：Helm 安装

```bash
# 添加 Helm 仓库
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm repo update

# 安装
helm install ingress-nginx ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace \
  --set controller.service.type=LoadBalancer
```

### 方式三：本地测试用 NodePort

```bash
# Minikube 或本地集群，使用 NodePort 暴露
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.10.0/deploy/static/provider/baremetal/deploy.yaml

# 查看 NodePort
kubectl get svc -n ingress-nginx ingress-nginx-controller
# NAME                       TYPE       PORT(S)
# ingress-nginx-controller   NodePort   80:32080/TCP,443:32443/TCP
```

访问方式：`http://<NodeIP>:32080`

### 验证安装

```bash
# 检查 Controller Pod 是否 Running
kubectl get pods -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx

# 检查日志
kubectl logs -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx

# 检查版本
kubectl exec -n ingress-nginx <pod-name> -- /nginx-ingress-controller --version
```

> ⚠️ **常见问题**：如果 Pod 一直 Pending，可能是资源不足或节点 tainted。检查 `kubectl describe pod -n ingress-nginx <pod-name>`。

---

# Block 3：Ingress 资源详解

## 3.1 Ingress YAML 结构

最小可用 Ingress 示例：

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: my-app-ingress
  namespace: default
  annotations:                    # 注解：Controller 特定配置
    nginx.ingress.kubernetes.io/rewrite-target: /
spec:
  ingressClassName: nginx          # 指定用哪个 IngressClass（Controller）
  rules:                           # 路由规则列表
    - host: app.example.com        # 域名（可选）
      http:
        paths:
          - path: /                # 路径
            pathType: Prefix        # 路径匹配类型
            backend:
              service:
                name: web-service  # 目标 Service 名称
                port:
                  number: 80       # 目标 Service 端口
```

**字段说明：**

| 字段 | 必填 | 说明 |
|------|------|------|
| `apiVersion` | ✅ | `networking.k8s.io/v1`（K8s 1.19+） |
| `kind` | ✅ | `Ingress` |
| `metadata.name` | ✅ | Ingress 资源名称 |
| `metadata.annotations` | ❌ | Controller 特定配置 |
| `spec.ingressClassName` | ⚠️ | 指定 IngressClass（推荐，避免默认值混乱） |
| `spec.rules` | ✅ | 路由规则列表 |
| `spec.tls` | ❌ | HTTPS 配置 |

## 3.2 pathType 三种匹配模式

Kubernetes 1.19 引入了 `pathType` 字段，定义路径匹配行为：

### Prefix（前缀匹配）- 最常用

```yaml
path: /api
pathType: Prefix
```

匹配规则：
- `/api` ✅ 匹配
- `/api/` ✅ 匹配
- `/api/v1/users` ✅ 匹配
- `/api/v2/posts` ✅ 匹配
- `/api_old` ❌ 不匹配（注意下划线）

**使用场景：**
```yaml
# API 服务统一前缀
- path: /api
  pathType: Prefix
  backend:
    service:
      name: api-service
      port:
        number: 3000
```

### Exact（精确匹配）

```yaml
path: /health
pathType: Exact
```

匹配规则：
- `/health` ✅ 匹配
- `/health/` ❌ 不匹配
- `/healthz` ❌ 不匹配

**使用场景：**
```yaml
# 健康检查端点
- path: /health
  pathType: Exact
  backend:
    service:
      name: health-service
      port:
        number: 8080
```

### ImplementationSpecific（实现特定）

```yaml
path: /
pathType: ImplementationSpecific
```

匹配行为由 Ingress Controller 决定。Nginx 下等价于 `Prefix`。

**不推荐使用**：行为不确定，不同 Controller 实现不同。

### 路径匹配优先级

```yaml
rules:
  - http:
      paths:
        # 优先级 1：更长路径优先
        - path: /api/v1
          pathType: Prefix
          backend:
            service:
              name: api-v1-service

        # 优先级 2：较短路径后匹配
        - path: /api
          pathType: Prefix
          backend:
            service:
              name: api-base-service
```

请求 `/api/v1/users` 会匹配到 `api-v1-service`，而不是 `api-base-service`。

> 💡 **最佳实践**：优先用 `Prefix` + 具体路径，避免 `/api` 误匹配 `/api_old`。

## 3.3 Host 多域名路由

同一个 Ingress 可以处理多个域名：

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: multi-domain-ingress
spec:
  ingressClassName: nginx
  rules:
    # 域名 1：主站
    - host: www.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: web-service
                port:
                  number: 80

    # 域名 2：API 子域名
    - host: api.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: api-service
                port:
                  number: 3000

    # 域名 3：管理后台
    - host: admin.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: admin-service
                port:
                  number: 8080
```

路由效果：

| 请求 | 目标 Service |
|------|-------------|
| `http://www.example.com/` | web-service:80 |
| `http://api.example.com/users` | api-service:3000 |
| `http://admin.example.com/` | admin-service:8080 |

## 3.4 同域名多路径路由

同一个域名下，不同路径路由到不同服务：

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: single-app-ingress
spec:
  ingressClassName: nginx
  rules:
    - host: app.example.com
      http:
        paths:
          # 路径 1：静态资源
          - path: /static
            pathType: Prefix
            backend:
              service:
                name: static-service
                port:
                  number: 80

          # 路径 2：API 服务
          - path: /api
            pathType: Prefix
            backend:
              service:
                name: api-service
                port:
                  number: 3000

          # 路径 3：默认路由（放最后）
          - path: /
            pathType: Prefix
            backend:
              service:
                name: frontend-service
                port:
                  number: 80
```

路由效果：

| 请求 | 目标 Service |
|------|-------------|
| `http://app.example.com/static/logo.png` | static-service:80 |
| `http://app.example.com/api/v1/users` | api-service:3000 |
| `http://app.example.com/` | frontend-service:80 |

> ⚠️ **注意顺序**：较长路径放在前面，`/` 通用路径放在最后，否则 `/` 会匹配所有请求！

---

# Block 4：实战案例

## 4.1 实战一：前后端分离项目

**场景**：一个典型的 Web 应用，包含前端（React）、后端 API（Go）、管理后台（Vue）。

**架构图：**

```text
            用户访问 app.example.com
                      │
                      ▼
         ┌──────────────────────┐
         │   Ingress Controller   │
         └───────────┬───────────┘
                     │
      ┌──────────────┼──────────────┐
      ▼              ▼              ▼
┌──────────┐   ┌──────────┐   ┌──────────┐
│ Frontend │   │   API    │   │  Admin   │
│ Service  │   │ Service  │   │ Service  │
└──────────┘   └──────────┘   └──────────┘
```

**完整 YAML：**

```yaml
---
# 1. Frontend Deployment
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
      - name: frontend
        image: myapp/frontend:v1.0.0
        ports:
        - containerPort: 80
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 256Mi
---
# 2. Frontend Service
apiVersion: v1
kind: Service
metadata:
  name: frontend-service
spec:
  selector:
    app: frontend
  ports:
  - port: 80
    targetPort: 80
---
# 3. API Deployment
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
        image: myapp/api:v1.0.0
        ports:
        - containerPort: 3000
        env:
        - name: DB_HOST
          value: mysql.default.svc.cluster.local
        - name: REDIS_HOST
          value: redis.default.svc.cluster.local
        resources:
          requests:
            cpu: 200m
            memory: 256Mi
          limits:
            cpu: 1000m
            memory: 512Mi
---
# 4. API Service
apiVersion: v1
kind: Service
metadata:
  name: api-service
spec:
  selector:
    app: api
  ports:
  - port: 3000
    targetPort: 3000
---
# 5. Admin Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: admin
  labels:
    app: admin
spec:
  replicas: 2
  selector:
    matchLabels:
      app: admin
  template:
    metadata:
      labels:
        app: admin
    spec:
      containers:
      - name: admin
        image: myapp/admin:v1.0.0
        ports:
        - containerPort: 8080
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 256Mi
---
# 6. Admin Service
apiVersion: v1
kind: Service
metadata:
  name: admin-service
spec:
  selector:
    app: admin
  ports:
  - port: 8080
    targetPort: 8080
---
# 7. Ingress - 统一入口
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app-ingress
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/rewrite-target: /$2
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - app.example.com
      secretName: app-tls-cert
  rules:
    - host: app.example.com
      http:
        paths:
          # 前端：根路径
          - path: /
            pathType: Prefix
            backend:
              service:
                name: frontend-service
                port:
                  number: 80

          # API：/api 路径
          - path: /api(/|$)(.*)
            pathType: Prefix
            backend:
              service:
                name: api-service
                port:
                  number: 3000

          # 管理后台：/admin 路径
          - path: /admin(/|$)(.*)
            pathType: Prefix
            backend:
              service:
                name: admin-service
                port:
                  number: 8080
```

**访问测试：**

```bash
# 1. 创建所有资源
kubectl apply -f app-stack.yaml

# 2. 等待 Pod 就绪
kubectl wait --for=condition=ready pod -l app=frontend --timeout=300s
kubectl wait --for=condition=ready pod -l app=api --timeout=300s

# 3. 查看路由规则
kubectl describe ingress app-ingress

# 4. 测试访问
curl -k https://app.example.com/
curl -k https://app.example.com/api/v1/users
curl -k https://app.example.com/admin/dashboard
```

## 4.2 实战二：多租户 SaaS 应用

**场景**：一个 SaaS 平台，每个客户有独立的子域名（`tenant1.saas.com`, `tenant2.saas.com`），但后端是同一套服务。

**策略**：使用 Ingress 的 Host 路由 + 统一后端，通过 Cookie/Header 区分租户。

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: saas-ingress
  annotations:
    # 提取子域名作为请求头
    nginx.ingress.kubernetes.io/configuration-snippet: |
      more_set_headers "X-Tenant-ID: $host";
spec:
  ingressClassName: nginx
  rules:
    # 租户 1
    - host: tenant1.saas.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: saas-app-service
                port:
                  number: 8080

    # 租户 2
    - host: tenant2.saas.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: saas-app-service
                port:
                  number: 8080

    # 租户 3
    - host: tenant3.saas.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: saas-app-service
                port:
                  number: 8080
```

**应用层读取租户 ID：**

```go
// Go 示例
tenantID := r.Header.Get("X-Tenant-ID")
// tenant1.saas.com → tenant1.saas.com
// 解析获取租户标识
parts := strings.Split(tenantID, ".")
tenant := parts[0]  // tenant1

// 根据租户路由到不同的数据源
db := getDBForTenant(tenant)
```

## 4.3 实战三：金丝雀发布（Canary Deployment）

**场景**：新版本 v2.0 只让 10% 的流量访问，其余 90% 仍用 v1.0。

**策略**：使用 Nginx Ingress 的 Canary Annotation。

```yaml
---
# v1.0 版本（稳定版）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp-v1
spec:
  replicas: 10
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
        image: myapp:v1.0.0
        ports:
        - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: myapp-service
spec:
  selector:
    app: myapp
  ports:
  - port: 80
---
# v2.0 版本（金丝雀）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp-v2
spec:
  replicas: 2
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
        image: myapp:v2.0.0
        ports:
        - containerPort: 80
---
# Ingress - 主路由（v1.0）
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: myapp-ingress
spec:
  ingressClassName: nginx
  rules:
    - host: app.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: myapp-service
                port:
                  number: 80
---
# Ingress - 金丝雀规则（v2.0）
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: myapp-canary-ingress
  annotations:
    # 启用金丝雀
    nginx.ingress.kubernetes.io/canary: "true"
    # 10% 流量到金丝雀
    nginx.ingress.kubernetes.io/canary-weight: "10"
    # 可选：只对匹配 Cookie 的用户启用新版本
    # nginx.ingress.kubernetes.io/canary-by-cookie: "canary_user"
    # 可选：只对匹配 Header 的请求启用新版本
    # nginx.ingress.kubernetes.io/canary-by-header: "X-Canary"
    # nginx.ingress.kubernetes.io/canary-by-header-value: "true"
spec:
  ingressClassName: nginx
  rules:
    - host: app.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: myapp-service
                port:
                  number: 80
```

**验证金丝雀：**

```bash
# 发送 100 个请求，检查有多少到 v2.0
for i in {1..100}; do
  curl -s https://app.example.com/api/version | grep -q "v2.0" && echo "v2" || echo "v1"
done | sort | uniq -c

# 预期输出：
#  90 v1
#  10 v2
```

**灰度策略：**

1. **第一天**：`canary-weight: "5"` - 5% 流量
2. **第三天**：`canary-weight: "10"` - 10% 流量
3. **第五天**：`canary-weight: "50"` - 50% 流量
4. **第七天**：删除金丝雀 Ingress，v2.0 接管全部流量

---

# Block 5：HTTPS/TLS 配置

## 5.1 为什么需要 HTTPS？

生产环境**必须**使用 HTTPS：
- **数据安全**：防止中间人攻击，保护用户隐私
- **信任背书**：浏览器显示安全锁，用户更信任
- **SEO 优势**：搜索引擎优先收录 HTTPS 站点
- **合规要求**：GDPR、PCI DSS 等法规强制要求

## 5.2 TLS Secret 创建

### 方式一：已有证书（自签名或商业证书）

```bash
# 假设你有证书文件：cert.pem 和私钥：key.pem
kubectl create secret tls app-tls-cert \
  --cert=cert.pem \
  --key=key.pem \
  -n default

# 验证
kubectl get secret app-tls-cert -o yaml
```

**证书文件要求：**
- `--cert`：公钥证书（.pem 或 .crt）
- `--key`：私钥（.pem 或 .key）
- 证书必须包含对应域名的 CN 或 SAN

### 方式二：自签名证书（测试用）

```bash
# 生成自签名证书
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout tls.key \
  -out tls.crt \
  -subj "/CN=app.example.com/O=MyCompany"

# 创建 Secret
kubectl create secret tls self-signed-cert \
  --cert=tls.crt \
  --key=tls.key
```

### 方式三：Let's Encrypt 自动签发（推荐生产）

使用 **cert-manager** 自动签发和续期证书：

```bash
# 1. 安装 cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# 2. 创建 ClusterIssuer（Let's Encrypt 签发者）
cat > letsencrypt-prod.yaml << 'EOF'
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: admin@example.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx
EOF

kubectl apply -f letsencrypt-prod.yaml

# 3. 在 Ingress 中注解启用
```

**Ingress 配置：**

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app-ingress
  annotations:
    # cert-manager 注解
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - app.example.com
      secretName: app-tls-cert  # cert-manager 自动创建
  rules:
    - host: app.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: web-service
                port:
                  number: 80
```

> 💡 **cert-manager 的好处**：
> - 自动签发免费证书（Let's Encrypt）
> - 自动续期（过期前 30 天自动更新）
> - 支持 ACME 协议的多种验证方式（HTTP-01、DNS-01）

## 5.3 Ingress TLS 配置详解

### 单域名证书

```yaml
spec:
  tls:
    - hosts:
        - app.example.com
      secretName: app-tls-cert
```

### 多域名证书（SAN 证书）

如果证书包含多个域名（Subject Alternative Names）：

```yaml
spec:
  tls:
    - hosts:
        - app.example.com
        - www.example.com
        - api.example.com
      secretName: multi-domain-cert
```

### 通配符证书

```yaml
spec:
  tls:
    - hosts:
        - "*.example.com"  # 匹配所有 example.com 子域名
        - example.com
      secretName: wildcard-cert
```

> ⚠️ **注意**：`*.example.com` 不匹配 `example.com`，需要显式添加。

### 多证书（不同域名用不同证书）

```yaml
spec:
  tls:
    # 证书 1：主站
    - hosts:
        - app.example.com
        - www.example.com
      secretName: main-cert

    # 证书 2：API
    - hosts:
        - api.example.com
      secretName: api-cert

    # 证书 3：管理后台
    - hosts:
        - admin.example.com
      secretName: admin-cert
  rules:
    # ... 路由规则
```

### HTTP 自动跳转 HTTPS

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    # 可选：只跳转特定路径
    # nginx.ingress.kubernetes.io/ssl-redirect: "false"  # 关闭全局跳转
```

## 5.4 验证 HTTPS 配置

```bash
# 1. 检查 Ingress 状态
kubectl get ingress app-ingress

# 2. 测试 HTTP → HTTPS 跳转
curl -I http://app.example.com
# 预期：HTTP/1.1 308 Permanent Redirect
# Location: https://app.example.com/

# 3. 测试 HTTPS（忽略自签名证书）
curl -k https://app.example.com

# 4. 检查证书详情（需信任证书）
openssl s_client -connect app.example.com:443 -servername app.example.com

# 5. 检查 cert-manager 状态
kubectl get certificate
kubectl describe certificate app-tls-cert
```

---

# Block 6：Nginx Annotations 进阶

## 6.1 为什么需要 Annotations？

Ingress 标准字段只定义了通用功能。各 Ingress Controller 通过 **Annotations** 提供高级特性。

Nginx Ingress Controller 支持上百个注解，可以实现：
- 路径重写
- 限流保护
- CORS 跨域
- 认证鉴权
- 会话保持
- 请求/响应头修改
- 白名单/黑名单
- 超时控制

## 6.2 常用 Annotations 速查表

| 注解 | 功能 | 示例值 |
|------|------|--------|
| **路径重写** |||
| `nginx.ingress.kubernetes.io/rewrite-target` | 重写目标路径 | `/$2` |
| `nginx.ingress.kubernetes.io/use-regex` | 启用正则表达式 | `"true"` |
| **HTTPS/TLS** |||
| `nginx.ingress.kubernetes.io/ssl-redirect` | HTTP 自动跳转 HTTPS | `"true"` |
| `nginx.ingress.kubernetes.io/force-ssl-redirect` | 强制跳转（含 POST） | `"true"` |
| **访问控制** |||
| `nginx.ingress.kubernetes.io/whitelist-source-range` | IP 白名单 | `"10.0.0.0/8,192.168.0.0/16"` |
| `nginx.ingress.kubernetes.io/denylist-source-range` | IP 黑名单 | `"1.2.3.4,5.6.7.0/24"` |
| **限流保护** |||
| `nginx.ingress.kubernetes.io/limit-rps` | 每秒请求数限制 | `"100"` |
| `nginx.ingress.kubernetes.io/limit-rpm` | 每分钟请求数限制 | `"1000"` |
| `nginx.ingress.kubernetes.io/limit-connections` | 并发连接数限制 | `"50"` |
| **CORS 跨域** |||
| `nginx.ingress.kubernetes.io/enable-cors` | 开启 CORS | `"true"` |
| `nginx.ingress.kubernetes.io/cors-allow-origin` | 允许的源 | `"https://app.example.com"` |
| `nginx.ingress.kubernetes.io/cors-allow-methods` | 允许的方法 | `"GET, POST, OPTIONS"` |
| **请求体限制** |||
| `nginx.ingress.kubernetes.io/proxy-body-size` | 请求体大小限制 | `"50m"` |
| `nginx.ingress.kubernetes.io/proxy-buffer-size` | 缓冲区大小 | `"16k"` |
| **超时控制** |||
| `nginx.ingress.kubernetes.io/proxy-connect-timeout` | 连接超时 | `"30"` |
| `nginx.ingress.kubernetes.io/proxy-send-timeout` | 发送超时 | `"60"` |
| `nginx.ingress.kubernetes.io/proxy-read-timeout` | 读取超时 | `"60"` |
| **会话保持** |||
| `nginx.ingress.kubernetes.io/affinity` | 会话保持模式 | `"cookie"` |
| `nginx.ingress.kubernetes.io/session-cookie-name` | Cookie 名称 | `"route"` |
| `nginx.ingress.kubernetes.io/session-cookie-expires` | Cookie 过期时间 | `"172800"` |
| **认证鉴权** |||
| `nginx.ingress.kubernetes.io/auth-url` | 外部认证服务 URL | `"http://auth-service/validate"` |
| `nginx.ingress.kubernetes.io/auth-signin` | 认证失败跳转 URL | `"https://login.example.com"` |
| **自定义配置** |||
| `nginx.ingress.kubernetes.io/configuration-snippet` | 直接插入 Nginx 配置片段 | `"more_set_headers..."` |

## 6.3 实战：组合使用 Annotations

### 场景一：API 网关配置

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-gateway
  annotations:
    # HTTPS 重定向
    nginx.ingress.kubernetes.io/ssl-redirect: "true"

    # CORS 配置
    nginx.ingress.kubernetes.io/enable-cors: "true"
    nginx.ingress.kubernetes.io/cors-allow-origin: "*"
    nginx.ingress.kubernetes.io/cors-allow-methods: "GET, POST, PUT, DELETE, OPTIONS"
    nginx.ingress.kubernetes.io/cors-allow-headers: "DNT,X-CustomHeader,Keep-Alive,User-Agent,X-Requested-With,If-Modified-Since,Cache-Control,Content-Type,Authorization"

    # 限流：每秒 100 请求
    nginx.ingress.kubernetes.io/limit-rps: "100"

    # 请求体大小：允许 50MB（用于文件上传）
    nginx.ingress.kubernetes.io/proxy-body-size: "50m"

    # 超时配置
    nginx.ingress.kubernetes.io/proxy-connect-timeout: "30"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "60"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "60"

    # 添加自定义响应头
    nginx.ingress.kubernetes.io/configuration-snippet: |
      more_set_headers "X-API-Version: v1.0";
      more_set_headers "X-Powered-By: MyAPI";
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - api.example.com
      secretName: api-tls-cert
  rules:
    - host: api.example.com
      http:
        paths:
          - path: /api(/|$)(.*)
            pathType: Prefix
            backend:
              service:
                name: api-service
                port:
                  number: 3000
```

### 场景二：需要认证的管理后台

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: admin-ingress
  annotations:
    # 外部认证：先到 auth-service 验证
    nginx.ingress.kubernetes.io/auth-url: "http://auth-service.default.svc.cluster.local/validate"
    nginx.ingress.kubernetes.io/auth-signin: "https://login.example.com?redirect=$scheme://$host$request_uri"

    # 认证通过后，会话保持
    nginx.ingress.kubernetes.io/affinity: "cookie"
    nginx.ingress.kubernetes.io/session-cookie-name: "admin_session"
    nginx.ingress.kubernetes.io/session-cookie-expires: "7200"  # 2 小时

    # 管理后台只允许内网访问
    nginx.ingress.kubernetes.io/whitelist-source-range: "10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - admin.example.com
      secretName: admin-tls-cert
  rules:
    - host: admin.example.com
      http:
        paths:
          - path: /admin
            pathType: Prefix
            backend:
              service:
                name: admin-service
                port:
                  number: 8080
```

**工作流程：**

```text
1. 用户访问 https://admin.example.com/admin
                      │
                      ▼
2. Ingress Controller 拦截，转发到 auth-url 验证
                      │
                      ▼
3. auth-service 检查 Cookie/Token
   │
   ├─ 未认证 → 返回 302 跳转到 auth-signin (login.example.com)
   │
   └─ 已认证 → 返回 200，继续请求
                      │
                      ▼
4. 请求转发到 admin-service
```

### 场景三：大文件上传服务

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: upload-ingress
  annotations:
    # 允许大请求体（100MB）
    nginx.ingress.kubernetes.io/proxy-body-size: "100m"

    # 增大缓冲区
    nginx.ingress.kubernetes.io/proxy-buffer-size: "32k"
    nginx.ingress.kubernetes.io/proxy-buffers-number: "8 32k"

    # 延长超时时间（上传可能很慢）
    nginx.ingress.kubernetes.io/proxy-connect-timeout: "60"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "600"   # 10 分钟
    nginx.ingress.kubernetes.io/proxy-read-timeout: "600"   # 10 分钟

    # 禁用限流
    nginx.ingress.kubernetes.io/limit-rps: "0"
spec:
  ingressClassName: nginx
  rules:
    - host: upload.example.com
      http:
        paths:
          - path: /upload
            pathType: Prefix
            backend:
              service:
                name: upload-service
                port:
                  number: 9000
```

---

# Block 7：IngressClass 与多 Controller

## 7.1 IngressClass 是什么？

Kubernetes 1.18 引入了 **IngressClass** 资源，用于指定使用哪个 Ingress Controller。

**为什么需要 IngressClass？**

早期 Kubernetes 用 `kubernetes.io/ingress.class` 注解指定 Controller，但这不规范。IngressClass 提供了标准化的方式。

## 7.2 创建 IngressClass

```yaml
apiVersion: networking.k8s.io/v1
kind: IngressClass
metadata:
  name: nginx-internal
  annotations:
    ingressclass.kubernetes.io/is-default-class: "true"
spec:
  controller: k8s.io/ingress-nginx  # Controller 标识

---
apiVersion: networking.k8s.io/v1
kind: IngressClass
metadata:
  name: nginx-external
spec:
  controller: k8s.io/ingress-nginx
  parameters:
    # 自定义参数（需 Controller 支持）
    apiGroup: k8s.nginx.org
    kind: IngressParameters
    name: external-params
```

**常用 Controller 标识：**

| Controller | 标识符 |
|------------|--------|
| Nginx Ingress | `k8s.io/ingress-nginx` |
| Traefik | `traefik.io/ingress-controller` |
| Kong | `kong.konghq.com/ingress-controller` |
| HAProxy | `haproxy.org/ingress-controller` |

## 7.3 多 Controller 共存

**场景**：内网用 Nginx，外网用 Traefik。

```yaml
---
# Ingress 1：内网服务
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: internal-api
spec:
  ingressClassName: nginx-internal
  rules:
    - host: api.internal.local
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: api-service
                port:
                  number: 3000

---
# Ingress 2：外网服务
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: external-web
spec:
  ingressClassName: traefik-external
  tls:
    - hosts:
        - www.example.com
      secretName: web-tls
  rules:
    - host: www.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: web-service
                port:
                  number: 80
```

> 💡 **设计原则**：不同环境（内/外网）或不同需求（性能/功能）用不同 Controller，避免单一 Controller 负担过重。

---

# Block 8：故障排查

## 8.1 Ingress 创建了但访问不通？

### 检查清单

```bash
# 1. Ingress Controller Pod 是否 Running？
kubectl get pods -n ingress-nginx
# 预期：ingress-nginx-controller-*  1/1  Running

# 如果 Pending 或 CrashLoopBackOff，查看日志
kubectl logs -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx

# 2. Ingress Controller 的 Service 是否有 External IP？
kubectl get svc -n ingress-nginx ingress-nginx-controller
# NAME                       TYPE           EXTERNAL-IP      PORT(S)
# ingress-nginx-controller   LoadBalancer   203.0.113.10    80:30890/TCP,443:30891/TCP

# 如果 EXTERNAL-IP 是 <pending>：
# - 检查云厂商 LoadBalancer 支持
# - 或改用 NodePort

# 3. Ingress 资源是否正常？
kubectl get ingress my-app
# NAME     CLASS   HOSTS              ADDRESS         PORTS   AGE
# my-app   nginx   app.example.com    203.0.113.10    80      5m

# 如果 ADDRESS 列为空 → Controller 没关联上
# 检查 ingressClassName 是否匹配

# 4. DNS 是否解析到正确 IP？
nslookup app.example.com
# 应该解析到 Ingress Controller Service 的 External IP

# 5. 查看 Ingress 详细信息
kubectl describe ingress my-app
# 关注：
# - Rules 里的 host + path 匹配
# - Backend 的 Service + Port 是否正确
# - Events 中是否有错误
```

### 常见问题

| 问题 | 原因 | 解决 |
|------|------|------|
| ADDRESS 列为空 | `ingressClassName` 不匹配或未设置 | 检查 IngressClass 是否存在 |
| 连接被拒绝 | Controller Service 没有暴露 | 检查 Service 类型（LoadBalancer/NodePort） |
| DNS 无法解析 | 域名没配置或 DNS 缓存 | 配置 DNS 或用 `/etc/hosts` 测试 |

## 8.2 404 Not Found？

### 原因排查

```bash
# 1. 检查 path 是否匹配
kubectl describe ingress my-app | grep -A 10 "Rules:"
# 确认请求的 path 在规则中

# 2. 检查后端 Service 是否有 Endpoints
kubectl get endpoints <service-name>
# NAME           ENDPOINTS                      AGE
# web-service    10.244.1.5:80,10.244.2.6:80   1d

# 如果 ENDPOINTS 为空 → Service selector 没匹配到 Pod

# 3. 检查 Pod 是否 Ready
kubectl get pods -l app=web
# NAME                  READY   STATUS
# web-7d8c9f5b4-abc12   1/1     Running

# 如果 READY 为 0/1 → Pod 可能健康检查失败

# 4. 检查 Pod 日志
kubectl logs <pod-name> -c <container-name>

# 5. 检查 Ingress Controller 日志
kubectl logs -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx --tail=100
# 查找请求日志，确认是否到达 Controller
```

### 调试技巧

**启用 Ingress Controller 的访问日志：**

```yaml
# 编辑 Controller Deployment
kubectl edit deployment ingress-nginx-controller -n ingress-nginx

# 添加参数
spec:
  template:
    spec:
      containers:
      - args:
        - /nginx-ingress-controller
        - --enable-ssl-passthrough=false
        - --log-level=info          # 改为 debug 看更多日志
        - --v=2                     # 日志详细程度
```

## 8.3 502 Bad Gateway？

**原因**：后端服务不可用或未响应。

### 排查步骤

```bash
# 1. 检查后端 Pod 是否正常
kubectl get pods -l app=api
kubectl describe pod <api-pod>

# 2. 检查 Pod 日志
kubectl logs <api-pod> --tail=50

# 3. 检查 Service 端口是否正确
kubectl get svc api-service
# 确认 port 和 targetPort

# 4. 从 Pod 内部测试 Service 连通性
kubectl run -it --rm debug --image=busybox --restart=Never -- sh
# 进入容器后
wget -O- http://api-service:3000/health

# 5. 检查 Service Endpoints
kubectl get endpoints api-service
# 确认 Pod IP:Port 是否正确

# 6. 检查健康配置
kubectl describe pod <api-pod> | grep -A 5 "Readiness\|Liveness"
```

### 常见原因

| 原因 | 检查 | 解决 |
|------|------|------|
| Pod 崩溃 | `kubectl get pods` | 修复应用崩溃问题 |
| 健康检查失败 | `kubectl describe pod` | 调整健康检查参数或修复应用 |
| 端口不匹配 | Service `port` ≠ Pod `containerPort` | 修正端口配置 |
| Service selector 错误 | Endpoints 为空 | 修正 selector 标签 |

## 8.4 503 Service Temporarily Unavailable？

**原因**：没有可用的后端 Pod。

### 排查

```bash
# 1. 检查 Deployment 副本数
kubectl get deployment <deployment-name>
# DESIRED   CURRENT   READY   AGE
# 3         3         0       10m

# 如果 READY 为 0 → Pod 启动失败

# 2. 检查 Pod 状态
kubectl get pods
# 查看是否有 ImagePullBackOff、CrashLoopBackOff

# 3. 检查资源不足
kubectl describe node | grep -A 5 "Allocated resources"
```

---

# Block 9：Ingress vs NodePort vs LoadBalancer 选择指南

## 9.1 决策树

```text
需要暴露服务到外部？
         │
         ├─ 本地开发/测试？
         │   └─→ NodePort 或 kubectl port-forward
         │
         ├─ 生产环境，HTTP(S) 服务？
         │   └─→ Ingress（推荐）
         │
         ├─ 非 HTTP 服务（TCP/UDP）？
         │   └─→ LoadBalancer 或 NodePort
         │
         ├─ 只有一个服务，简单场景？
         │   └─→ LoadBalancer（如果云厂商支持）
         │
         └─ 需要高级路由（金丝雀、A/B 测试）？
             └─→ Ingress + 高级 Controller（如 Traefik、Istio Gateway）
```

## 9.2 详细对比

| 场景 | 推荐方案 | 原因 | 成本 |
|------|---------|------|------|
| **本地开发** | NodePort 或 `kubectl port-forward` | 简单直接，无需额外组件 | 免费 |
| **测试环境** | NodePort | 快速验证，不影响环境 | 免费 |
| **生产环境 HTTP 服务** | **Ingress** | 域名路由、统一 TLS、标准方案 | 1 个 LoadBalancer 费用 |
| **生产环境 TCP 服务** | LoadBalancer 或 NodePort | Ingress 主要处理 HTTP(S) | 每服务 1 个 LB |
| **微服务（多个服务）** | Ingress | 统一入口，节省成本 | 1 个 LB |
| **需要 API 网关** | Kong Ingress | 内置认证、限流、日志 | 1 个 LB |
| **已用 Istio** | Istio Gateway | 统一用服务网格方案 | 依赖 Istio |
| **非 HTTP 应用** | LoadBalancer | 如数据库、游戏服务器 | 1 个 LB |

## 9.3 成本对比

假设有 10 个服务：

| 方案 | LoadBalancer 数量 | 月成本（假设 $20/LB） |
|------|-------------------|---------------------|
| 每服务一个 LoadBalancer | 10 | $200/月 |
| Ingress（1 个 LB） | 1 | $20/月 |

> 💡 **结论**：多服务场景用 Ingress，成本降低 90%！

---

# Block 10：常见踩坑

## 坑 1：Ingress 资源创建了但 ADDRESS 为空

**现象：**

```bash
$ kubectl get ingress my-app
NAME     CLASS   HOSTS              ADDRESS   PORTS   AGE
my-app   nginx   app.example.com              80      5m
```

**原因：**
- 没有安装 Ingress Controller
- `ingressClassName` 指定的 Class 不存在
- Ingress Controller 没有正确关联

**解决：**

```bash
# 1. 检查 IngressClass 是否存在
kubectl get ingressclass

# 2. 检查 Ingress 是否使用了正确的 Class
kubectl get ingress my-app -o jsonpath='{.spec.ingressClassName}'

# 3. 如果没有 Class，创建或使用默认
kubectl get ingressclass
# 如果有 is-default-class 注解，可以省略 ingressClassName
```

## 坑 2：路径匹配错误导致 404

**现象：**

```bash
$ curl http://app.example.com/api/v1/users
404 Not Found
```

**原因：**路径匹配规则写错。

**常见错误：**

```yaml
# ❌ 错误：路径末尾多了斜杠
- path: /api/          # 只匹配 /api/，不匹配 /api
  pathType: Prefix

# ❌ 错误：Exact 匹配了带参数的路径
- path: /api/v1/users
  pathType: Exact      # 只精确匹配 /api/v1/users，不匹配 /api/v1/users?limit=10

# ✅ 正确：Prefix 匹配，不加末尾斜杠
- path: /api
  pathType: Prefix
```

**调试：**

```bash
# 查看 Controller 日志确认实际匹配的路径
kubectl logs -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx --tail=50 | grep "/api"
```

## 坑 3：后端 Service 端口配置错误

**现象：** 502 Bad Gateway。

**原因：**Ingress 配置的端口与 Service 暴露的端口不匹配。

**错误示例：**

```yaml
# Service 定义
apiVersion: v1
kind: Service
metadata:
  name: api-service
spec:
  selector:
    app: api
  ports:
  - port: 80           # Service 暴露 80 端口
    targetPort: 3000   # 转发到 Pod 的 3000 端口

---
# Ingress 错误配置
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-ingress
spec:
  rules:
    - http:
        paths:
          - path: /api
            backend:
              service:
                name: api-service
                port:
                  number: 3000  # ❌ 错误：应该写 Service 的 port（80），不是 targetPort
```

**正确配置：**

```yaml
backend:
  service:
    name: api-service
    port:
      number: 80  # ✅ 正确：Service 的 port 字段
```

> ⚠️ **关键点**：Ingress `backend.service.port.number` 应该填写 **Service 的 `port`**，不是 `targetPort`！

## 坑 4：TLS 证书配置错误

**现象：** 浏览器提示「证书无效」，curl 报错 `SSL certificate problem`。

**原因 1：**证书域名不匹配。

```bash
# 检查证书包含的域名
openssl x509 -in cert.pem -text -noout | grep -A 1 "Subject:"
# Subject: CN=app.example.com
openssl x509 -in cert.pem -text -noout | grep "DNS:"
# DNS:app.example.com, DNS:www.app.example.com

# 如果请求的域名不在证书中，会报错
```

**原因 2：**证书链不完整。

```bash
# 检查证书链
openssl s_client -connect app.example.com:443 -showcerts
# 应该能看到完整的证书链（叶子证书 → 中间证书 → 根证书）
```

**原因 3：**Secret 配置错误。

```bash
# ❌ 错误：cert 和 key 颠倒了
kubectl create secret tls tls-cert --cert=key.pem --key=cert.pem

# ✅ 正确
kubectl create secret tls tls-cert --cert=cert.pem --key=key.pem
```

## 坑 5：Annotation 语法错误

**现象：**Ingress 创建成功，但配置不生效。

**原因：**Annotation 值必须是**字符串**。

**错误示例：**

```yaml
# ❌ 错误：布尔值没加引号
annotations:
  nginx.ingress.kubernetes.io/ssl-redirect: true   # true 被解析为非字符串

# ❌ 错误：数字没加引号
annotations:
  nginx.ingress.kubernetes.io/limit-rps: 100      # 100 被解析为非字符串
```

**正确配置：**

```yaml
# ✅ 正确：所有值加引号
annotations:
  nginx.ingress.kubernetes.io/ssl-redirect: "true"
  nginx.ingress.kubernetes.io/limit-rps: "100"
  nginx.ingress.kubernetes.io/proxy-body-size: "50m"
```

## 坑 6：Session Affinity 不生效

**现象：**用户请求被轮流分配到不同后端。

**原因：**Annotation 写在错误的 Ingress 上，或 Cookie 被禁用。

**解决：**

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/affinity: "cookie"
    nginx.ingress.kubernetes.io/session-cookie-name: "route"
    nginx.ingress.kubernetes.io/session-cookie-expires: "172800"
    nginx.ingress.kubernetes.io/session-cookie-max-age: "172800"
    nginx.ingress.kubernetes.io/session-cookie-same-site: "Lax"
```

**验证：**

```bash
curl -v -c cookies.txt http://app.example.com/api/v1/users
curl -v -b cookies.txt http://app.example.com/api/v1/users
# 查看第二次请求是否携带 route Cookie
```

## 坑 7：大文件上传失败

**现象：** 413 Request Entity Too Large。

**原因：**Nginx 默认请求体大小限制为 1MB。

**解决：**

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/proxy-body-size: "50m"
    nginx.ingress.kubernetes.io/proxy-buffer-size: "32k"
    nginx.ingress.kubernetes.io/proxy-buffers-number: "8 32k"
```

## 坑 8：Ingress Controller 成为瓶颈

**现象：**大量请求时，Ingress Controller 响应变慢或 502。

**原因：**单个 Ingress Controller Pod 不堪重负。

**解决：**

```bash
# 扩容 Ingress Controller
kubectl scale deployment ingress-nginx-controller -n ingress-nginx --replicas=3

# 或修改 HPA 自动扩容
kubectl autoscale deployment ingress-nginx-controller \
  -n ingress-nginx \
  --min=2 --max=10 \
  --cpu-percent=70
```

---

# 最佳实践清单

| # | 实践 | 级别 |
|---|------|------|
| 1 | 生产环境必须用 Ingress，不用 NodePort 暴露多个服务 | ⭐⭐⭐ |
| 2 | 必须配置 HTTPS，推荐用 cert-manager 自动管理证书 | ⭐⭐⭐ |
| 3 | 设置 `ingressClassName`，避免默认值混乱 | ⭐⭐⭐ |
| 4 | 用 Nginx Ingress 作为通用方案，特殊需求再考虑其他 Controller | ⭐⭐⭐ |
| 5 | Annotation 值必须用字符串，加引号 | ⭐⭐⭐ |
| 6 | 路径匹配用 Prefix，精确路径写在前面，`/` 通用路径放最后 | ⭐⭐ |
| 7 | Ingress 端口配置写 Service 的 `port`，不是 `targetPort` | ⭐⭐⭐ |
| 8 | 高流量场景设置 Ingress Controller HPA 自动扩容 | ⭐⭐ |
| 9 | 用白名单保护管理后台，配置 IP 限流 | ⭐⭐ |
| 10 | 生产环境监控 Ingress Controller 指标（Prometheus + Grafana） | ⭐ |
| 11 | 定期检查证书过期时间，启用自动续期 | ⭐⭐⭐ |
| 12 | 用金丝雀发布逐步灰度新版本 | ⭐⭐ |

---

# 核心知识点回顾

## Ingress 核心概念

| 知识点 | 说明 |
|--------|------|
| **定位** | 七层 HTTP(S) 路由，集群统一入口 |
| **组成** | Ingress 资源（规则）+ Ingress Controller（执行） |
| **路由能力** | 基于 Host（域名）+ Path（路径）路由 |
| **TLS 管理** | 统一配置 HTTPS 证书，按域名分发 |
| **与 Service 关系** | Ingress → Service → Pod，协作不替代 |

## 常用 Ingress Controller

| Controller | 特点 | 推荐场景 |
|------------|------|----------|
| **Nginx** | 最成熟、文档全 | 通用首选 |
| **Traefik** | 自动发现、热更新 | 微服务频繁变更 |
| **Kong** | API 网关功能全 | 需要认证限流 |
| **Istio Gateway** | 服务网格集成 | 已用 Istio |

## pathType 匹配模式

| 模式 | 说明 | 示例 |
|------|------|------|
| **Prefix** | 前缀匹配（最常用） | `/api` 匹配 `/api` `/api/v1` |
| **Exact** | 精确匹配 | `/api` 只匹配 `/api` |
| **ImplementationSpecific** | 取决于 Controller | 不推荐 |

## Nginx 常用 Annotations

| 功能 | Annotation |
|------|------------|
| HTTPS 重定向 | `nginx.ingress.kubernetes.io/ssl-redirect: "true"` |
| 限流 | `nginx.ingress.kubernetes.io/limit-rps: "100"` |
| CORS | `nginx.ingress.kubernetes.io/enable-cors: "true"` |
| 路径重写 | `nginx.ingress.kubernetes.io/rewrite-target: /$2` |
| 会话保持 | `nginx.ingress.kubernetes.io/affinity: "cookie"` |

## 选择决策

| 场景 | 方案 |
|------|------|
| 本地开发测试 | NodePort 或 `kubectl port-forward` |
| 生产环境 HTTP 服务 | **Ingress** |
| 非 HTTP 服务（TCP/UDP） | LoadBalancer 或 NodePort |
| 需要 API 网关功能 | Kong Ingress |
| 已用 Istio | Istio Gateway |

## 记忆口诀

> **Ingress 是入口，域名做路由。**
> **七层 HTTP(S)，统一管证书。**
> **资源写规则，Controller 来干。**
> **路径有三种，Prefix 最常用。**
> **Annotation 强，功能随手加。**
> **多服务共用，成本降九成。**

---

# 下篇预告

Service 和 Ingress 解决了「怎么访问」的问题，但还有一个更基础的问题没解决——**Pod 重启后数据去哪了？**

容器是「一次性的」，Pod 重启、迁移后，容器内的文件系统会清空。那数据库数据、用户上传的文件、应用日志……这些持久化数据怎么保存？

这就引出了 Kubernetes 的存储体系——**Volume、PersistentVolume、PersistentVolumeClaim、StorageClass**。

- **Volume**：Pod 级别的存储卷，容器内挂载磁盘
- **PersistentVolume (PV)**：集群级别的存储资源，像一块「云硬盘」
- **PersistentVolumeClaim (PVC)**：存储的「声明」，Pod 向集群要存储
- **StorageClass**：存储的「模板」，动态创建 PV

为什么需要 PV/PVC？不是直接挂载磁盘就行了吗？因为：
- **存储抽象**：Pod 不用关心底层是 NFS、Ceph、还是云盘
- **动态分配**：有需求时自动创建存储卷，不用手动准备
- **生命周期分离**：Pod 删了，数据还在；Pod 重启，数据还能挂回来
- **多租户**：不同 Pod 可以声明不同大小、不同类型的存储

下一篇，我们深入聊聊 **Kubernetes 存储体系**——让容器也有「硬盘」。

---

*📚 「从零开始学 Kubernetes」系列 · 第 14 篇*

*📢 持续更新中，关注不迷路！*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

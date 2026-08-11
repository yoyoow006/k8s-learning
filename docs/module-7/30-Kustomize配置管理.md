# Kustomize 配置管理：不写模板，用「图层叠加」搞定多环境配置

> 从零开始学 Kubernetes · 第 30 篇

---

## 开篇：当 Helm 让你头疼的时候

假设这样一个场景——

你的团队有四个环境：**dev、staging、prod、dr**（容灾）。同一个应用，在每个环境的副本数、镜像 tag、资源限制、ConfigMap、域名都不一样。

最初你用了 Helm，写了一个 Chart。起初一切美好：一个 `values.yaml` 搞定一切。但很快问题来了：

- **dev 同学不会 Go Template**，每次改 Chart 都要找你帮忙
- values.yaml 嵌套到第四层的时候，你已经看不懂自己写的代码了
- Helm 渲染后的 YAML 跟原始模板**长得完全不一样**，`helm template` 看了半天也不知道对应哪个文件
- Chart 里的 `_helpers.tpl` 越来越长，变成了只有你能维护的"黑魔法"
- 团队里有人偷偷把渲染好的 YAML 提交到 Git，因为它比 Chart 本身更"可读"
- 不同环境的 values 文件之间互相覆盖，你经常搞混 `values-dev.yaml` 和 `values-prod.yaml` 到底哪个生效了
- Helm 的 hook 机制让你每次升级都提心吊胆，生怕 `pre-upgrade` hook 执行顺序出错
- `helm rollback` 看起来很美，但如果你的 Chart 改了 CRD，回滚就废了

> 说白了：**Helm 是模板引擎，它把 YAML 当成了输出物，而不是源代码。**

你开始思考：有没有一种工具，能让我直接操作 YAML，而不是写模板？能让我看到每一层的变化，而不是面对一堆渲染后的"黑盒"输出？

这时候，你需要的是 **Kustomize**——一个不需要模板、不需要学新语法、直接操作 YAML 的配置管理工具。

更重要的是，它**已经内置在 kubectl 里了**。你不需要安装任何东西。

---

## 一、Kustomize 是什么

**Kustomize** 是 Kubernetes 原生的配置管理工具，从 2019 年起被集成到 kubectl 中（`kubectl -k` 命令）。

它的核心理念可以用一句话概括：

> **不修改原始 YAML，通过「覆盖层」叠加定制。**

### 类比理解

如果你用过 Photoshop，可以这样理解：

```
┌─────────────────────────────┐
│  prod overlay (最上层)       │  ← 高资源、5副本、生产域名
├─────────────────────────────┤
│  staging overlay             │  ← 中等资源、2副本
├─────────────────────────────┤
│  dev overlay                 │  ← 低资源、1副本、debug镜像
├─────────────────────────────┤
│  base（最底层）               │  ← Deployment/Service/ConfigMap 原始定义
└─────────────────────────────┘
        ↑ 最终渲染 = 所有层合并
```

或者用 CSS 的思路：

- **Base** 就像 HTML 元素的默认样式
- **Overlay** 就像 `.dev`、`.prod` class 的样式覆盖
- 最终效果 = Base + Overlay 的合并结果

### Helm vs Kustomize 速览

| 维度 | Helm | Kustomize |
|------|------|-----------|
| 核心理念 | 模板渲染 | 图层叠加 |
| 学习成本 | 需学 Go Template + Chart 结构 | 只需理解 kustomization.yaml |
| YAML 完整性 | 模板语法打断了 YAML 结构 | 始终保持合法 YAML |
| kubectl 集成 | 需安装 helm CLI | **原生内置**（`kubectl apply -k`） |
| 包分发 | 强（Chart 仓库、OCI） | 弱（Git 仓库） |
| 参数化 | values.yaml，灵活但复杂 | patches / images / namePrefix 等 |
| 适合场景 | 第三方应用快速部署 | 内部应用多环境管理 |
| 配置 Diff | 难（模板渲染后才能 diff） | 易（overlay 是真实 YAML，可直接 diff） |
| 生态丰富度 | 极高（Artifact Hub 上万 Chart） | 中等（社区组件库较少） |
| 版本管理 | Chart 版本 + values 版本 | Git commit 即版本 |
| 模板逻辑 | 支持条件判断、循环、函数 | 无逻辑（纯数据声明） |

**一句话总结：Helm 适合"打包分发"，Kustomize 适合"差分定制"。**

有人可能会问："那 Kustomize 能完全替代 Helm 吗？"答案是**不能**。两者各有所长。很多成熟团队的实际做法是：**用 Helm 部署第三方应用，用 Kustomize 管理内部应用的多环境配置。** 后面我们会讲到两者如何混合使用。

---

## 二、核心概念

Kustomize 的世界只有三种东西：

### 1. 原始资源（Plain Resources）

就是你平时写的 K8s YAML 文件——Deployment、Service、ConfigMap 等。**它们不需要任何修改**，就是普通的、可以直接 `kubectl apply` 的 YAML。

### 2. kustomization.yaml（入口文件）

每个 Kustomize 目录下必须有一个 `kustomization.yaml`。它告诉 Kustomize：

- 包含哪些资源文件（`resources`）
- 要做哪些定制（`patches`、`images`、`commonLabels` 等）
- 元信息（`namespace`、`namePrefix` 等）

### 3. Base 与 Overlay

```
project/
├── base/                    ← 基础层（通用配置）
│   ├── kustomization.yaml
│   ├── deployment.yaml
│   ├── service.yaml
│   └── configmap.yaml
└── overlays/                ← 覆盖层（环境差异化）
    ├── dev/
    │   ├── kustomization.yaml
    │   └── replica-patch.yaml
    ├── staging/
    │   ├── kustomization.yaml
    │   └── resource-patch.yaml
    └── prod/
        ├── kustomization.yaml
        ├── hpa.yaml
        └── ingress.yaml
```

- **Base**：所有环境共享的基础配置。它本身也是一个完整的 `kustomization.yaml`
- **Overlay**：引用 Base，然后在上面叠加环境差异

> ⚠️ Base 不是什么特殊文件，它就是一个包含 `kustomization.yaml` 的普通目录。Overlay 也不是特殊格式，只是在 `resources` 字段里引用了 Base 路径。

---

## 三、kustomization.yaml 详解

这是 Kustomize 的核心。我们把所有常用字段走一遍，每个都配示例。

### 最简示例

```yaml
# kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
- deployment.yaml
- service.yaml
```

这就够了——告诉 Kustomize "把这两个文件合并处理"。

### 全字段示例（带注释）

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

# ─── 资源引用 ───
resources:                    # 引用原始 YAML 文件或其他 kustomization
- deployment.yaml
- service.yaml
- ../../base                  # 可以引用其他目录的 kustomization（即 Base）

# ─── 命名空间 ───
namespace: my-app-prod        # 所有资源会被放到这个 namespace

# ─── 名称前缀/后缀 ───
namePrefix: "prod-"           # 所有资源名前面加 prod-
nameSuffix: "-v2"             # 所有资源名后面加 -v2

# ─── 通用标签/注解 ───
commonLabels:
  app.kubernetes.io/name: my-app
  app.kubernetes.io/team: backend
commonAnnotations:
  managed-by: kustomize
  git-commit: abc123

# ─── 镜像替换 ───
images:
- name: my-app                # 原始镜像名
  newTag: v1.2.3              # 替换 tag
- name: nginx
  newName: my-registry/nginx  # 替换整个镜像名
  newTag: 1.25-alpine

# ─── Patch（精确修改）───
patches:                      # 现代 unified patch（推荐）
- path: deployment-patch.yaml  # Strategic Merge Patch 文件
- target:                      # JSON Patch
    kind: Deployment
    name: my-app
  patch: |-
    - op: replace
      path: /spec/replicas
      value: 5

# 传统方式（仍支持，但不推荐新项目使用）
patchesStrategicMerge:
- deployment-patch.yaml
patchesJson6902:
- target:
    version: v1
    kind: Deployment
    name: my-app
  path: json-patch.yaml

# ─── ConfigMap 生成器 ───
configMapGenerator:
- name: app-config             # 生成的 ConfigMap 名字
  files:
  - config.properties          # 从文件内容生成
  - nginx.conf
  literals:                    # 从键值对生成
  - DATABASE_HOST=mysql.prod
  - LOG_LEVEL=info

# ─── Secret 生成器 ───
secretGenerator:
- name: app-secret
  literals:
  - password=super-secret
  type: Opaque

# ─── 组件引用 ───
components:                    # 引用可复用的配置片段
- ../../components/monitoring
- ../../components/security

# ─── 字段替换（replacements）───
replacements:                  # 从一个资源提取值，注入另一个资源
- source:
    kind: Service
    name: my-app-service
    fieldPath: metadata.name
  targets:
  - select:
      kind: Deployment
      name: my-app
    fieldPaths:
    - spec.template.spec.containers[0].env[0].value
```

> 💡 不要被这么多字段吓到。**80% 的场景只用到 `resources`、`patches`、`images`、`namespace`、`commonLabels` 这五个**。

---

## 四、Patch 策略：Kustomize 的核心能力

如果说 kustomization.yaml 是"菜单"，那 Patch 就是"炒菜"。**Patch 是你定制差异的主要手段。**

### 4.1 patchesStrategicMerge（传统策略）

这是最直觉的方式：写一个**部分 YAML**，Kustomize 会用"战略合并"的规则把它合进目标资源。

```yaml
# base/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: my-app
        image: my-app:latest
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
```

```yaml
# overlays/dev/deployment-patch.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app              # 必须匹配目标资源的 name
spec:
  replicas: 1               # 覆盖副本数
```

```yaml
# overlays/dev/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- ../../base
patchesStrategicMerge:
- deployment-patch.yaml
```

**关键规则**：patch 文件只需要写**你想改的字段**。没写的字段保持不变。

> ⚠️ Strategic Merge Patch 对于**列表（list）**的处理是"整体替换"。比如 `containers` 列表，如果你在 patch 里写了一个 container，它会替换掉整个 containers 列表。如果你只想改 container 里的某个字段，需要用 `$patch: merge` 指令——这也是它"不够好用"的原因之一。

### 4.2 patchesJson6902（精确修改）

当你需要**外科手术般的精确修改**，比如改一个数组元素、删一个 key，用 JSON Patch（RFC 6902）。

```yaml
# overlays/prod/json-patch.yaml
- op: replace                              # 操作类型
  path: /spec/replicas                     # JSON Pointer 路径
  value: 5
- op: add
  path: /spec/template/spec/containers/0/env/-
  value:
    name: ENVIRONMENT
    value: production
- op: remove
  path: /spec/template/spec/containers/0/resources/requests/cpu
```

```yaml
# overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- ../../base
patchesJson6902:
- target:
    group: apps
    version: v1
    kind: Deployment
    name: my-app
  path: json-patch.yaml
```

JSON Patch 的六种操作：`add`、`remove`、`replace`、`move`、`copy`、`test`。

> 💡 `path` 使用 **JSON Pointer** 语法：`/` 分隔层级，数组索引用数字，`-` 表示追加到数组末尾。

### 4.3 patches（现代统一方式，推荐）

从 Kustomize v4 开始，推荐用 `patches` 字段。它统一了上面两种方式，还支持通过 `target` 选择多个资源。

**方式一：Strategic Merge Patch 文件**

```yaml
patches:
- path: deployment-patch.yaml       # 文件内容就是 Strategic Merge Patch
```

**方式二：JSON Patch 文件**

```yaml
patches:
- path: json-patch.yaml
  target:
    kind: Deployment
    name: my-app
```

**方式三：内联 Patch（不需要额外文件）**

```yaml
patches:
- target:
    kind: Deployment
    name: my-app
  patch: |-
    - op: replace
      path: /spec/replicas
      value: 5
```

**方式四：用 target 选择器批量 patch**

```yaml
patches:
- target:                          # 匹配所有 Deployment
    kind: Deployment
  patch: |-
    - op: replace
      path: /spec/revisionHistoryLimit
      value: 3
```

`target` 支持的选择器字段：

| 字段 | 说明 | 示例 |
|------|------|------|
| `kind` | 资源类型 | Deployment, Service |
| `name` | 资源名称（支持通配符） | my-app-* |
| `namespace` | 命名空间 | production |
| `group` | API Group | apps |
| `version` | API 版本 | v1 |
| `labelSelector` | 标签选择器 | `app=my-app` |
| `annotationSelector` | 注解选择器 | `managed-by=kustomize` |

### 4.4 三种 Patch 方式对比

| 维度 | patchesStrategicMerge | patchesJson6902 | patches（推荐） |
|------|----------------------|-----------------|----------------|
| 语法 | YAML 片段 | JSON Pointer | 两者都支持 |
| 可读性 | ✅ 最直观 | ❌ 路径难读 | ✅ 灵活选择 |
| 列表操作 | 需要 `$patch` 指令 | ✅ 精确操作 | ✅ 精确操作 |
| 多资源匹配 | ❌ 一对一 | ❌ 一对一 | ✅ 用 target |
| 新项目推荐 | ❌ 保留兼容 | ❌ 保留兼容 | ✅ |

> 🎯 **建议：新项目全部用 `patches` 字段**，一个入口搞定一切。

---

## 五、实战：完整的多环境配置

说了一堆理论，来做一个真实的多环境项目。

### 5.1 目录结构

```
my-app/
├── base/                          # 基础配置
│   ├── kustomization.yaml
│   ├── deployment.yaml
│   ├── service.yaml
│   └── configmap.yaml
├── overlays/
│   ├── dev/                       # 开发环境
│   │   ├── kustomization.yaml
│   │   ├── deployment-patch.yaml
│   │   └── configmap-patch.yaml
│   ├── staging/                   # 预发布环境
│   │   ├── kustomization.yaml
│   │   ├── deployment-patch.yaml
│   │   └── ingress.yaml
│   └── prod/                      # 生产环境
│       ├── kustomization.yaml
│       ├── deployment-patch.yaml
│       ├── hpa.yaml
│       └── ingress.yaml
```

### 5.2 Base 层

```yaml
# base/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
- deployment.yaml
- service.yaml
- configmap.yaml

commonLabels:
  app.kubernetes.io/name: my-app
  app.kubernetes.io/managed-by: kustomize
```

```yaml
# base/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
  labels:
    app: my-app
spec:
  replicas: 2
  selector:
    matchLabels:
      app: my-app
  template:
    metadata:
      labels:
        app: my-app
    spec:
      containers:
      - name: my-app
        image: my-app:latest
        ports:
        - containerPort: 8080
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi
        envFrom:
        - configMapRef:
            name: app-config
        readinessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 10
          periodSeconds: 5
```

```yaml
# base/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: my-app-service
spec:
  selector:
    app: my-app
  ports:
  - port: 80
    targetPort: 8080
  type: ClusterIP
```

```yaml
# base/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  LOG_LEVEL: info
  FEATURE_FLAGS: "false"
```

### 5.3 Dev Overlay：最小化资源

```yaml
# overlays/dev/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: dev

resources:
- ../../base

# 替换镜像 tag
images:
- name: my-app
  newTag: dev-SNAPSHOT

# Dev 专用标签
commonLabels:
  environment: dev

patches:
# 改副本数 + 降低资源
- path: deployment-patch.yaml
# 覆盖 ConfigMap
- path: configmap-patch.yaml
```

```yaml
# overlays/dev/deployment-patch.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 1                      # Dev 只要 1 个副本
  template:
    spec:
      containers:
      - name: my-app
        resources:                 # 最小资源
          requests:
            cpu: 50m
            memory: 64Mi
          limits:
            cpu: 200m
            memory: 256Mi
```

```yaml
# overlays/dev/configmap-patch.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  LOG_LEVEL: debug                 # Dev 开 debug 日志
  FEATURE_FLAGS: "true"            # Dev 开启所有功能
```

**预览渲染结果：**

```bash
$ kubectl kustomize overlays/dev
# 或者
$ kustomize build overlays/dev
```

**部署：**

```bash
$ kubectl apply -k overlays/dev
namespace/dev created
deployment.apps/my-app created
service/my-app-service created
configmap/app-config created
```

### 5.4 Staging Overlay：中等资源 + Ingress

```yaml
# overlays/staging/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: staging

resources:
- ../../base
- ingress.yaml                     # 额外添加 Ingress 资源

images:
- name: my-app
  newTag: "v1.2.3-rc1"

commonLabels:
  environment: staging

patches:
- path: deployment-patch.yaml
```

```yaml
# overlays/staging/deployment-patch.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: my-app
        resources:
          requests:
            cpu: 200m
            memory: 256Mi
          limits:
            cpu: 1000m
            memory: 512Mi
```

```yaml
# overlays/staging/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: my-app-ingress
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
  - hosts:
    - staging.myapp.example.com
    secretName: staging-tls
  rules:
  - host: staging.myapp.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: my-app-service
            port:
              number: 80
```

### 5.5 Prod Overlay：高可用 + HPA + Ingress

```yaml
# overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: production

resources:
- ../../base
- hpa.yaml
- ingress.yaml

images:
- name: my-app
  newTag: "v1.2.3"                 # 生产用正式版本号

commonLabels:
  environment: production

commonAnnotations:
  alert-channel: "#prod-alerts"

patches:
- path: deployment-patch.yaml
```

```yaml
# overlays/prod/deployment-patch.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 5                      # 生产 5 个副本起步
  template:
    spec:
      containers:
      - name: my-app
        resources:
          requests:
            cpu: 500m
            memory: 512Mi
          limits:
            cpu: 2000m
            memory: 1Gi
        env:
        - name: DEPLOY_ENV
          value: production
```

```yaml
# overlays/prod/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: my-app-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: my-app
  minReplicas: 5
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

```yaml
# overlays/prod/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: my-app-ingress
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/rate-limit: "100"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - api.myapp.example.com
    secretName: prod-tls
  rules:
  - host: api.myapp.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: my-app-service
            port:
              number: 80
```

**部署到生产：**

```bash
# 先预览
$ kubectl kustomize overlays/prod | less

# 确认无误后部署
$ kubectl apply -k overlays/prod
```

### 5.6 渲染结果对比

你可以直观地看到不同环境的差异：

```bash
# Dev 环境：1 副本，50m CPU，debug 日志
$ kubectl kustomize overlays/dev | grep -E "replicas|cpu:|LOG_LEVEL"
  replicas: 1
    cpu: 50m
  LOG_LEVEL: debug

# Staging 环境：2 副本，200m CPU，有 Ingress
$ kubectl kustomize overlays/staging | grep -E "replicas|cpu:|host:"
  replicas: 2
    cpu: 200m
    host: staging.myapp.example.com

# Prod 环境：5 副本，500m CPU，HPA 上限 20
$ kubectl kustomize overlays/prod | grep -E "replicas|cpu:|maxReplicas"
  replicas: 5
    cpu: 500m
  maxReplicas: 20
```

### 5.7 环境差异一览表

| 配置项 | Dev | Staging | Prod |
|--------|-----|---------|------|
| 副本数 | 1 | 2 | 5（HPA 5-20） |
| CPU Request | 50m | 200m | 500m |
| CPU Limit | 200m | 1000m | 2000m |
| Memory Request | 64Mi | 256Mi | 512Mi |
| Memory Limit | 256Mi | 512Mi | 1Gi |
| 镜像 Tag | dev-SNAPSHOT | v1.2.3-rc1 | v1.2.3 |
| LOG_LEVEL | debug | info | info |
| FEATURE_FLAGS | true | false | false |
| Namespace | dev | staging | production |
| Ingress | ❌ | ✅ staging域名 | ✅ 生产域名+限流 |
| HPA | ❌ | ❌ | ✅ |
| 告警 | ❌ | ❌ | ✅ #prod-alerts |

> ✨ **这就是 Kustomize 最爽的地方**：你永远能看到完整的、真实的 YAML。不像 Helm，渲染前你不知道会出来什么。

### 5.8 从零到部署的完整流程

```bash
# 1️⃣ 创建 namespace（如果不存在）
kubectl create namespace production --dry-run=client -o yaml | kubectl apply -f -

# 2️⃣ 先用 diff 预览变化（类似 terraform plan）
kubectl diff -k overlays/prod

# 3️⃣ 确认无误后部署
kubectl apply -k overlays/prod

# 4️⃣ 验证部署结果
kubectl -n production get pods -l app=my-app
kubectl -n production get hpa
kubectl -n production get ingress

# 5️⃣ 查看滚动更新状态
kubectl -n production rollout status deployment/my-app
```

> 💡 在 CI/CD pipeline 中，步骤 2（`kubectl diff`）和步骤 3（`kubectl apply`）通常分开执行：diff 在 PR 阶段跑，apply 在 merge 后跑。这就是 GitOps 的基本思路。

---

## 六、ConfigMapGenerator 和 SecretGenerator

这是一个被低估的特性。

### 6.1 问题背景

在传统方式中，你直接创建 ConfigMap：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  config.properties: |
    db.host=mysql
    db.port=3306
```

当你修改了 `config.properties` 的内容并重新部署，**Pod 不会自动重启**——因为 ConfigMap 的名字没变。你必须手动触发滚动更新，或者用 Reloader 之类的工具。

### 6.2 ConfigMapGenerator：自动 Hash 后缀

Kustomize 的 `configMapGenerator` 会为每个 ConfigMap 自动追加一个 **hash 后缀**：

```yaml
# kustomization.yaml
configMapGenerator:
- name: app-config
  files:
  - config.properties          # 从文件生成
  literals:                    # 从键值对生成
  - DATABASE_HOST=mysql
  - LOG_LEVEL=info
```

生成的结果：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config-h7t2m8k4bc    # ← 内容的 hash！
data:
  config.properties: |
    db.host=mysql
    db.port=3306
  DATABASE_HOST: mysql
  LOG_LEVEL: info
```

**当你修改了任何内容**（比如把 `LOG_LEVEL` 改成 `debug`），hash 就会变化：

```yaml
metadata:
  name: app-config-k9f3n1m5de    # ← 新的 hash！
```

同时，Kustomize 会**自动更新所有引用了这个 ConfigMap 的地方**（比如 Deployment 里的 `envFrom`），把旧名字替换成新名字。

**结果：ConfigMap 内容变了 → 名字变了 → Deployment 检测到模板变化 → 自动滚动更新。** 完全不需要手动触发！

### 6.3 SecretGenerator 同理

```yaml
secretGenerator:
- name: database-credentials
  literals:
  - username=admin
  - password=s3cr3t
  type: Opaque
```

> ⚠️ **安全提示**：`secretGenerator` 的 `literals` 是明文写在 YAML 里的。生产环境请用 `files` 引用外部文件（且文件加入 `.gitignore`），或结合 Sealed Secrets / External Secrets Operator 使用。

### 6.4 关闭 Hash 行为

如果你不想让 hash 后缀干扰你（比如调试时），可以加 `disableNameSuffixHash: true`：

```yaml
configMapGenerator:
- name: app-config
  literals:
  - KEY=value
  behavior: create               # create | merge | replace
  options:
    disableNameSuffixHash: true
```

---

## 七、images 字段：灵活替换镜像

这可能是你**每天都会用到的功能**——在 CI/CD 中替换镜像 tag。

### 基本用法

```yaml
images:
- name: my-app                    # 原始镜像名
  newTag: v1.2.3                  # 只改 tag
```

### 替换整个镜像名

```yaml
images:
- name: nginx
  newName: harbor.internal/nginx  # 换到私有仓库
  newTag: 1.25-alpine
```

### 用 digest 定位（不可变版本）

```yaml
images:
- name: my-app
  newName: registry.example.com/my-app
  digest: sha256:abc123def456...  # 用 digest 锁定
```

### CI/CD 中的典型用法

```bash
# CI 构建完成后，用 kustomize edit 更新镜像
cd overlays/dev
kustomize edit set image my-app=registry.example.com/my-app:${BUILD_TAG}

# 部署
kubectl apply -k .
```

> 💡 `kustomize edit set image` 会直接修改 kustomization.yaml 文件。在 CI pipeline 里经常配合 Git commit 使用，实现 GitOps 工作流。

---

## 八、vars 和 replacements（高级用法）

### 8.1 问题场景

假设你有一个 Service 叫 `my-app-service`，你需要在 ConfigMap 里引用它的名字。但不同环境可能 namePrefix 不同，Service 名字会变。

你不能硬编码 Service 名字到 ConfigMap 里——你需要一种**动态引用**的机制。

### 8.2 replacements（推荐）

`replacements` 是 `vars` 的升级版，更直观、更安全。

```yaml
# kustomization.yaml
replacements:
- source:
    kind: Service
    name: my-app-service
    fieldPath: metadata.name       # 提取 Service 的实际名字
  targets:
  - select:                        # 选择要注入的目标
      kind: ConfigMap
      name: app-config
    fieldPaths:                    # 注入到哪个字段
    - data.SERVICE_NAME
```

渲染结果：

```yaml
# ConfigMap 被自动填充
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config-h7t2m8k4bc
data:
  SERVICE_NAME: my-app-service     # ← 自动注入！
```

如果你有 `namePrefix: prod-`，Service 名字变成了 `prod-my-app-service`，ConfigMap 里的值也会**自动跟着变**。

### 8.3 多目标替换

```yaml
replacements:
- source:
    kind: Service
    name: my-app-service
    fieldPath: metadata.name
  targets:
  - select:
      kind: Deployment
    fieldPaths:
    - spec.template.spec.containers[0].env[0].value
  - select:
      kind: ConfigMap
    fieldPaths:
    - data.DB_HOST
  - select:
      kind: Ingress
    fieldPaths:
    - spec.rules[0].http.paths[0].backend.service.name
```

> 💡 `fieldPath` 使用 JSON Path 风格的语法，支持数组索引。

### 8.4 vars（旧版，了解即可）

`vars` 是老版本 Kustomize 的方式，通过 `$(VAR_NAME)` 占位符进行替换。由于它有一些边界问题（比如不能感知数据类型），**官方推荐新项目用 `replacements`**。

---

## 九、Components：可复用的配置片段

当你的项目越来越多，会出现一些**跨应用共享的配置片段**。比如：

- 每个应用都需要接入 Prometheus 监控
- 每个应用都需要配置安全上下文（Security Context）
- 某些应用需要接入数据库

如果每个 overlay 都复制粘贴一遍这些配置，维护成本极高。

### 9.1 Component 示例

**目录结构：**

```
components/
├── monitoring/
│   ├── kustomization.yaml
│   ├── servicemonitor.yaml
│   └── annotations.yaml
└── security/
    ├── kustomization.yaml
    └── security-context.yaml
```

**Component 定义：**

```yaml
# components/monitoring/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1alpha1   # ← 注意是 v1alpha1
kind: Component                                  # ← kind 是 Component

resources:
- servicemonitor.yaml

patches:
- target:
    kind: Deployment
  patch: |-
    - op: add
      path: /spec/template/metadata/annotations/prometheus.io~1scrape
      value: "true"
    - op: add
      path: /spec/template/metadata/annotations/prometheus.io~1port
      value: "8080"
```

```yaml
# components/monitoring/servicemonitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: app-monitor
spec:
  selector:
    matchLabels:
      app: my-app
  endpoints:
  - port: http
    interval: 30s
```

**在 overlay 中引用 Component：**

```yaml
# overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
- ../../base
- ingress.yaml

components:                        # ← 引用组件
- ../../components/monitoring
- ../../components/security

images:
- name: my-app
  newTag: v1.2.3
```

### 9.2 Component vs Base 的区别

| 维度 | Base（resources） | Component（components） |
|------|-------------------|------------------------|
| 独立可用 | ✅ 是完整的 kustomization | ❌ 需要被其他 Kustomization 引入 |
| 修改行为 | 只添加资源 | 可以添加资源 **+ 修改已有资源** |
| 耦合度 | 独立 | 依赖外层已有 Deployment 等资源 |
| kind | Kustomization | Component |
| apiVersion | v1beta1 | v1alpha1 |

> 🎯 Component 可以理解为"**插件式的 patch + resource**"。它既有自己的资源，又能修改宿主的资源。

---

## 十、kustomize 常用命令速查

### 10.1 构建与部署

```bash
# 渲染 YAML（不部署，仅预览）
kubectl kustomize overlays/prod
# 等价于
kustomize build overlays/prod

# 渲染并保存到文件
kubectl kustomize overlays/prod -o rendered.yaml

# 部署
kubectl apply -k overlays/prod

# 客户端试运行（不真正部署）
kubectl apply -k overlays/prod --dry-run=client

# 服务端试运行（验证但不部署）
kubectl apply -k overlays/prod --server-side --dry-run=server

# 查看与集群的差异（需要集群访问权限）
kubectl diff -k overlays/prod

# 删除
kubectl delete -k overlays/prod
```

### 10.2 编辑 kustomization.yaml

```bash
# 添加资源文件
kustomize edit add resource deployment.yaml
kustomize edit add resource service.yaml

# 添加 patch
kustomize edit add patch deployment-patch.yaml --kind Deployment --name my-app

# 设置镜像（CI/CD 常用）
kustomize edit set image my-app=registry.example.com/my-app:v1.2.3

# 设置 namespace
kustomize edit set namespace production

# 设置 label
kustomize edit set label environment=production team=backend

# 设置 annotation
kustomize edit set annotation managed-by=kustomize

# 添加 ConfigMap
kustomize edit add configmap app-config --from-file=config.properties
```

### 10.3 远程 kustomization

```bash
# 直接引用 Git 仓库中的 kustomization
kubectl apply -k https://github.com/example/repo//manifests/base?ref=v1.0.0
# 注意：URL 中的双斜杠 // 分隔仓库 URL 和路径

# 引用本地路径的 kustomization
kubectl apply -k ../../shared/manifests
```

### 10.4 调试技巧

```bash
# 查看所有资源类型
kustomize build overlays/prod | grep "kind:"

# 查看所有 namespace
kustomize build overlays/prod | grep "namespace:"

# 对比环境差异
kustomize build overlays/dev > /tmp/dev.yaml
kustomize build overlays/prod > /tmp/prod.yaml
diff /tmp/dev.yaml /tmp/prod.yaml

# 验证 kustomization.yaml 语法
kustomize cfg cat overlays/prod

# 查看有效的 kustomization 内容
kustomize cfg all overlays/prod
```

> 💡 **`kubectl diff -k`** 是一个被严重低估的命令。它会在真正 apply 之前，显示你的 kustomization 和集群当前状态的 diff。相当于 `terraform plan` 的效果。在 CI/CD pipeline 中，把 diff 放在 PR check 阶段，apply 放在 merge 后执行，就是标准的 GitOps 工作流。

```bash
# ─── 构建/预览 ───
kubectl kustomize <dir>              # 渲染 YAML（等价 kustomize build）
kubectl kustomize <dir> -o result.yaml  # 输出到文件

# ─── 部署 ───
kubectl apply -k <dir>               # 部署
kubectl apply -k <dir> --dry-run=client  # 客户端试运行
kubectl diff -k <dir>                # 查看与集群的差异（需要 cluster access）
kubectl delete -k <dir>              # 删除

# ─── 编辑（修改 kustomization.yaml）───
kustomize edit add resource deployment.yaml
kustomize edit add patch deployment-patch.yaml --kind Deployment --name my-app
kustomize edit set image my-app=registry/my-app:v1.2.3
kustomize edit set namespace production
kustomize edit set label environment=production

# ─── 远程 kustomization ───
# 直接引用 Git 仓库中的 kustomization
kubectl apply -k https://github.com/example/repo//manifests/base?ref=v1.0.0
# 注意：URL 中的双斜杠 // 分隔仓库 URL 和路径

# ─── 调试技巧 ───
kustomize build overlays/prod | grep "kind:"   # 查看所有资源类型
kustomize build overlays/dev > /tmp/dev.yaml && kustomize build overlays/prod > /tmp/prod.yaml
diff /tmp/dev.yaml /tmp/prod.yaml              # 对比环境差异
```

> 💡 **`kubectl diff -k`** 是一个被严重低估的命令。它会在真正 apply 之前，显示你的 kustomization 和集群当前状态的 diff。相当于 `terraform plan` 的效果。

---

## 十一、与 Helm 的对比总结

### 什么时候用 Helm？

- ✅ **部署第三方应用**：Bitnami、Grafana、Prometheus 等都有成熟的 Helm Chart
- ✅ **需要版本化包管理**：Chart 仓库、版本回滚
- ✅ **应用需要"开箱即用"**：给用户一个 `values.yaml` 就能跑
- ✅ **配置项极多**（比如 Grafana 有几百个配置项）

### 什么时候用 Kustomize？

- ✅ **内部应用的多环境管理**：dev/staging/prod
- ✅ **不想学模板语法**：团队里不是所有人都会 Go Template
- ✅ **配置高度定制化**：需要对 YAML 做精细操作
- ✅ **GitOps 工作流**：Argo CD / Flux 原生支持
- ✅ **希望所有配置都是合法 YAML**：可以被其他工具直接处理
- ✅ **审计需求高**：需要清楚看到每个环境到底改了什么

### 混合使用：Helm + Kustomize

很多团队用 Helm 部署第三方应用，用 Kustomize 做定制。两种方式：

**方式一：Helm 渲染后用 Kustomize 后处理**

```bash
# 用 Helm 渲染，然后用 Kustomize 定制
helm template my-release grafana/grafana > base/grafana.yaml
# 然后写 kustomization.yaml 对渲染结果做 patch
```

**方式二：用 Helm Post Renderer**

```yaml
# .helmignore 同级目录创建 kustomization.yaml
# kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
patches:
- target:
    kind: Deployment
    name: my-release-grafana
  patch: |-
    - op: replace
      path: /spec/replicas
      value: 3
```

```bash
# helm install 时用 post-renderer
helm install my-release grafana/grafana \
  --post-renderer kustomize
```

**方式三：Argo CD 中的 Helm + Kustomize 组合**

在 Argo CD 的 Application CRD 中，可以配置 Helm 作为 source，然后通过 Argo CD 自动识别 kustomization.yaml：

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
spec:
  source:
    repoURL: https://github.com/example/repo
    path: manifests/my-app
    # 方式 A：直接用 Kustomize
    # Argo CD 会自动识别 kustomization.yaml
    
    # 方式 B：用 Helm + Kustomize post-renderer
    helm:
      valueFiles:
      - values-prod.yaml
      # Argo CD 会先执行 Helm 渲染，再执行 kustomization.yaml
```

> 💡 在 GitOps 工具（如 Argo CD）中，可以配置 **`helm` + `kustomize`** 的组合，先用 Helm 生成，再用 Kustomize 做环境定制。这是目前业界主流的多环境方案。

---

## 十二、生产环境踩坑指南

### 坑 1：patchesStrategicMerge 与 CRD 不兼容

**现象**：对 CRD 资源用 Strategic Merge Patch，某些字段不生效或报错。

**原因**：Strategic Merge Patch 依赖 K8s API Server 提供的 "patch strategy" 元信息。对于原生资源（Deployment、Service），K8s 内置了 patch strategy；但 **CRD 没有内置的 patch strategy**，所以 Strategic Merge 会退化为普通的 JSON Merge Patch，对列表的处理是"整体替换"。

**解决方案**：对 CRD 使用 **JSON Patch**（`patches` + `patch: |-`）。

```yaml
patches:
- target:
    kind: MyCustomResource        # CRD
    name: my-resource
  patch: |-
    - op: replace
      path: /spec/config/replicas
      value: 5
```

### 坑 2：commonLabels 导致标签爆炸

**现象**：你在 base 层设了 `commonLabels: { app: my-app }`，在 overlay 层又设了 `commonLabels: { env: prod }`。你期望最终有两个 label，但实际上 **overlay 的 commonLabels 会完全覆盖 base 的**，最终只有 `{ env: prod }`。

**原因**：Kustomize 的 `commonLabels` 是**覆盖**而不是**合并**。

**解决方案**：在 base 和 overlay 都完整列出所有需要的 label，或者用 `labels` 字段（更精细的控制）：

```yaml
labels:
- includeSelectors: true
  pairs:
    app: my-app
    env: prod
```

### 坑 3：namespace 字段的副作用

**现象**：在 overlay 中设了 `namespace: production`，所有资源都被放到了 production namespace。但你的 ConfigMap 引用、RBAC 角色绑定中的 namespace 字段**不会自动跟着变**。

**原因**：Kustomize 的 `namespace` 只覆盖资源的 `metadata.namespace`，不会修改资源内容中引用 namespace 的字段（比如 RoleBinding 的 `subjects[].namespace`）。

**解决方案**：用 `replacements` 手动替换引用。

```yaml
replacements:
- source:
    kind: ServiceAccount
    name: my-app-sa
    fieldPath: metadata.namespace
  targets:
  - select:
      kind: RoleBinding
    fieldPaths:
    - subjects[0].namespace
```

### 坑 4：images 字段匹配不上

**现象**：在 `images` 里配了 `name: my-app`，但镜像没被替换。

**原因**：`images.name` 的匹配规则是**精确匹配镜像名**。如果你的 YAML 里写的是 `registry.io/my-app:latest`，而 images.name 只写了 `my-app`，**匹配不上**。

**解决方案**：

```yaml
# ❌ 不行：名字不一致
images:
- name: my-app
  newTag: v1.2.3
# 原始镜像如果是 registry.io/my-app:latest，匹配不到

# ✅ 正确：完整匹配
images:
- name: registry.io/my-app
  newTag: v1.2.3

# ✅ 也可以用 newName 重命名
images:
- name: my-app
  newName: registry.io/my-app
  newTag: v1.2.3
```

### 坑 5：大项目 Overlay 数量失控

**现象**：项目有 10 个微服务 × 4 个环境 = 40 个 overlay 目录。改一个公共配置要改 40 个地方。

**解决方案**：

1. **用 Components 抽取公共配置**——监控、日志、安全上下文等横切关注点做成 Component
2. **用 bases 分层**——设计一个"中间层 base"，多服务共享
3. **CI/CD 脚本化**——用脚本批量 `kustomize edit` 修改

```
# 推荐的多服务目录结构
project/
├── components/             # 公共组件
│   ├── monitoring/
│   ├── security/
│   └── logging/
├── bases/                  # 每个服务的基础配置
│   ├── service-a/
│   └── service-b/
├── overlays/
│   ├── dev/
│   │   ├── service-a/      # 各服务的 dev overlay
│   │   └── service-b/
│   ├── staging/
│   │   ├── service-a/
│   │   └── service-b/
│   └── prod/
│       ├── service-a/
│       └── service-b/
└── envs/                   # 环境级 kustomization（聚合所有服务）
    ├── dev.yaml
    ├── staging.yaml
    └── prod.yaml
```

### 坑 6：namePrefix 导致资源引用断裂

**现象**：在 overlay 中设了 `namePrefix: prod-`，所有资源名都变成了 `prod-my-app`。但某些资源 spec 内部硬编码引用了其他资源的名字，导致引用断裂。

**原因**：Kustomize 的 `namePrefix` / `nameSuffix` 会自动修改资源名，也会自动更新大部分引用（如 `configMapRef.name`、`secretRef.name` 等）。但**有些特殊情况不会被自动处理**：
- **JSON 字符串中的名字**：ConfigMap 中某个 key 的值是一个 JSON 字符串，里面包含了资源名
- **Init container 中的脚本**：如果脚本里硬编码了资源名
- **ExternalName Service**：引用的外部域名不会被修改

**解决方案**：用 `replacements` 手动处理这些特殊情况，或避免在 JSON 字符串和脚本中硬编码资源名。

### 坑 7：CI/CD 中 kustomization.yaml 被意外修改

**现象**：CI pipeline 运行了 `kustomize edit set image my-app=registry/my-app:${BUILD_TAG}`，修改了 kustomization.yaml。如果 pipeline 没有正确处理，这个修改可能被意外提交到 Git 主分支，导致后续 diff 不准确。

**解决方案**：

1. **不在 CI 中修改源文件**：CI 只做 `kustomize build` 输出，在临时目录操作。
2. **用 GitOps 模式**：CI 修改 kustomization.yaml 后提交到专门的 deploy 分支，Argo CD 从 deploy 分支同步。

```bash
# GitOps 模式示例
# CI 步骤：
git clone repo && cd manifests
kustomize edit set image my-app=registry/my-app:${BUILD_TAG}
git commit -am "deploy: my-app ${BUILD_TAG}"
git push origin deploy/prod
# Argo CD 监听 deploy/prod 分支，自动同步到集群
```

---

## 总结

### Kustomize 核心优势

1. **零学习成本**：不需要学模板语法，会写 YAML 就会用
2. **kubectl 原生**：`kubectl apply -k` 直接可用，不需要安装额外工具
3. **YAML 始终合法**：base 和 overlay 中的 YAML 可以直接 `kubectl apply`
4. **渲染结果透明**：`kubectl kustomize` 随时预览，所见即所得
5. **GitOps 友好**：每个 overlay 都是真实文件，可以轻松 diff 和审计

### 适用场景

| 场景 | 推荐工具 |
|------|----------|
| 内部应用多环境管理 | ✅ Kustomize |
| 第三方应用快速部署 | ✅ Helm |
| 需要精细定制 YAML | ✅ Kustomize |
| 需要版本化包管理 | ✅ Helm |
| GitOps（Argo CD / Flux） | ✅ 两者都行，Kustomize 更原生 |
| 团队不熟悉 Go Template | ✅ Kustomize |

### 一句话总结

> **Helm 是"模板引擎"，Kustomize 是"差分引擎"。前者适合打包分发，后者适合差分定制。在多环境管理这件事上，Kustomize 是更自然、更安全的选择。**

---

## 下篇预告

配置管理搞定了，但手动 `kubectl apply -k` 还是太原始。如果你想让部署也变成**声明式 + 自动化**的，下篇我们来聊 **Argo CD**——GitOps 风格的持续交付工具。

你只需要把代码 push 到 Git，Argo CD 就会自动同步到集群。配合 Kustomize，简直是多环境管理的黄金搭档。

> 📖 **第 31 篇：Argo CD——GitOps 风格的持续交付**

---

*（全文约 13000 字）*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

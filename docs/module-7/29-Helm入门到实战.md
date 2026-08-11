# Helm 入门到实战

> 从零开始学 Kubernetes · 第 29 篇

上一篇我们聊了 CI/CD 全景，从代码提交到生产部署的完整自动化流水线。在这个过程中，我们反复提到一个痛点：**如何管理复杂的 Kubernetes 资源清单？**

如果你写过 K8s 的 YAML，一定经历过这种痛苦：一个微服务部署，至少需要 Deployment + Service + Ingress + ConfigMap + Secret + PVC，少说六七个文件。多环境部署？每个环境改一遍 replicas、image、resources。一个参数改漏了，线上就炸了。

更糟糕的是，这些 YAML 文件之间有很多重复内容。比如 Service 的 selector 必须和 Deployment 的 label 匹配，ConfigMap 的挂载路径要在多个容器中保持一致……手写 YAML 不仅枯燥，还容易出错。

**Helm 就是来终结这个噩梦的。**

---

# Block 1：为什么需要 Helm？

## 1.1 手写 YAML 的痛点

让我们先看看纯手写 YAML 在生产环境中会遇到什么问题。

### 痛点一：重复代码泛滥

假设你要部署一个典型的三层 Web 应用：

```text
my-app/
├── frontend/
│   ├── deployment.yaml      # 前端部署
│   ├── service.yaml         # 前端服务
│   └── ingress.yaml         # 前端入口
├── backend/
│   ├── deployment.yaml
│   ├── service.yaml
│   └── ingress.yaml
└── database/
    ├── statefulset.yaml
    └── service.yaml
```

每个文件的标签都要保持一致：

```yaml
# deployment.yaml
metadata:
  labels:
    app: my-app
    tier: frontend
    version: v1.0.0
---
# service.yaml
metadata:
  labels:
    app: my-app
    tier: frontend
    version: v1.0.0
spec:
  selector:
    app: my-app
    tier: frontend
```

改一个标签？你要改 6 个地方。忘记改一处？Service 就找不到 Pod。

### 痛点二：多环境配置管理混乱

开发、测试、生产三个环境，几乎所有参数都不同：

| 参数 | 开发环境 | 测试环境 | 生产环境 |
|------|----------|----------|----------|
| replicas | 1 | 2 | 5 |
| image.tag | dev-123 | test-456 | v1.2.3 |
| resources.limits.cpu | 200m | 500m | 1000m |
| ingress.enabled | false | true | true |

怎么做？复制三份目录？`my-app-dev/`、`my-app-test/`、`my-app-prod/`？

修改一个功能，要同时改三个地方的 YAML 文件。这不仅低效，而且容易导致环境不一致。

### 痛点三：版本管理困难

"上周三生产环境部署的是哪个版本的 YAML？"、"能否快速回滚到上个月的配置？"

没有版本管理的 YAML 部署就是灾难。你可能靠文件名 `deployment-v1.2.3.yaml` 来区分，但这种方式无法追踪：
- 哪些资源是一起部署的？
- 升级时具体改了哪些参数？
- 如何快速回滚到历史版本？

### 痛点四：依赖管理缺失

你的应用依赖 Redis 和 MySQL。怎么管理这些依赖？

- 让每个开发者手动安装 Redis 和 MySQL Chart？
- 把 Redis 和 MySQL 的 YAML 也复制到你的项目里？
- 依赖的 Redis Chart 升级了，你的项目怎么办？

没有统一的依赖管理，团队协作效率极低。

## 1.2 Helm 的解决思路

Helm 的核心理念是：**把 Kubernetes 资源打包成可复用的模板，通过参数化实现一次编写、多处部署。**

### 核心思想

```text
┌─────────────────────────────────────────────────────────┐
│                    Helm Chart                          │
│  ┌─────────────────┐       ┌────────────────────┐     │
│  │  values.yaml    │   +   │ templates/*.yaml   │     │
│  │  (配置参数)      │       │ (Go 模板)          │     │
│  └─────────────────┘       └────────────────────┘     │
│         │                          │                   │
│         └──────────┬───────────────┘                   │
│                    │ Helm 渲染引擎                      │
│                    ▼                                   │
│         ┌──────────────────────┐                       │
│         │  最终的 K8s YAML      │                       │
│         └──────────────────────┘                       │
└─────────────────────────────────────────────────────────┘
                        │
                        ▼
              ┌─────────────────┐
              │  kubectl apply   │
              └─────────────────┘
                        │
                        ▼
              ┌─────────────────┐
              │  Kubernetes     │
              │  集群           │
              └─────────────────┘
```

### Helm 带来的价值

| 价值维度 | 说明 |
|----------|------|
| **复用性** | 一套 Chart 模板，多环境、多项目共享 |
| **可维护性** | 参数集中管理，修改配置不改模板 |
| **版本化** | 每次部署都是 Release，完整的历史记录 |
| **依赖管理** | 声明式依赖，自动拉取子 Chart |
| **生态共享** | Artifact Hub 上数千个现成 Chart |

---

# Block 2：Helm 的三大核心概念

Helm 的世界只有三个核心概念，理解了它们就理解了 Helm。

## 2.1 Chart：软件包

**Chart** 是 Helm 的"软件包"，是一组 Kubernetes 资源模板的集合。

| 特征 | 说明 |
|------|------|
| **格式** | 目录结构或 .tgz 压缩包 |
| **包含** | 模板文件、默认配置、依赖声明 |
| **版本** | 遵循 SemVer（语义化版本） |
| **类型** | application（应用）或 library（库） |

### Chart 的本质

Chart 不是"可执行文件"，而是"模板 + 参数"的组合：

```text
my-app-chart/
├── Chart.yaml          # 元数据（名称、版本、描述）
├── values.yaml         # 默认参数值
├── values-dev.yaml     # 可选：开发环境参数
├── values-prod.yaml    # 可选：生产环境参数
├── templates/          # Go 模板文件
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── ingress.yaml
│   ├── configmap.yaml
│   ├── _helpers.tpl    # 可复用的模板片段
│   └── NOTES.txt       # 安装后的提示信息
├── charts/             # 依赖的子 Chart（可选）
└── .helmignore         # 打包时忽略的文件（类似 .gitignore）
```

## 2.2 Repository：软件仓库

**Repository** 是存放和分发 Chart 的地方，类似于 Docker Hub。

| 仓库类型 | 说明 | 示例 |
|----------|------|------|
| **公共仓库** | 免费访问，大量 Chart | Artifact Hub、Bitnami |
| **私有仓库** | 企业内部使用 | Harbor、ChartMuseum |
| **本地仓库** | 开发测试用 | 本地目录 |

### 常用公共仓库

```bash
# Bitnami 仓库（高质量、维护良好）
helm repo add bitnami https://charts.bitnami.com/bitnami

# 官方 Helm 仓库（ stable 孵化器）
helm repo add stable https://charts.helm.sh/stable
```

## 2.3 Release：运行实例

**Release** 是 Chart 在集群中的一个运行实例。

### 核心特性

```yaml
Release Name: my-app-production    # 实例名称
Chart: nginx-1.2.3                 # 使用的 Chart 及版本
Namespace: production               # 部署的命名空间
Revision: 5                         # 当前修订号
Status: deployed                    # 当前状态
```

### 生命周期

```text
install → upgrade → rollback → uninstall
   ↓        ↓         ↓          ↓
 首次部署   更新版本   回滚到旧版   彻底删除
```

### 多实例部署

同一个 Chart 可以在同一个集群中安装多次，每次生成独立的 Release：

```bash
# 同一个 nginx Chart，安装三份
helm install nginx-dev ./nginx-chart -n dev
helm install nginx-test ./nginx-chart -n test
helm install nginx-prod ./nginx-chart -n prod

# 查看所有 Release
helm list --all-namespaces
# NAME          NAMESPACE   REVISION  STATUS
# nginx-dev     dev         1         deployed
# nginx-test    test        1         deployed
# nginx-prod    prod        1         deployed
```

### Revision（修订版）

每次 `upgrade` 或 `rollback` 都会生成一个新的 Revision：

```text
Revision 1: install（首次安装）
Revision 2: upgrade（修改了 replicas）
Revision 3: upgrade（修改了镜像版本）
Revision 4: rollback（回滚到 Revision 2）
```

Helm 会保留所有 Revision 的历史记录，随时可以回滚：

```bash
# 查看历史
helm history my-app

# REVISION  STATUS      CHART         APP VERSION  DESCRIPTION
# 1         superseded  nginx-1.0.0   1.25         Install complete
# 2         superseded  nginx-1.0.0   1.25         Upgrade complete
# 3         deployed    nginx-1.1.0   1.26         Upgrade complete

# 回滚到任意版本
helm rollback my-app 1
```

---

# Block 3：Chart 结构详解

## 3.1 Chart.yaml：Chart 的身份证

`Chart.yaml` 是每个 Chart 必须有的元数据文件。

### 最小示例

```yaml
apiVersion: v2                # Chart API 版本
name: my-nginx                # Chart 名称
description: A simple nginx deployment chart
type: application             # application 或 library
version: 1.0.0                # Chart 版本（SemVer）
appVersion: "1.25"            # 应用版本（仅作记录）
```

### 完整示例

```yaml
apiVersion: v2
name: production-ready-nginx
description: Production-ready Nginx deployment with autoscaling, monitoring, and security hardening
type: application

# 版本信息
version: 2.1.0                # Chart 自己的版本
appVersion: "1.25.3"          # Nginx 的版本

# Kubernetes 版本约束
kubeVersion: ">=1.23.0-0"     # 要求 K8s 1.23+

# 维护者信息
maintainers:
  - name: DevOps Team
    email: devops@example.com
    url: https://example.com

# 关键词（便于搜索）
keywords:
  - nginx
  - webserver
  - production

# 项目地址
home: https://github.com/example/nginx-chart

# 图标
icon: https://example.com/nginx-icon.png

# 许可证
license: Apache-2.0

# 依赖声明
dependencies:
  - name: nginx-ingress
    version: "4.x.x"
    repository: "https://charts.bitnami.com/bitnami"
    condition: ingress.enabled

# 注解
annotations:
  "category": "Web Server"
  "artifacthub.io/links": |
    - name: Support
      url: https://example.com/support
```

### 重要字段说明

| 字段 | 说明 | 示例 |
|------|------|------|
| `version` | Chart 版本，遵循 SemVer | `1.2.3` |
| `appVersion` | 应用版本，仅作记录用 | `"1.25.3"` |
| `type` | Chart 类型 | `application` / `library` |
| `kubeVersion` | K8s 版本约束 | `">=1.23.0-0"` |

> ⚠️ **常见混淆**：`version` 和 `appVersion` 是两回事！
> - `version`：Chart 的版本号，模板更新时需要升级
> - `appVersion`：打包应用的版本号，仅作为人类阅读的参考

### Chart 类型：application vs library

```yaml
# application Chart（独立应用）
type: application
# 可以直接 helm install，包含完整的资源定义

# library Chart（可复用的库）
type: library
# 不能直接安装，被其他 Chart 引用，提供公共模板片段
```

## 3.2 values.yaml：配置的源头

`values.yaml` 是 Chart 的默认配置文件，定义了所有可参数化的值。

### 示例 values.yaml

```yaml
# 全局配置
global:
  imageRegistry: reg.example.com
  imagePullSecrets:
    - name: reg-secret

# 副本数
replicaCount: 2

# 镜像配置
image:
  repository: nginx
  pullPolicy: IfNotPresent
  tag: "1.25.3"

# Service 配置
service:
  type: ClusterIP
  port: 80
  targetPort: 80
  annotations: {}

# Ingress 配置
ingress:
  enabled: false
  className: nginx
  annotations: {}
  hosts:
    - host: nginx.example.com
      paths:
        - path: /
          pathType: Prefix
  tls: []

# 资源限制
resources:
  limits:
    cpu: 500m
    memory: 256Mi
  requests:
    cpu: 100m
    memory: 128Mi

# 自动伸缩
autoscaling:
  enabled: false
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 80
  targetMemoryUtilizationPercentage: 80

# Pod 注解
podAnnotations: {}
podSecurityContext: {}

# 容器安全上下文
securityContext: {}

# 健康检查
livenessProbe:
  httpGet:
    path: /
    port: http
  initialDelaySeconds: 10
  periodSeconds: 10
readinessProbe:
  httpGet:
    path: /
    port: http
  initialDelaySeconds: 5
  periodSeconds: 5

# Service Account
serviceAccount:
  create: false
  annotations: {}
  name: ""

# 环境变量
env: []

# 额外的 Volume
volumes: []
volumeMounts: []

# Node Selector
nodeSelector: {}

# Tolerations
tolerations: []

# Affinity
affinity: {}
```

## 3.3 templates/ 目录：模板的核心

`templates/` 目录存放所有的 Go 模板文件，Helm 会渲染这些文件生成最终的 K8s YAML。

### 命名规则

| 文件类型 | 说明 | 示例 |
|----------|------|------|
| **普通资源** | 下划线开头的是"部分"模板，不会生成文件 | `_helpers.tpl` |
| **完整资源** | 其他文件会生成对应的 K8s 资源 | `deployment.yaml` |
| **NOTES.txt** | 安装成功后显示的提示信息 | `NOTES.txt` |

### 目录结构示例

```text
templates/
├── NOTES.txt              # 安装后的提示信息
├── _helpers.tpl           # 可复用的模板片段
├── deployment.yaml        # Deployment 资源
├── service.yaml           # Service 资源
├── ingress.yaml           # Ingress 资源
├── configmap.yaml         # ConfigMap 资源
├── serviceaccount.yaml    # ServiceAccount 资源
├── hpa.yaml               # HorizontalPodAutoscaler
└── tests/
    └── test-connection.yaml # 测试 Pod
```

---

# Block 4：Helm 模板引擎

## 4.1 模板渲染原理

Helm 使用 Go 语言的 `text/template` 包作为模板引擎，原理很简单：

```text
values.yaml（配置数据） + templates/*.yaml（Go 模板） = 最终的 K8s YAML
```

### 渲染示例

```yaml
# values.yaml
replicaCount: 3
image:
  repository: nginx
  tag: "1.25"
```

```yaml
# templates/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}-nginx
spec:
  replicas: {{ .Values.replicaCount }}
  template:
    spec:
      containers:
        - name: nginx
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
```

```bash
# 渲染后的结果
helm template my-app ./nginx-chart
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app-nginx
spec:
  replicas: 3
  template:
    spec:
      containers:
        - name: nginx
          image: "nginx:1.25"
```

## 4.2 内置对象

Helm 模板可以访问多个内置对象，最常用的是：

| 对象 | 说明 | 示例 |
|------|------|------|
| `.Values` | values.yaml 中的值 | `.Values.replicaCount` |
| `.Release` | 本次安装的信息 | `.Release.Name`, `.Release.Namespace` |
| `.Chart` | Chart.yaml 中的元数据 | `.Chart.Name`, `.Chart.Version` |
| `.Files` | Chart 内的文件内容 | `.Files.Get("config.ini")` |
| `.Capabilities` | 集群能力信息 | `.Capabilities.KubeVersion` |

### .Values 详细说明

```yaml
# 访问嵌套值
.Values.image.repository
.Values.resources.limits.cpu

# 访问数组元素
.Values.env[0].name

# 访问不存在的值会返回空字符串（不会报错）
.Values.nonExistentField  # 返回 ""
```

### .Release 详细说明

```yaml
.Release.Name              # Release 名称
.Release.Namespace         # 命名空间
.Release.IsInstall         # 是否为首次安装（true/false）
.Release.IsUpgrade         # 是否为升级（true/false）
.Release.Revision          # 当前修订号
.Release.Service          # Helm 服务内部使用
```

### .Chart 详细说明

```yaml
.Chart.Name                # Chart 名称（来自 Chart.yaml）
.Chart.Version             # Chart 版本
.Chart.AppVersion          # 应用版本
.Chart.Description          # Chart 描述
.Chart.Home                # 项目主页
.Chart.Maintainers         # 维护者列表
```

### .Capabilities 详细说明

```yaml
.Capabilities.APIVersions.Has "apps/v1/Deployment"
.Capabilities.KubeVersion.Major
.Capabilities.KubeVersion.Minor
.Capabilities.KubeVersion.Version
```

## 4.3 模板语法

### 变量引用

```yaml
# 简单引用
{{ .Values.replicaCount }}

# 嵌套引用
{{ .Values.image.repository }}

# 带引号（避免 YAML 解析错误）
image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
```

### 条件渲染

```yaml
# if 语句
{{- if .Values.ingress.enabled }}
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {{ .Release.Name }}-ingress
{{- end }}

# if-else
{{- if .Values.debug }}
logLevel: debug
{{- else }}
logLevel: info
{{- end }}

# 逻辑运算
{{- if and .Values.ingress.enabled .Values.ingress.tls }}
# Ingress with TLS
{{- end }}

{{- if or .Values.redis.enabled .Values.mysql.enabled }}
# Need cache or database
{{- end }}

{{- if not .Values.debug }}
# Production mode
{{- end }}
```

> 💡 `{{-` 开头的横线会去除前面的空白行，让生成的 YAML 更干净。

### 循环

```yaml
# range 遍历数组
env:
  {{- range .Values.env }}
  - name: {{ .name }}
    value: {{ .value }}
  {{- end }}

# range 遍历 Map
ports:
  {{- range $name, $port := .Values.service.ports }}
  - name: {{ $name }}
    port: {{ $port }}
  {{- end }}
```

### with 语句（改变作用域）

```yaml
# with 改变 "." 的作用域
{{- with .Values.image }}
repository: {{ .repository }}    # 这里 "." 指向 .Values.image
tag: {{ .tag }}
pullPolicy: {{ .pullPolicy }}
{{- end }}

# 等价于：
repository: {{ .Values.image.repository }}
tag: {{ .Values.image.tag }}
pullPolicy: {{ .Values.image.pullPolicy }}
```

## 4.4 管道和函数

Go 模板支持管道操作，链式处理值：

```yaml
# default 函数：设置默认值
image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"

# quote 函数：加双引号
name: {{ .Release.Name | quote }}

# upper/lower 函数：大小写转换
{{ .Values.appName | upper }}

# indent/nindent 函数：缩进
config: |
  {{ .Values.config | nindent 2 }}

# toYaml 函数：转换为 YAML 多行字符串
resources:
  {{- toYaml .Values.resources | nindent 2 }}
```

### 常用函数速查表

| 函数 | 作用 | 示例 |
|------|------|------|
| `default` | 设置默认值 | `.Values.tag \| default "latest"` |
| `quote` | 加双引号 | `.Values.name \| quote` |
| `indent` | 缩进（不处理首行） | `.Values.config \| indent 4` |
| `nindent` | 缩进（处理首行） | `.Values.config \| nindent 2` |
| `upper` / `lower` | 大小写转换 | `.Values.env \| upper` |
| `title` | 首字母大写 | `.Values.name \| title` |
| `contains` | 字符串包含判断 | `contains "string" .Values.value` |
| `hasPrefix` / `hasSuffix` | 前缀/后缀判断 | `hasPrefix "v" .Values.version` |
| `trimPrefix` / `trimSuffix` | 去除前缀/后缀 | `trimPrefix "v" .Values.version` |
| `replace` | 字符串替换 | `replace " " "-" .Values.name` |
| `b64enc` / `b64dec` | Base64 编解码 | `.Values.password \| b64enc` |
| `toYaml` | 转为 YAML 格式 | `toYaml .Values.resources` |
| `fromYaml` | 从 YAML 解析 | `.Values.config \| fromYaml` |
| `toJson` / `fromJson` | JSON 转换 | `.Values.data \| toJson` |

## 4.5 define 和 template（可复用模板）

`define` 定义可复用的模板片段，`template` 或 `include` 引用它。

### 定义模板

```yaml
{{/* _helpers.tpl */}}
{{- define "myapp.labels" -}}
app: {{ .Release.Name }}-myapp
chart: {{ .Chart.Name }}-{{ .Chart.Version }}
release: {{ .Release.Name }}
{{- end -}}

{{- define "myapp.selectorLabels" -}}
app: {{ .Release.Name }}-myapp
{{- end -}}
```

### 引用模板

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}-myapp
  labels:
    {{- include "myapp.labels" . | nindent 4 }}
spec:
  selector:
    matchLabels:
      {{- include "myapp.selectorLabels" . | nindent 6 }}
```

### 模板参数传递

```yaml
# 定义带参数的模板
{{- define "myapp.image" -}}
{{- $registry := .Values.global.imageRegistry | default "docker.io" }}
{{- printf "%s/%s:%s" $registry .Values.image.repository (.Values.image.tag | default .Chart.AppVersion) -}}
{{- end -}}

# 引用
image: {{ include "myapp.image" . }}
```

---

# Block 5：从零写一个完整 Chart

光说不练假把式。我们来写一个生产级的 nginx Chart。

## 5.1 创建骨架

```bash
# 方式一：用 helm create（推荐）
helm create nginx-chart

# 方式二：手动创建
mkdir -p nginx-chart/{templates,charts}
cd nginx-chart
touch Chart.yaml values.yaml templates/_helpers.tpl
```

`helm create` 生成的骨架已经包含了大量最佳实践，我们基于它修改。

## 5.2 Chart.yaml

```yaml
apiVersion: v2
name: nginx-chart
description: Production-ready Nginx deployment chart
type: application
version: 1.0.0
appVersion: "1.25.3"

keywords:
  - nginx
  - webserver
  - production

maintainers:
  - name: DevOps Team
    email: devops@example.com
```

## 5.3 values.yaml（设计良好的配置）

```yaml
# 全局配置
global:
  # 全局镜像仓库前缀
  imageRegistry: ""

  # 全局镜像拉取密钥
  imagePullSecrets: []

# 镜像配置
image:
  registry: docker.io
  repository: nginx
  pullPolicy: IfNotPresent
  tag: "1.25.3"

# 副本数
replicaCount: 2

# Service 配置
service:
  type: ClusterIP
  port: 80
  targetPort: http
  annotations: {}

# Ingress 配置
ingress:
  enabled: false
  className: nginx
  annotations: {}
  hosts:
    - host: nginx.example.com
      paths:
        - path: /
          pathType: Prefix
  tls: []

# 资源配置
resources:
  limits:
    cpu: 500m
    memory: 256Mi
  requests:
    cpu: 100m
    memory: 128Mi

# 自动扩缩容
autoscaling:
  enabled: false
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 80

# Pod 配置
podAnnotations: {}
podSecurityContext: {}
  # fsGroup: 2000

securityContext: {}
  # capabilities:
  #   drop:
  #   - ALL
  # readOnlyRootFilesystem: true
  # runAsNonRoot: true
  # runAsUser: 1000

# Service Account
serviceAccount:
  create: false
  annotations: {}
  name: ""

# 健康检查
livenessProbe:
  httpGet:
    path: /
    port: http
  initialDelaySeconds: 10
  periodSeconds: 10
readinessProbe:
  httpGet:
    path: /
    port: http
  initialDelaySeconds: 5
  periodSeconds: 5

# 节点选择
nodeSelector: {}

# 容忍度
tolerations: []

# 亲和性
affinity: {}

# 额外的环境变量
extraEnv: []

# 额外的 Volume
extraVolumes: []
extraVolumeMounts: []
```

## 5.4 _helpers.tpl（可复用模板）

```yaml
{{/* vim: set filetype=yaml: */}}
{{- /*
Expand the name of the chart.
*/ -}}
{{- define "nginx-chart.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- /*
Create a default fully qualified app name.
*/ -}}
{{- define "nginx-chart.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- $name := default .Chart.Name .Values.nameOverride -}}
{{- if contains $name .Release.Name -}}
{{- .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{- /*
Create chart name and version as used by the chart label.
*/ -}}
{{- define "nginx-chart.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- /*
Common labels
*/ -}}
{{- define "nginx-chart.labels" -}}
helm.sh/chart: {{ include "nginx-chart.chart" . }}
{{ include "nginx-chart.selectorLabels" . }}
{{- if .Chart.AppVersion -}}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end -}}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}

{{- /*
Selector labels
*/ -}}
{{- define "nginx-chart.selectorLabels" -}}
app.kubernetes.io/name: {{ include "nginx-chart.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- /*
Create the name of the service account to use
*/ -}}
{{- define "nginx-chart.serviceAccountName" -}}
{{- if .Values.serviceAccount.create -}}
{{- default (include "nginx-chart.fullname" .) .Values.serviceAccount.name -}}
{{- else -}}
{{- default "default" .Values.serviceAccount.name -}}
{{- end -}}
{{- end -}}
```

## 5.5 deployment.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "nginx-chart.fullname" . }}
  labels:
    {{- include "nginx-chart.labels" . | nindent 4 }}
spec:
  {{- if not .Values.autoscaling.enabled }}
  replicas: {{ .Values.replicaCount }}
  {{- end }}
  selector:
    matchLabels:
      {{- include "nginx-chart.selectorLabels" . | nindent 6 }}
  template:
    metadata:
      annotations:
        checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}
        {{- with .Values.podAnnotations }}
        {{- toYaml . | nindent 8 }}
        {{- end }}
      labels:
        {{- include "nginx-chart.selectorLabels" . | nindent 8 }}
    spec:
      {{- with .Values.imagePullSecrets }}
      imagePullSecrets:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      serviceAccountName: {{ include "nginx-chart.serviceAccountName" . }}
      securityContext:
        {{- toYaml .Values.podSecurityContext | nindent 8 }}
      containers:
      - name: {{ .Chart.Name }}
        securityContext:
          {{- toYaml .Values.securityContext | nindent 10 }}
        image: "{{ .Values.image.registry }}/{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
        imagePullPolicy: {{ .Values.image.pullPolicy }}
        ports:
        - name: http
          containerPort: 80
          protocol: TCP
        livenessProbe:
          {{- toYaml .Values.livenessProbe | nindent 10 }}
        readinessProbe:
          {{- toYaml .Values.readinessProbe | nindent 10 }}
        resources:
          {{- toYaml .Values.resources | nindent 10 }}
        {{- with .Values.extraEnv }}
        env:
          {{- toYaml . | nindent 10 }}
        {{- end }}
        {{- with .Values.extraVolumeMounts }}
        volumeMounts:
          {{- toYaml . | nindent 10 }}
        {{- end }}
      {{- with .Values.extraVolumes }}
      volumes:
        {{- toYaml . | nindent 6 }}
      {{- end }}
      {{- with .Values.nodeSelector }}
      nodeSelector:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      {{- with .Values.affinity }}
      affinity:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      {{- with .Values.tolerations }}
      tolerations:
        {{- toYaml . | nindent 8 }}
      {{- end }}
```

## 5.6 service.yaml

```yaml
apiVersion: v1
kind: Service
metadata:
  name: {{ include "nginx-chart.fullname" . }}
  labels:
    {{- include "nginx-chart.labels" . | nindent 4 }}
  {{- with .Values.service.annotations }}
  annotations:
    {{- toYaml . | nindent 4 }}
  {{- end }}
spec:
  type: {{ .Values.service.type }}
  ports:
    - port: {{ .Values.service.port }}
      targetPort: {{ .Values.service.targetPort }}
      protocol: TCP
      name: http
  selector:
    {{- include "nginx-chart.selectorLabels" . | nindent 4 }}
```

## 5.7 ingress.yaml

```yaml
{{- if .Values.ingress.enabled -}}
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {{ include "nginx-chart.fullname" . }}
  labels:
    {{- include "nginx-chart.labels" . | nindent 4 }}
  {{- with .Values.ingress.annotations }}
  annotations:
    {{- toYaml . | nindent 4 }}
  {{- end }}
spec:
  {{- if .Values.ingress.className }}
  ingressClassName: {{ .Values.ingress.className }}
  {{- end }}
  {{- if .Values.ingress.tls }}
  tls:
    {{- range .Values.ingress.tls }}
    - hosts:
        {{- range .hosts }}
        - {{ . | quote }}
        {{- end }}
      secretName: {{ .secretName }}
    {{- end }}
  {{- end }}
  rules:
    {{- range .Values.ingress.hosts }}
    - host: {{ .host | quote }}
      http:
        paths:
          {{- range .paths }}
          - path: {{ .path }}
            pathType: {{ .pathType }}
            backend:
              service:
                name: {{ include "nginx-chart.fullname" $ }}
                port:
                  number: {{ $.Values.service.port }}
          {{- end }}
    {{- end }}
{{- end }}
```

## 5.8 NOTES.txt（安装后的提示）

```yaml
Thank you for installing {{ .Chart.Name }}!

Your release is named {{ .Release.Name }}.

To learn more about the release, try:

  $ helm status {{ .Release.Name }}
  $ helm get all {{ .Release.Name }}

{{- if .Values.ingress.enabled }}
The service is accessible from within the cluster at:
  http://{{ include "nginx-chart.fullname" . }}:{{ .Values.service.port }}

{{- if .Values.ingress.hosts }}
External access is available through the following Ingress hosts:
{{- range .Values.ingress.hosts }}
  - http{{ if $.Values.ingress.tls }}s{{ end }}://{{ .host }}
{{- end }}
{{- end }}
{{- end }}
```

---

# Block 6：部署和管理 Release

## 6.1 安装 Chart

```bash
# 从本地目录安装
helm install my-app ./nginx-chart

# 从仓库安装
helm install my-redis bitnami/redis

# 指定命名空间
helm install my-app ./nginx-chart --namespace production

# 指定 values 文件
helm install my-app ./nginx-chart -f values-prod.yaml

# 使用 --set 覆盖参数
helm install my-app ./nginx-chart --set replicaCount=5 --set image.tag=1.26
```

### 验证安装

```bash
# 查看 Release 状态
helm status my-app

# 查看所有 Release
helm list
helm list --all-namespaces

# 查看 Release 的详细信息
helm get values my-app
helm get manifest my-app
```

## 6.2 升级 Release

```bash
# 基本升级
helm upgrade my-app ./nginx-chart

# 升级并指定新参数
helm upgrade my-app ./nginx-chart -f values-prod.yaml

# 使用 --set 升级
helm upgrade my-app ./nginx-chart --set replicaCount=10

# 升级时强制重新创建资源（危险操作）
helm upgrade my-app ./nginx-chart --force
```

## 6.3 回滚

```bash
# 查看历史版本
helm history my-app

# REVISION  STATUS      CHART         APP VERSION  DESCRIPTION
# 1         superseded  nginx-1.0.0   1.25         Install complete
# 2         superseded  nginx-1.0.0   1.25         Upgrade complete
# 3         deployed    nginx-1.1.0   1.26         Upgrade complete

# 回滚到上一个版本
helm rollback my-app

# 回滚到指定版本
helm rollback my-app 2

# 回滚时同时修改参数
helm rollback my-app 2 --set replicaCount=5
```

## 6.4 卸载

```bash
# 基本卸载
helm uninstall my-app

# 卸载但保留历史记录
helm uninstall my-app --keep-history

# 查看已卸载的 Release
helm list --uninstalled
```

## 6.5 调试技巧

```bash
# 模板渲染（不安装，只看结果）
helm template my-app ./nginx-chart

# 模板渲染并显示输出
helm template my-app ./nginx-chart --debug

# 干跑（模拟安装）
helm install my-app ./nginx-chart --dry-run --debug

# 检查 Chart 规范性
helm lint ./nginx-chart

# 查看差异（升级前预览）
helm diff upgrade my-app ./nginx-chart
```

---

# Block 7：Chart Hooks

## 7.1 Hooks 是什么

Chart Hooks 允许在 Release 生命周期的特定时机执行自定义任务，比如数据库初始化、证书生成等。

### Hooks 类型

| Hook | 触发时机 | 典型场景 |
|------|---------|---------|
| `pre-install` | 资源渲染后、K8s 创建前 | 生成密钥、校验依赖 |
| `post-install` | 所有资源创建后 | 数据库初始化、发通知 |
| `pre-delete` | 删除执行前 | 数据备份 |
| `post-delete` | 删除完成后 | 清理外部资源 |
| `pre-upgrade` | 升级前 | 数据迁移准备 |
| `post-upgrade` | 升级后 | 验证升级结果 |
| `pre-rollback` | 回滚前 | 记录当前状态 |
| `post-rollback` | 回滚后 | 验证回滚结果 |
| `test` | helm test 时 | 运行测试 |

### 执行顺序

```text
pre-install → install K8s 资源 → post-install
pre-upgrade → upgrade K8s 资源 → post-upgrade
pre-rollback → rollback K8s 资源 → post-rollback
pre-delete → delete K8s 资源 → post-delete
```

## 7.2 实战示例

### post-install：数据库初始化

```yaml
# templates/post-install-job.yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: {{ .Release.Name }}-init-db
  annotations:
    "helm.sh/hook": post-install
    "helm.sh/hook-weight": "-5"
    "helm.sh/hook-delete-policy": hook-succeeded
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: init-db
        image: postgres:15
        env:
        - name: PGHOST
          value: {{ .Values.db.host }}
        - name: PGUSER
          value: {{ .Values.db.user }}
        - name: PGPASSWORD
          valueFrom:
            secretKeyRef:
              name: {{ .Release.Name }}-db-secret
              key: password
        command:
        - sh
        - -c
        - |
          echo "Running database initialization..."
          psql -c "CREATE DATABASE IF NOT EXISTS {{ .Values.db.name }};"
          psql -d {{ .Values.db.name }} -c "CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, name TEXT);"
          echo "Database initialization completed!"
```

### pre-upgrade：数据迁移

```yaml
# templates/pre-upgrade-job.yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: {{ .Release.Name }}-migration
  annotations:
    "helm.sh/hook": pre-upgrade
    "helm.sh/hook-weight": "-5"
    "helm.sh/hook-delete-policy": before-hook-creation
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: migration
        image: myapp/migrate:latest
        command: ["python", "manage.py", "migrate"]
```

### test：测试 Pod

```yaml
# templates/tests/test-connection.yaml
apiVersion: v1
kind: Pod
metadata:
  name: {{ .Release.Name }}-test-connection
  annotations:
    "helm.sh/hook": test
spec:
  containers:
  - name: wget
    image: busybox:1.36
    command:
    - wget
    - --spider
    - http://{{ include "nginx-chart.fullname" . }}:80
  restartPolicy: Never
```

运行测试：

```bash
helm test my-app
```

## 7.3 Hook 注解详解

### helm.sh/hook

声明 Hook 类型，可以指定多个：

```yaml
"helm.sh/hook": post-install,post-upgrade
```

### helm.sh/hook-weight

执行优先级，数字越小越先执行：

```yaml
"helm.sh/hook-weight": "-5"  # 优先执行
```

### helm.sh/hook-delete-policy

删除策略：

| 策略 | 说明 |
|------|------|
| `before-hook-creation` | 下次执行前删除旧的 Hook |
| `hook-succeeded` | 成功后立即删除 |
| `hook-failed` | 失败后立即删除 |
| `before-hook-creation,hook-succeeded` | 组合策略 |

```yaml
"helm.sh/hook-delete-policy": hook-succeeded
```

---

# Block 8：依赖管理

## 8.1 依赖声明

复杂的 Chart 可能依赖其他 Chart。通过 `Chart.yaml` 声明依赖。

```yaml
# Chart.yaml
apiVersion: v2
name: my-app
version: 1.0.0

dependencies:
  - name: redis
    version: "17.x.x"
    repository: "https://charts.bitnami.com/bitnami"
    condition: redis.enabled
    alias: cache-redis
    tags:
      - cache
      - nosql

  - name: postgresql
    version: "12.x.x"
    repository: "https://charts.bitnami.com/bitnami"
    condition: postgresql.enabled
    tags:
      - database
```

## 8.2 依赖配置

```yaml
# values.yaml
redis:
  enabled: true
  architecture: standalone
  auth:
    enabled: false

postgresql:
  enabled: true
  primary:
    persistence:
      size: 10Gi
```

## 8.3 依赖管理

```bash
# 拉取依赖到 charts/ 目录
helm dependency update

# 查看依赖树
helm dependency list

# 构建依赖关系
helm dependency build
```

## 8.4 alias 和 condition

| 字段 | 说明 | 示例 |
|------|------|------|
| `alias` | 别名，同一 Chart 可引用多次 | `cache-redis`、`session-redis` |
| `condition` | 条件开关 | `redis.enabled` |

```yaml
dependencies:
  - name: redis
    alias: cache-redis
    condition: cache.enabled
  - name: redis
    alias: session-redis
    condition: session.enabled
```

```yaml
# values.yaml
cache:
  enabled: true
session:
  enabled: true
```

---

# Block 9：Chart 仓库

## 9.1 使用公共仓库

### 搜索 Chart

```bash
# 搜索 Redis Chart
helm search repo redis

# 搜索所有仓库的 Chart
helm search hub nginx
```

### 常用公共仓库

```bash
# Bitnami（高质量、维护良好）
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update

# Elastic 官方
helm repo add elastic https://helm.elastic.co

# AWS EKS
helm repo add eks https://aws.github.io/eks-charts
```

## 9.2 搭建私有仓库

### 方案一：Harbor（企业级）

Harbor 是企业级容器镜像仓库，原生支持 Helm Chart：

```bash
# 添加 Harbor 仓库
helm repo add my-harbor https://harbor.example.com/chartrepo/library

# 推送 Chart
helm package ./my-chart
helm push my-chart-1.0.0.tgz my-harbor
```

### 方案二：ChartMuseum（轻量级）

```bash
# Docker 启动 ChartMuseum
docker run -d \
  -p 8080:8080 \
  -v $(pwd)/charts:/charts \
  -e STORAGE=local \
  -e STORAGE_LOCAL_ROOTDIR=/charts \
  chartmuseum/chartmuseum

# 添加仓库
helm repo add my-repo http://localhost:8080

# 推送 Chart
helm push my-chart-1.0.0.tgz my-repo
```

### 方案三：静态 Web 服务器

最简单的方案，只要有 `index.yaml` 即可：

```bash
# 创建 Chart 目录
mkdir -p my-repo/charts
cp my-chart-1.0.0.tgz my-repo/charts/

# 生成索引
helm repo index my-repo

# 启动 HTTP 服务器
python3 -m http.server 8080 --directory my-repo

# 添加仓库
helm repo add my-repo http://localhost:8080
```

## 9.3 Chart 最佳实践

### 仓库结构

```text
my-charts/
├── charts/
│   ├── my-app-1.0.0.tgz
│   ├── my-app-1.1.0.tgz
│   └── my-app-1.2.0.tgz
└── index.yaml
```

### 生成索引

```bash
helm repo index . --url https://charts.example.com
```

---

# Block 10：常见踩坑

## 坑 1：用 latest 标签

### 现象

```yaml
# 🚫 不要这样
image:
  tag: latest
```

### 后果

- `IfNotPresent` 策略下不会拉取新镜像
- 无法追踪具体部署的版本
- 回滚时全靠猜

### 解决方案

```yaml
# ✅ 应该用明确的版本号
image:
  tag: "1.25.3"

# ✅ 或者用 Chart 版本默认
image:
  tag: {{ .Chart.AppVersion }}
```

## 坑 2：敏感信息硬编码

### 现象

```yaml
# 🚫 不要把密码明文写进 values.yaml
database:
  password: "SuperSecret123!"
```

### 后果

- Git 仓库中明文存储密码
- 任何有仓库访问权限的人都能看到

### 解决方案

**方案一：命令行传参**

```bash
helm install my-app ./chart --set database.password=$DB_PASSWORD
```

**方案二：配合 Secret**

```yaml
# values.yaml
database:
  existingSecret: db-secret
  secretKey: password

# templates/deployment.yaml
env:
- name: DB_PASSWORD
  valueFrom:
    secretKeyRef:
      name: {{ .Values.database.existingSecret }}
      key: {{ .Values.database.secretKey }}
```

**方案三：外部密钥管理**

使用 [External Secrets Operator](https://github.com/external-secrets/external-secrets) 或 [Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets)。

## 坑 3：Chart 版本号混乱

### 现象

```yaml
# 🚫 不遵循 SemVer
version: "1.0"
version: "v1.0.0"
version: "1.0.0-beta"
```

### 后果

- Helm 无法正确判断版本先后
- 依赖管理时可能出错

### 解决方案

遵循 Semantic Versioning：

| 版本号 | 什么时候升 | 示例 |
|--------|-----------|------|
| **MAJOR** (x.0.0) | 不兼容的 API 变更 | 去掉了必需字段 |
| **MINOR** (1.x.0) | 向后兼容的新功能 | 新增可选参数 |
| **PATCH** (1.0.x) | 向后兼容的 Bug 修复 | 修正模板语法 |

```yaml
# ✅ 正确的 SemVer
version: 1.2.3
version: 2.0.0-rc.1
version: 1.3.0-beta.2
```

## 坑 4：子 Chart 版本不锁定

### 现象

```yaml
# 🚫 范围太宽，随时可能拉到不兼容的版本
dependencies:
  - name: redis
    version: ">=17.0.0"
```

### 后果

- 依赖升级可能引入破坏性变更
- 不同环境的依赖版本不一致

### 解决方案

```yaml
# ✅ 锁定主版本或精确版本
dependencies:
  - name: redis
    version: "17.11.3"
  - name: postgresql
    version: "12.5.0"
```

## 坑 5：升级前不验证

### 现象

```bash
# 🚫 直接升级，不看会生成什么
helm upgrade my-app ./chart
```

### 后果

- 模板语法错误导致升级失败
- 参数错误导致生成错误的 YAML

### 解决方案

```bash
# ✅ 先 dry-run 看看会渲染出什么
helm upgrade my-app ./chart --dry-run --debug

# ✅ 用 helm lint 检查 Chart 规范性
helm lint ./chart

# ✅ 用 helm diff 看差异
helm diff upgrade my-app ./chart
```

## 坑 6：ConfigMap 更新不触发 Pod 重启

### 现象

```yaml
# ConfigMap 更新后，Pod 不会自动重启
```

### 后果

- 配置更新不生效
- 应用仍在使用旧配置

### 解决方案

**方案一：checksum 注解**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}
  annotations:
    checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}
```

**方案二：使用 Reloader**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
  annotations:
    configmap.reloader.stakater.com/reload: "my-config"
```

**方案三：手动重启**

```bash
kubectl rollout restart deployment my-app
```

---

# 最佳实践清单

| # | 实践 | 级别 |
|---|------|------|
| 1 | 明确指定镜像版本，不用 latest | ⭐⭐⭐ |
| 2 | 敏感信息用 Secret 或外部密钥管理 | ⭐⭐⭐ |
| 3 | 遵循 SemVer 规范 | ⭐⭐⭐ |
| 4 | 锁定子 Chart 版本 | ⭐⭐⭐ |
| 5 | 升级前使用 --dry-run 验证 | ⭐⭐⭐ |
| 6 | 使用 helm lint 检查 Chart | ⭐⭐ |
| 7 | 配置 checksum 注解确保配置更新生效 | ⭐⭐ |
| 8 | 使用 Hooks 处理初始化任务 | ⭐⭐ |
| 9 | 建立私有 Chart 仓库 | ⭐ |
| 10 | 编写 NOTES.txt 提示用户 | ⭐ |

---

# 核心知识点回顾

## Helm 三大概念

| 概念 | 说明 | 类比 |
|------|------|------|
| **Chart** | K8s 资源模板集合 | 软件包 |
| **Repository** | 存放 Chart 的地方 | 软件仓库 |
| **Release** | Chart 的运行实例 | 安装实例 |

## 模板语法速查

| 语法 | 说明 | 示例 |
|------|------|------|
| `{{ .Values.key }}` | 引用 values 中的值 | `{{ .Values.replicaCount }}` |
| `{{ .Release.Name }}` | 引用 Release 名称 | `{{ .Release.Name }}-nginx` |
| `{{- if ... }}` | 条件渲染 | `{{- if .Values.ingress.enabled }}` |
| `{{- range ... }}` | 循环 | `{{- range .Values.env }}` |
| `{{ . \| default "value" }}` | 默认值 | `{{ .Values.tag \| default "latest" }}` |
| `{{ include "name" . }}` | 引用命名模板 | `{{ include "nginx.labels" . }}` |

## 常用命令

| 命令 | 说明 |
|------|------|
| `helm install` | 安装 Chart |
| `helm upgrade` | 升级 Release |
| `helm rollback` | 回滚 Release |
| `helm uninstall` | 卸载 Release |
| `helm list` | 列出 Release |
| `helm status` | 查看 Release 状态 |
| `helm get values` | 获取 Release 的 values |
| `helm history` | 查看历史版本 |
| `helm lint` | 检查 Chart 规范 |
| `helm template` | 渲染模板（不安装） |
| `helm diff` | 查看升级差异 |

## 记忆口诀

> **Helm 三兄弟，Chart、Repo、Release。**
> **模板引擎渲染，values 参数最关键。**
> **install、upgrade、rollback、uninstall。**
> **敏感信息放 Secret，版本号要明文写。**
> **Hooks 生命周期，升级前要 dry-run。**
> **依赖管理声明好，仓库分享更方便。**

---

# 下篇预告

Helm 解决了「如何打包和部署 K8s 应用」的问题，但它引入了一个新的复杂度：**模板语言**。

不是所有人都喜欢写 Go 模板。有些人更习惯直接写 YAML，只是想用一种简单的方式覆盖某些字段。

这就引出了下一篇的主题——**Kustomize**。

Kustomize 是 Kubernetes 原生的配置管理工具，它**不使用模板**，而是用「图层叠加」的方式管理多环境配置：

```yaml
# base/deployment.yaml（基础）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: app
        image: my-app:1.0

# overlays/production/kustomization.yaml（生产层）
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- ../../base
patchesStrategicMerge:
- deployment.yaml

---
# overlays/production/deployment.yaml（覆盖）
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 5
```

如果说 Helm 是「模板引擎」，那 Kustomize 就是「图层叠加」。它更简单、更符合 K8s 原生习惯，但功能相对有限。

下一篇，我们深入聊聊 **Kustomize**——不写模板，也能优雅地管理多环境配置。

---

*📚 本系列所有文章代码示例均可在 GitHub 仓库找到：[k8s-learning](https://github.com/example/k8s-learning)*

*💬 有疑问？欢迎在评论区讨论！*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

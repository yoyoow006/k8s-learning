# K8s Operator 入门：用 CRD 扩展 K8s 能力，开发自己的控制器

> 从零开始学 Kubernetes · 第 35 篇

---

## 开篇场景

周五下午，你接到一个任务：在 K8s 上部署一套 MySQL 主从集群。要求如下：

- 1 个主节点 + 2 个从节点
- 主节点故障时自动切换到从节点
- 每天凌晨 2 点自动备份到 S3
- 新增从节点要自动同步主库数据
- 删除集群时清理所有 PVC 和备份数据

你翻开 StatefulSet 文档，发现它能帮你：

- ✅ 按顺序创建 Pod（主 → 从）
- ✅ 为每个 Pod 分配稳定存储
- ✅ 滚动更新

但它**做不到**：

- ❌ 自动配置主从复制关系
- ❌ 主节点故障时自动选举新主
- ❌ 定时备份到 S3
- ❌ 新从节点自动从主库同步数据

你开始写 Shell 脚本和 Job，15 个 YAML 文件 + 3 个脚本，终于跑起来了。然后主节点挂了，凌晨 3 点你被电话叫醒，手动执行主从切换……

**这就是 Operator 要解决的问题。**

Operator 让你把运维知识编码成软件，让 K8s 自动处理这些复杂操作。它不仅能管理 Pod，还能管理数据复制、备份、故障切换——任何你写的脚本能做的事。

---

## 一、什么是 Operator？

### 1.1 一句话定义

> **Operator = CRD（定义"你要什么"）+ Controller（自动实现"怎么做"）**

用更通俗的话说：

- **CRD**（Custom Resource Definition）= 你给 K8s 添加了一种新的资源类型，比如 `MySQLCluster`
- **Controller**（控制器）= 一个常驻程序，监听这种资源的变化，自动执行相应操作

### 1.2 核心类比

| 传统运维 | K8s Operator |
|---------|--------------|
| 运维人员看监控告警 | Controller 监听 CRD 事件 |
| 运维人员执行恢复脚本 | Controller 自动执行调谐逻辑 |
| 运维人员更新配置文档 | 用户更新 CR 的 YAML |
| 运维人员值班 24×7 | Controller 7×24 自动运行 |

**Operator 本质上是一个"编码的运维工程师"。**

### 1.3 Operator 的工作原理

```
┌─────────────────────────────────────────────────────────────────┐
│                        K8s API Server                           │
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │   Pod        │  │  Deployment  │  │  MySQLCluster (CRD)  │  │
│  │  (内置资源)   │  │  (内置资源)   │  │  (自定义资源)         │  │
│  └──────┬───────┘  └──────────────┘  └──────────┬───────────┘  │
│         │                                        │              │
└─────────┼────────────────────────────────────────┼──────────────┘
          │                                        │
          │              ┌─────────────────────────┘
          │              │
          │              ▼
          │    ┌─────────────────────┐
          │    │   MySQL Operator    │
          │    │   (Controller)       │
          │    │                      │
          │    │  ┌────────────────┐  │
          │    │  │ Reconcile Loop │  │
          │    │  │                 │  │
          │    │  │ 1. 观察当前状态 │  │
          │    │  │ 2. 对比期望状态 │  │
          │    │  │ 3. 执行修复操作 │  │
          │    │  └────────────────┘  │
          │    │                      │
          │    └──┬──────┬──────┬─────┘
          │       │      │      │
          ▼       ▼      ▼      ▼
     ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐
     │ Pod │ │ Pod │ │ Svc │ │ Job │
     │mysql│ │mysql│ │     │ │备份 │
     │master│ │slave│ │     │ │     │
     └─────┘ └─────┘ └─────┘ └─────┘
```

**工作流程**：

1. 用户创建一个 `MySQLCluster` 自定义资源（CR），声明"我要 1 主 2 从"
2. Controller 监听到新的 CR 被创建
3. Controller 的 Reconcile 逻辑被触发，创建 StatefulSet、Service、ConfigMap 等资源
4. Controller 持续观察集群状态，发现主节点故障时自动执行切换

### 1.4 为什么不用 Helm / Kustomize？

| 工具 | 适合场景 | 局限 |
|------|---------|------|
| **Helm** | 一次性部署静态配置 | 部署完就走了，不管后续运维 |
| **Kustomize** | 多环境配置覆盖 | 同上，只是模板工具 |
| **Operator** | 持续管理有状态应用的全生命周期 | 开发成本较高 |

> **Helm 是"快递员"——送到就走；Operator 是"管家"——全程负责。**

---

## 二、核心概念详解

### 2.1 CRD（Custom Resource Definition）

CRD 是你向 K8s 注册的一种新资源类型。注册之后，`kubectl` 就能认识它：

```bash
# 注册 CRD 后，你可以像操作 Pod 一样操作自定义资源
kubectl get mysqlclusters
kubectl describe mysqlcluster my-db
kubectl apply -f my-database.yaml
```

CRD 本身只是一个"schema 定义"，类似于数据库的表结构。它声明这种资源有哪些字段、什么类型。

### 2.2 Custom Resource（CR）

CR 是 CRD 的一个实例，类似于数据库表中的一行记录：

```yaml
# 这是一个 CR —— MySQLCluster 的一个实例
apiVersion: database.example.com/v1alpha1
kind: MySQLCluster
metadata:
  name: my-app-db
spec:
  replicas: 3
  version: "8.0"
  backup:
    schedule: "0 2 * * *"
    storageLocation: "s3://my-bucket/backups"
```

用户通过创建和修改 CR 来表达"我要什么"，Controller 负责实现"怎么做"。

### 2.3 Controller（控制器）

Controller 是一个常驻进程，核心工作循环：

```
┌──────────────────────────────────────────────┐
│           Reconciliation Loop                │
│                                              │
│   ┌─────────────┐                            │
│   │  观察状态    │ ◄─── 从 K8s API 读取      │
│   └──────┬──────┘                            │
│          ▼                                   │
│   ┌─────────────┐                            │
│   │  对比差异    │ ◄─── 期望 vs 实际         │
│   └──────┬──────┘                            │
│          ▼                                   │
│   ┌─────────────┐                            │
│   │  执行调谐    │ ───► 写入 K8s API          │
│   └─────────────┘     （创建/更新/删除资源）   │
│                                              │
└──────────────────────────────────────────────┘
```

这个循环叫 **Reconciliation Loop**（调谐循环），是 Operator 的心脏。

**关键特性：幂等性**。无论 Reconcile 被触发多少次，结果应该一样。因为每次都是"观察当前状态 → 对比期望状态 → 修复差异"，而不是按顺序执行步骤。

### 2.4 Informer 和 Cache机制

Controller 怎么知道资源变化了？两种方式：

| 方式 | 原理 | 优缺点 |
|------|------|--------|
| **轮询** | 定期调用 K8s API 查询 | 简单但效率低，给 API Server 压力大 |
| **Informer**（实际使用） | 订阅事件 + 本地缓存 | 高效，但实现复杂（框架已帮你封装好） |

**Informer 工作原理**：

```
K8s API Server ──(Watch 事件流)──► Informer
                                     │
                          ┌──────────┴──────────┐
                          │                      │
                     本地 Cache              事件队列
                   （快速读取）            （触发 Reconcile）
```

好消息是，用 Kubebuilder 或 Operator SDK 开发时，这些底层机制都被封装好了，你只需要实现 Reconcile 方法。

### 2.5 声明式 vs 命令式

理解这个区别很重要：

```yaml
# ❌ 命令式：告诉系统"做什么操作"
# 这不是 K8s 风格
apiVersion: v1
kind: Pod
metadata:
  name: create-mysql-master
spec:
  containers:
  - name: action
    image: mysql-installer
    command: ["install", "mysql", "--master"]

# ✅ 声明式：告诉系统"我要什么状态"
# 这是 Operator 风格
apiVersion: database.example.com/v1alpha1
kind: MySQLCluster
spec:
  replicas: 3    # ← 我要 3 个实例
  mode: primary-secondary  # ← 主从模式
```

Controller 读到"我要 3 个实例"，自己决定怎么创建。如果已经有了 3 个，什么都不做；如果有 5 个，删掉 2 个。

---

## 三、第一个 CRD：定义自定义资源

### 3.1 场景：WebApp Operator

我们来定义一个 `WebApp` CRD，用户只需声明镜像、副本数和域名，Operator 自动创建 Deployment、Service 和 Ingress。

### 3.2 定义 CRD

```yaml
# webapp-crd.yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: webapps.webapp.example.com
spec:
  group: webapp.example.com        # API 组
  names:
    kind: WebApp                    # 资源类型名
    listKind: WebAppList            # 列表类型
    singular: webapp                # 单数名
    plural: webapps                 # 复数名
    shortNames: ["wa"]              # kubectl get wa
  scope: Namespaced                 # 命名空间级别（vs Cluster）
  versions:
  - name: v1alpha1                  # 版本号
    served: true                    # 是否提供此版本
    storage: true                   # 是否为存储版本（只能有一个）
    schema:
      openAPIV3Schema:              # 用 OpenAPI v3 定义字段
        type: object
        required: ["spec"]
        properties:
          spec:
            type: object
            required: ["image"]
            properties:
              # 镜像地址
              image:
                type: string
                description: "容器镜像地址"
              # 副本数
              replicas:
                type: integer
                minimum: 1
                maximum: 100
                default: 1
              # 端口号
              port:
                type: integer
                minimum: 1
                maximum: 65535
                default: 80
              # 域名（可选）
              host:
                type: string
              # 资源限制
              resources:
                type: object
                properties:
                  limits:
                    type: object
                    properties:
                      cpu:
                        type: string
                      memory:
                        type: string
                  requests:
                    type: object
                    properties:
                      cpu:
                        type: string
                      memory:
                        type: string
          status:
            type: object
            properties:
              # 当前副本数
              readyReplicas:
                type: integer
              # 已分配的 Pod 名称列表
              podNames:
                type: array
                items:
                  type: string
              # 应用 URL
              url:
                type: string
              # 最后一次调谐时间
              lastReconcileTime:
                type: string
                format: date-time
    # 额外打印列（kubectl get 时显示更多信息）
    additionalPrinterColumns:
    - name: Image
      type: string
      jsonPath: .spec.image
    - name: Replicas
      type: integer
      jsonPath: .spec.replicas
    - name: Ready
      type: integer
      jsonPath: .status.readyReplicas
    - name: Age
      type: date
      jsonPath: .metadata.creationTimestamp
```

### 3.3 创建 CRD

```bash
kubectl apply -f webapp-crd.yaml
```

验证：

```bash
# 查看所有 CRD
kubectl get crd | grep webapp

# 查看详细信息
kubectl describe crd webapps.webapp.example.com
```

### 3.4 创建 CR 实例

```yaml
# my-webapp.yaml
apiVersion: webapp.example.com/v1alpha1
kind: WebApp
metadata:
  name: my-site
  namespace: production
spec:
  image: nginx:1.25
  replicas: 3
  port: 80
  host: my-site.example.com
  resources:
    requests:
      cpu: 100m
      memory: 128Mi
    limits:
      cpu: 500m
      memory: 512Mi
```

```bash
kubectl apply -f my-webapp.yaml

# 此时 CRD 已注册，kubectl 认识 WebApp
kubectl get webapp -n production
kubectl get wa -n production    # 用短名
```

输出：

```
NAME     IMAGE         REPLICAS   READY   AGE
my-site  nginx:1.25    3          0       5s
```

> 注意 `READY` 列显示 0，因为还没有 Controller 来处理它。接下来我们来写 Controller。

---

## 四、编写 Controller：调谐循环实战

### 4.1 为什么用 Kubebuilder？

Kubebuilder 是 K8s 官方推荐的 Operator 开发框架，提供了：

- **项目脚手架**：自动生成项目结构
- **代码生成**：自动生成 DeepCopy、Clientset 等代码
- **测试框架**：envtest 环境
- **Makefile/CI**：一键构建和测试

### 4.2 安装 Kubebuilder

```bash
# 下载最新版 Kubebuilder
curl -L -o kubebuilder "https://go.kubebuilder.io/dl/latest/$(go env GOOS)/$(go env GOARCH)"
chmod +x kubebuilder && mv kubebuilder /usr/local/bin/

# 确认安装
kubebuilder version
```

> 前置条件：需要安装 Go 1.21+。

### 4.3 初始化项目

```bash
# 创建项目目录
mkdir webapp-operator && cd webapp-operator

# 初始化 Go module
go mod init github.com/example/webapp-operator

# 初始化 Kubebuilder 项目
kubebuilder init \
  --domain example.com \
  --repo github.com/example/webapp-operator

# 创建 API（CRD + Controller）
kubebuilder create api \
  --group webapp \
  --version v1alpha1 \
  --kind WebApp \
  --resource --controller
```

### 4.4 项目结构

```
webapp-operator/
├── main.go                    # 入口文件
├── go.mod
├── Makefile                   # 构建、测试、部署
├── PROJECT                    # Kubebuilder 项目配置
├── api/
│   └── v1alpha1/
│       ├── webapp_types.go    # WebApp 的 Go 类型定义 ★
│       ├── groupversion_info.go
│       ├── zz_generated.deepcopy.go  # 自动生成
│       └── zz_generated.openapi.go   # 自动生成
├── internal/
│   └── controller/
│       └── webapp_controller.go  # Controller 逻辑 ★
├── config/
│   ├── crd/                   # CRD YAML
│   ├── default/               # Kustomize 配置
│   ├── manager/               # 部署 Operator 的 YAML
│   ├── rbac/                  # RBAC 权限
│   └── samples/               # 示例 CR
│       └── webapp_v1alpha1_webapp.yaml
└── cmd/
    └── main.go                # 部分版本可能有
```

### 4.5 定义 Go 类型

编辑 `api/v1alpha1/webapp_types.go`：

```go
package v1alpha1

import (
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
)

// WebAppSpec 定义用户的期望状态
// +kubebuilder:validation:Required
type WebAppSpec struct {
	// 镜像地址，例如 nginx:1.25
	Image string `json:"image"`

	// 副本数，默认 1
	// +kubebuilder:default=1
	// +kubebuilder:validation:Minimum=1
	// +kubebuilder:validation:Maximum=100
	Replicas int32 `json:"replicas,omitempty"`

	// 容器端口，默认 80
	// +kubebuilder:default=80
	Port int32 `json:"port,omitempty"`

	// 可选的域名
	Host string `json:"host,omitempty"`

	// 资源限制
	Resources ResourceSpec `json:"resources,omitempty"`
}

// ResourceSpec 资源配置
type ResourceSpec struct {
	Requests ResourceValues `json:"requests,omitempty"`
	Limits   ResourceValues `json:"limits,omitempty"`
}

// ResourceValues CPU 和 Memory
type ResourceValues struct {
	CPU    string `json:"cpu,omitempty"`
	Memory string `json:"memory,omitempty"`
}

// WebAppStatus 定义资源的实际状态
type WebAppStatus struct {
	// 当前就绪副本数
	ReadyReplicas int32 `json:"readyReplicas,omitempty"`

	// Pod 名称列表
	PodNames []string `json:"podNames,omitempty"`

	// 应用访问地址
	URL string `json:"url,omitempty"`

	// 最后调谐时间
	LastReconcileTime *metav1.Time `json:"lastReconcileTime,omitempty"`
}

// +kubebuilder:object:root=true
// +kubebuilder:subresource:status
// +kubebuilder:printcolumn:name="Image",type=string,jsonPath=".spec.image"
// +kubebuilder:printcolumn:name="Replicas",type=integer,jsonPath=".spec.replicas"
// +kubebuilder:printcolumn:name="Ready",type=integer,jsonPath=".status.readyReplicas"
// +kubebuilder:printcolumn:name="Age",type=date,jsonPath=".metadata.creationTimestamp"

// WebApp 是 WebApp 自定义资源
type WebApp struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`

	Spec   WebAppSpec   `json:"spec,omitempty"`
	Status WebAppStatus `json:"status,omitempty"`
}

// +kubebuilder:object:root=true

// WebAppList 包含多个 WebApp
type WebAppList struct {
	metav1.TypeMeta `json:",inline"`
	metav1.ListMeta `json:"metadata,omitempty"`
	Items           []WebApp `json:"items"`
}

func init() {
	SchemeBuilder.Register(&WebApp{}, &WebAppList{})
}
```

> 💡 `+kubebuilder:` 注释是 Kubebuilder 的标记（marker），用来自动生成 CRD YAML 和 RBAC 规则。`make manifests` 命令会读取这些标记生成对应的 YAML。

### 4.6 实现 Reconcile 方法

Reconcile 是 Controller 的核心。编辑 `internal/controller/webapp_controller.go`：

```go
package controller

import (
	"context"
	"fmt"
	"time"

	appsv1 "k8s.io/api/apps/v1"
	corev1 "k8s.io/api/core/v1"
	networkingv1 "k8s.io/api/networking/v1"
	"k8s.io/apimachinery/pkg/api/errors"
	"k8s.io/apimachinery/pkg/api/resource"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/types"
	"k8s.io/apimachinery/pkg/util/intstr"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/controller/controllerutil"
	"sigs.k8s.io/controller-runtime/pkg/log"

	webappv1alpha1 "github.com/example/webapp-operator/api/v1alpha1"
)

// WebAppReconciler 负责调谐 WebApp 资源
type WebAppReconciler struct {
	client.Client
	Scheme *runtime.Scheme
}

// RBAC 权限声明（Kubebuilder 会根据这些标记生成 Role/ClusterRole）
//+kubebuilder:rbac:groups=webapp.example.com,resources=webapps,verbs=get;list;watch;create;update;patch;delete
//+kubebuilder:rbac:groups=webapp.example.com,resources=webapps/status,verbs=get;update;patch
//+kubebuilder:rbac:groups=webapp.example.com,resources=webapps/finalizers,verbs=update
//+kubebuilder:rbac:groups=apps,resources=deployments,verbs=get;list;watch;create;update;patch;delete
//+kubebuilder:rbac:groups=core,resources=services,verbs=get;list;watch;create;update;patch;delete
//+kubebuilder:rbac:groups=networking.k8s.io,resources=ingresses,verbs=get;list;watch;create;update;patch;delete

// Reconcile 是核心调谐方法
// 每当 WebApp 资源发生变化时，此方法被调用
func (r *WebAppReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
	logger := log.FromContext(ctx)

	// ==================== 第 1 步：获取 CR 实例 ====================
	var webapp webappv1alpha1.WebApp
	if err := r.Get(ctx, req.NamespacedName, &webapp); err != nil {
		if errors.IsNotFound(err) {
			// 资源已被删除，无需处理
			logger.Info("WebApp 资源已删除")
			return ctrl.Result{}, nil
		}
		return ctrl.Result{}, err
	}

	logger.Info("开始调谐", "name", webapp.Name, "replicas", webapp.Spec.Replicas)

	// ==================== 第 2 步：确保 Deployment 存在 ====================
	deployment := r.buildDeployment(&webapp)
	if err := controllerutil.SetControllerReference(&webapp, deployment, r.Scheme); err != nil {
		return ctrl.Result{}, err
	}

	// 检查 Deployment 是否已存在
	var existingDeploy appsv1.Deployment
	err := r.Get(ctx, types.NamespacedName{
		Name:      deployment.Name,
		Namespace: webapp.Namespace,
	}, &existingDeploy)

	if err != nil && errors.IsNotFound(err) {
		// 不存在，创建
		logger.Info("创建 Deployment", "name", deployment.Name)
		if err := r.Create(ctx, deployment); err != nil {
			logger.Error(err, "创建 Deployment 失败")
			return ctrl.Result{}, err
		}
	} else if err == nil {
		// 已存在，检查是否需要更新
		if existingDeploy.Spec.Replicas == nil ||
			*existingDeploy.Spec.Replicas != webapp.Spec.Replicas ||
			existingDeploy.Spec.Template.Spec.Containers[0].Image != webapp.Spec.Image {

			logger.Info("更新 Deployment", "name", deployment.Name)
			existingDeploy.Spec = deployment.Spec
			if err := r.Update(ctx, &existingDeploy); err != nil {
				return ctrl.Result{}, err
			}
		}
	} else {
		return ctrl.Result{}, err
	}

	// ==================== 第 3 步：确保 Service 存在 ====================
	svc := r.buildService(&webapp)
	if err := controllerutil.SetControllerReference(&webapp, svc, r.Scheme); err != nil {
		return ctrl.Result{}, err
	}

	var existingSvc corev1.Service
	err = r.Get(ctx, types.NamespacedName{
		Name:      svc.Name,
		Namespace: webapp.Namespace,
	}, &existingSvc)

	if err != nil && errors.IsNotFound(err) {
		logger.Info("创建 Service", "name", svc.Name)
		if err := r.Create(ctx, svc); err != nil {
			return ctrl.Result{}, err
		}
	} else if err != nil {
		return ctrl.Result{}, err
	}

	// ==================== 第 4 步：确保 Ingress 存在（如果配置了域名）====================
	if webapp.Spec.Host != "" {
		ingress := r.buildIngress(&webapp)
		if err := controllerutil.SetControllerReference(&webapp, ingress, r.Scheme); err != nil {
			return ctrl.Result{}, err
		}

		var existingIng networkingv1.Ingress
		err = r.Get(ctx, types.NamespacedName{
			Name:      ingress.Name,
			Namespace: webapp.Namespace,
		}, &existingIng)

		if err != nil && errors.IsNotFound(err) {
			logger.Info("创建 Ingress", "name", ingress.Name)
			if err := r.Create(ctx, ingress); err != nil {
				return ctrl.Result{}, err
			}
		} else if err != nil {
			return ctrl.Result{}, err
		}
	}

	// ==================== 第 5 步：更新 Status ====================
	// 获取 Deployment 的就绪副本数
	if err := r.Get(ctx, types.NamespacedName{
		Name:      deployment.Name,
		Namespace: webapp.Namespace,
	}, &existingDeploy); err == nil {

		webapp.Status.ReadyReplicas = existingDeploy.Status.ReadyReplicas
		webapp.Status.LastReconcileTime = &metav1.Time{Time: time.Now()}

		// 构建访问 URL
		if webapp.Spec.Host != "" {
			webapp.Status.URL = fmt.Sprintf("http://%s", webapp.Spec.Host)
		} else {
			webapp.Status.URL = fmt.Sprintf("http://%s.%s.svc.cluster.local:%d",
				svc.Name, webapp.Namespace, webapp.Spec.Port)
		}

		// 收集 Pod 名称
		var podList corev1.PodList
		_ = r.List(ctx, &podList, client.InNamespace(webapp.Namespace),
			client.MatchingLabels{"app": webapp.Name})
		podNames := make([]string, 0, len(podList.Items))
		for _, pod := range podList.Items {
			podNames = append(podNames, pod.Name)
		}
		webapp.Status.PodNames = podNames

		// 更新 Status 子资源
		if err := r.Status().Update(ctx, &webapp); err != nil {
			logger.Error(err, "更新 Status 失败")
			// 不返回错误，下次 Reconcile 会重试
		}
	}

	// ==================== 第 6 步：判断是否需要重新排队 ====================
	if webapp.Status.ReadyReplicas != webapp.Spec.Replicas {
		// 副本数还没到位，30 秒后重新排队
		logger.Info("副本数未达标，重新排队",
			"expected", webapp.Spec.Replicas,
			"ready", webapp.Status.ReadyReplicas)
		return ctrl.Result{RequeueAfter: 30 * time.Second}, nil
	}

	logger.Info("调谐完成", "ready", webapp.Status.ReadyReplicas)
	return ctrl.Result{}, nil
}

// buildDeployment 构建 Deployment 对象
func (r *WebAppReconciler) buildDeployment(webapp *webappv1alpha1.WebApp) *appsv1.Deployment {
	replicas := webapp.Spec.Replicas
	return &appsv1.Deployment{
		ObjectMeta: metav1.ObjectMeta{
			Name:      webapp.Name,
			Namespace: webapp.Namespace,
			Labels: map[string]string{
				"app": webapp.Name,
			},
		},
		Spec: appsv1.DeploymentSpec{
			Replicas: &replicas,
			Selector: &metav1.LabelSelector{
				MatchLabels: map[string]string{"app": webapp.Name},
			},
			Template: corev1.PodTemplateSpec{
				ObjectMeta: metav1.ObjectMeta{
					Labels: map[string]string{"app": webapp.Name},
				},
				Spec: corev1.PodSpec{
					Containers: []corev1.Container{{
						Name:  "app",
						Image: webapp.Spec.Image,
						Ports: []corev1.ContainerPort{{
							ContainerPort: webapp.Spec.Port,
						}},
						Resources: buildResourceRequirements(webapp),
					}},
				},
			},
		},
	}
}

// buildService 构建 Service 对象
func (r *WebAppReconciler) buildService(webapp *webappv1alpha1.WebApp) *corev1.Service {
	return &corev1.Service{
		ObjectMeta: metav1.ObjectMeta{
			Name:      webapp.Name,
			Namespace: webapp.Namespace,
		},
		Spec: corev1.ServiceSpec{
			Selector: map[string]string{"app": webapp.Name},
			Ports: []corev1.ServicePort{{
				Port:       webapp.Spec.Port,
				TargetPort: intstr.FromInt(int(webapp.Spec.Port)),
			}},
		},
	}
}

// buildIngress 构建 Ingress 对象
func (r *WebAppReconciler) buildIngress(webapp *webappv1alpha1.WebApp) *networkingv1.Ingress {
	pathtype := networkingv1.PathTypePrefix
	return &networkingv1.Ingress{
		ObjectMeta: metav1.ObjectMeta{
			Name:      webapp.Name,
			Namespace: webapp.Namespace,
		},
		Spec: networkingv1.IngressSpec{
			IngressClassName: ptrToString("nginx"),
			Rules: []networkingv1.IngressRule{{
				Host: webapp.Spec.Host,
				IngressRuleValue: networkingv1.IngressRuleValue{
					HTTP: &networkingv1.HTTPIngressRuleValue{
						Paths: []networkingv1.HTTPIngressPath{{
							Path:     "/",
							PathType: &pathtype,
							Backend: networkingv1.IngressBackend{
								Service: &networkingv1.IngressServiceBackend{
									Name: webapp.Name,
									Port: networkingv1.ServiceBackendPort{
										Number: webapp.Spec.Port,
									},
								},
							},
						}},
						},
					},
				},
			},
		},
	}
}

// SetupWithManager 注册 Controller 到 Manager
func (r *WebAppReconciler) SetupWithManager(mgr ctrl.Manager) error {
	return ctrl.NewControllerManagedBy(mgr).
		For(&webappv1alpha1.WebApp{}).
		// 监听关联资源的变化，触发 Reconcile
		Owns(&appsv1.Deployment{}).
		Owns(&corev1.Service{}).
		Owns(&networkingv1.Ingress{}).
		Complete(r)
}

// buildResourceRequirements 从 CR 构建 K8s 资源限制
func buildResourceRequirements(webapp *webappv1alpha1.WebApp) corev1.ResourceRequirements {
	req := corev1.ResourceList{}
	lim := corev1.ResourceList{}

	if webapp.Spec.Resources.Requests.CPU != "" {
		req[corev1.ResourceCPU] = resource.MustParse(webapp.Spec.Resources.Requests.CPU)
	}
	if webapp.Spec.Resources.Requests.Memory != "" {
		req[corev1.ResourceMemory] = resource.MustParse(webapp.Spec.Resources.Requests.Memory)
	}
	if webapp.Spec.Resources.Limits.CPU != "" {
		lim[corev1.ResourceCPU] = resource.MustParse(webapp.Spec.Resources.Limits.CPU)
	}
	if webapp.Spec.Resources.Limits.Memory != "" {
		lim[corev1.ResourceMemory] = resource.MustParse(webapp.Spec.Resources.Limits.Memory)
	}

	return corev1.ResourceRequirements{Requests: req, Limits: lim}
}

func ptrToString(s string) *string { return &s }
```

### 4.7 构建和部署

```bash
# 生成 CRD YAML 和 RBAC 规则
make manifests

# 生成 DeepCopy 方法等代码
make generate

# 构建 Docker 镜像
make docker-build IMG=ghcr.io/example/webapp-operator:v0.1.0
make docker-push IMG=ghcr.io/example/webapp-operator:v0.1.0

# 部署到集群
make install          # 安装 CRD
make deploy IMG=ghcr.io/example/webapp-operator:v0.1.0  # 部署 Operator

# 验证
kubectl get deployments -n webapp-operator-system
kubectl get pods -n webapp-operator-system
```

```bash
# 应用 CR 实例，观察 Operator 自动创建资源
kubectl apply -f config/samples/webapp_v1alpha1_webapp.yaml

# 检查自动创建的 Deployment 和 Service
kubectl get deploy,svc -n default

# 查看 WebApp 状态
kubectl get webapp
```

> ✅ 如果一切正常，你会看到 Deployment 被自动创建，副本数开始滚动启动，`READY` 列逐渐变为你期望的数值。

---

## 五、高级特性

### 5.1 Status 子资源

K8s 的 Status 和 Spec 是分开管理的。用户更新 Spec（期望状态），Controller 更新 Status（实际状态）。

```
┌────────────────────────────────────────────┐
│               WebApp CR                     │
│                                            │
│  Spec（用户声明）         Status（控制器填写）│
│  ┌──────────────┐        ┌──────────────┐ │
│  │ image        │        │ readyReplicas│ │
│  │ replicas: 3  │  ───►  │ podNames     │ │
│  │ port: 80     │        │ url          │ │
│  │ host: ...    │        │ phase        │ │
│  └──────────────┘        │ reconcileTime│ │
│                           └──────────────┘ │
└────────────────────────────────────────────┘
```

为什么要分开？**防止冲突**。用户改 Spec 时不会覆盖 Status，Controller 更新 Status 时不会触发新的调谐循环。

在 Go 代码中，更新 Status 使用 `r.Status().Update()` 而不是 `r.Update()`：

```go
// ✅ 正确：更新 Status 子资源
err = r.Status().Update(ctx, &webapp)

// ❌ 错误：直接 Update 会触发无限循环
err = r.Update(ctx, &webapp)
```

### 5.2 Owner Reference：级联删除

当我们创建 Deployment 时，设置了 Owner Reference：

```go
controllerutil.SetControllerReference(&webapp, deployment, r.Scheme)
```

这意味着 Deployment 的 Owner 是 WebApp CR。当 WebApp 被删除时，K8s 会**自动级联删除**所有关联的 Deployment、Service、Ingress。

```
删除 WebApp CR
    │
    ▼
K8s 检测到 Owner Reference
    │
    ├──► 删除 Deployment
    ├──► 删除 Service
    └──► 删除 Ingress
```

> ⚠️ 跨 namespace 的资源不能设置 Owner Reference。如果你的 Operator 需要管理跨 namespace 资源，需要用 Finalizer 代替。

### 5.3 Finalizer：清理资源

有些清理工作不能依赖 Owner Reference：外部资源（云盘、DNS 记录、第三方服务）不会自动删除。

**Finalizer 的作用**：在资源被真正删除之前，给 Controller 一次执行清理逻辑的机会。

```go
const finalizerName = "webapp.example.com/cleanup"

func (r *WebAppReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
	var webapp webappv1alpha1.WebApp
	if err := r.Get(ctx, req.NamespacedName, &webapp); err != nil {
		if errors.IsNotFound(err) {
			return ctrl.Result{}, nil
		}
		return ctrl.Result{}, err
	}

	// 检查是否正在被删除
	if !webapp.DeletionTimestamp.IsZero() {
		// 有 Finalizer → 执行清理
		if controllerutil.ContainsFinalizer(&webapp, finalizerName) {
			// ===== 清理逻辑 =====
			// 例如：删除外部 DNS 记录、清理云盘快照、通知监控系统
			r.cleanupExternalResources(&webapp)

			// 清理完成后，移除 Finalizer
			controllerutil.RemoveFinalizer(&webapp, finalizerName)
			if err := r.Update(ctx, &webapp); err != nil {
				return ctrl.Result{}, err
			}
		}
		return ctrl.Result{}, nil
	}

	// 创建时添加 Finalizer
	if !controllerutil.ContainsFinalizer(&webapp, finalizerName) {
		controllerutil.AddFinalizer(&webapp, finalizerName)
		if err := r.Update(ctx, &webapp); err != nil {
			return ctrl.Result{}, err
		}
	}

	// ... 正常调谐逻辑 ...
	return ctrl.Result{}, nil
}

func (r *WebAppReconciler) cleanupExternalResources(webapp *webappv1alpha1.WebApp) {
	// 清理云盘、DNS、外部监控等
	log.Log.Info("清理外部资源", "webapp", webapp.Name)
}
```

**生命周期**：

```
创建 CR → 添加 Finalizer
    │
删除 CR（DeletionTimestamp 被设置，但资源还在）
    │
    ▼
Reconcile 检测到正在删除
    │
执行清理逻辑（删云盘、清 DNS）
    │
移除 Finalizer
    │
    ▼
K8s 真正删除资源（Finalizer 都移除了才删除）
```

### 5.4 Webhook：验证和变更

Webhook 分两种：

| 类型 | 触发时机 | 用途 |
|------|---------|------|
| **Validating Webhook** | 创建/更新/删除前 | 校验字段合法性，拒绝非法请求 |
| **Mutating Webhook** | 创建/更新/删除前（在 Validating 之前） | 自动注入默认值，修改资源 |

**示例：确保 replicas 不为 0**

```go
// api/v1alpha1/webapp_validation.go

import (
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/util/validation/field"
	webhook "sigs.k8s.io/controller-runtime/pkg/webhook"
)

// ValidateCreate 创建时验证
func (r *WebApp) ValidateCreate() error {
	return r.validateReplicas()
}

// ValidateUpdate 更新时验证
func (r *WebApp) ValidateUpdate(old runtime.Object) error {
	return r.validateReplicas()
}

// ValidateDelete 删除时验证（通常不阻止删除）
func (r *WebApp) ValidateDelete() error {
	return nil
}

func (r *WebApp) validateReplicas() error {
	if r.Spec.Replicas <= 0 {
		return field.Invalid(
			field.NewPath("spec", "replicas"),
			r.Spec.Replicas,
			"replicas 必须 >= 1",
		)
	}
	if r.Spec.Image == "" {
		return field.Required(
			field.NewPath("spec", "image"),
				"image 是必填字段",
		)
	}
	return nil
}
```

启用 Webhook 后，`kubectl apply` 时会自动调用验证逻辑。如果验证失败，API Server 会返回错误并拒绝操作。

---

## 六、真实 Operator 案例分析

### 6.1 MySQL Operator（PressDB/mysql-operator）

**问题**：MySQL 主从集群的运维复杂——主从复制配置、故障切换、备份恢复。

**CRD 设计**：

```yaml
apiVersion: mysql.pressdb.org/v1alpha1
kind: MysqlCluster
metadata:
  name: prod-db
spec:
  replicas: 3          # 1 主 2 从
  version: "8.0.35"
  secretName: db-creds  # 引用存储密码的 Secret
  backup:
    schedule: "0 2 * * *"
    s3Bucket: my-backups
  resources:
    requests:
      memory: 2Gi
      cpu: 1
```

**Controller 做了什么**：
- 创建 StatefulSet（MySQL Pod）+ Headless Service
- 初始化主节点，配置 GTID 复制
- 监测主节点故障，自动选举新主（基于 GTID 位置比较）
- 定时执行 `mysqldump` 或 `xtrabackup` 备份到 S3
- 新从节点加入时自动从主库全量同步
- `kubectl get mysqlcluster prod-db -w` 实时查看状态

### 6.2 Prometheus Operator

**问题**：Prometheus 配置繁琐（ServiceMonitor、PrometheusRule、AlertmanagerConfig……）。

**核心 CRD**：

| CRD | 作用 | 使用场景 |
|-----|------|---------|
| **Prometheus** | 定义 Prometheus 实例 | 控制实例数量、资源限制、存储 |
| **ServiceMonitor** | 定义抓取目标 | 声明"监控带这些 label 的 Service」|
| **PrometheusRule** | 定义告警规则 | PromQL 告警 + 录制规则 |
| **AlertmanagerConfig** | 定义告警路由 | 告警分级、通知渠道 |

**ServiceMonitor 示例**：

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: my-app-monitor
  labels:
    release: prometheus    # Prometheus 实例通过 label selector 关联
spec:
  selector:
    matchLabels:
      app: my-app           # 选择要监控的 Service
  endpoints:
  - port: metrics          # Service 的端口名
    path: /metrics          # 指标路径
    interval: 15s           # 抓取间隔
```

**为什么 Prometheus Operator 重要**？它让监控配置也变成了声明式资源。你不需要登录 Prometheus 修改配置文件，只需创建/修改 ServiceMonitor YAML。

### 6.3 Redis Operator（OT-Container-Kit/redis-operator）

**CRD 设计**：

```yaml
apiVersion: redis.redis.opstreelabs.in/v1beta2
kind: RedisCluster
metadata:
  name: my-redis
spec:
  clusterSize: 6         # 3 主 3 从
  version: "7.2.4"
  storage:
    volumeClaimTemplate:
      spec:
        accessModes: ["ReadWriteOnce"]
        resources:
          requests:
            storage: 5Gi
  redisExporter:
    enabled: true           # 自动暴露 Prometheus 指标
```

**Controller 做了什么**：
- 创建 StatefulSet + Headless Service
- 运行 `redis-cli --cluster create` 自动建集群
- 节点故障时自动故障转移
- 扩缩容时自动重新分片（resharding）
- 可选集成 RedisExporter 暴露 Prometheus 指标

### 6.4 案例对比

| Operator | 管理对象 | 核心能力 | Star 数 |
|----------|---------|---------|---------|
| **mysql-operator** | MySQL 集群 | 主从复制、故障切换、备份 | ~3.2k |
| **prometheus-operator** | Prometheus 监控 | ServiceMonitor、告警规则 | ~9.8k |
| **redis-operator** | Redis 集群 | 分片、故障转移、扩缩容 | ~2.5k |
| **cert-manager** | TLS 证书 | 自动申请/续期 Let's Encrypt | ~12k |
| **sealed-secrets** | 加密 Secret | 用公钥加密，集群内私钥解密 | ~7.8k |

> 💡 **思路启发**：如果你发现团队反复用 YAML + 脚本管理某个有状态应用，这就是 Operator 的好场景。

---

## 七、Operator 框架选型

### 7.1 主流框架对比

| 框架 | 语言 | 特点 | 推荐度 |
|------|------|------|--------|
| **Kubebuilder** | Go | K8s 官方推荐，脚手架完善，社区最大 | ⭐⭐⭐⭐⭐ |
| **Operator SDK** | Go/Ansible/Helm | v1 已合并到 Kubebuilder | ⭐⭐⭐ |
| **kofu** | Go | 简化版 Kubebuilder，更轻量 | ⭐⭐⭐ |
| **Metacontroller** | YAML | 用 YAML 定义 Operator，不用写代码 | ⭐⭐ |
| **KUDO** | YAML/Go | 已弃用（2022 年归档） | ❌ |
| **手写 Controller** | Go/Python | 最灵活，但要处理大量底层细节 | ⭐⭐ |

### 7.2 非 Go 方案

如果你不想写 Go，也有一些替代方案：

| 方案 | 语言 | 特点 |
|------|------|------|
| **Ansible Operator** | YAML（Ansible Playbook） | 用 Playbook 实现调谐逻辑，适合运维熟悉的场景 |
| **Helm Operator** | Helm Chart | 用 Helm 实现调谐逻辑，适合已有 Chart 的项目 |
| **Python Operator SDK** | Python | 用 Kopf 框架，Python 开发者友好 |
| **Java Operator SDK** | Java | 基于 Quarkus，Java/Spring 生态友好 |

### 7.3 选型建议

```
你的场景                          推荐方案
──────────────────────────────────────────────
生产级 Operator                   Kubebuilder（Go）
团队会 Ansible                    Ansible Operator
已有 Helm Chart                   Helm Operator
快速原型 / 学习                    Metacontroller
Python 为主                       Python + Kopf
Java 为主                         Java Operator SDK
```

---

## 八、生产环境注意事项

### 8.1 RBAC 权限最小化

Controller 的 RBAC 标记决定了它能操作哪些资源。**只授予必要的权限**：

```go
// ✅ 精确声明：只管理 Deployment 和 Service
//+kubebuilder:rbac:groups=apps,resources=deployments,verbs=get;list;watch;create;update;patch;delete
//+kubebuilder:rbac:groups=core,resources=services,verbs=get;list;watch;create;update;patch;delete

// ❌ 危险：授予集群管理员权限
//+kubebuilder:rbac:groups="*",resources="*",verbs="*"
```

Kubebuilder 会根据这些标记自动生成 Role/ClusterRole YAML。

### 8.2 Leader Election：避免脑裂

如果部署多个 Operator 副本（高可用），必须开启 Leader Election，确保同一时间只有一个实例在执行调谐：

```go
// main.go 中 Manager 的配置
mgr, err := ctrl.NewManager(cfg, ctrl.Options{
	Scheme:                 scheme,
	MetricsBindAddress:     metricsBindAddress,
	Port:                   9443,
	LeaderElection:         true,           // 开启 Leader Election
	LeaderElectionID:       "webapp-operator-lock",  // ConfigMap 名称
	LeaderElectionNamespace: "webapp-operator-system",
})
```

**原理**：多个副本竞争同一个 ConfigMap 的锁，获得锁的成为 Leader 执行 Reconcile，其余副本待命。Leader 挂了自动选举新 Leader。

```
Pod A (Leader) ←── 锁 ──► ConfigMap: webapp-operator-lock
Pod B (Standby)         等待...
Pod C (Standby)         等待...
```

### 8.3 版本兼容性和升级策略

| 策略 | 说明 |
|------|------|
| **API 版本演进** | `v1alpha1` → `v1beta1` → `v1`，遵循 K8s API 约定 |
| **转换 Webhook** | 不同 API 版本之间的自动转换（`ConversionReview`） |
| **存储版本迁移** | CRD 的 `storage: true` 版本变更需要谨慎操作 |
| **向后兼容** | 新版本不能删除旧版本 CRD 的字段，应该用 `omitempty` 标记 |

> ⚠️ CRD 一旦创建就很难删除——所有 CR 实例必须先被清理。在生产环境中，**CRD 的 schema 变更要格外谨慎**。

### 8.4 测试策略

| 测试类型 | 工具 | 说明 |
|---------|------|------|
| **单元测试** | Go testing | 测试调谐逻辑的业务代码 |
| **envtest** | controller-runtime 自带 | 本地启动轻量 API Server，快速测试 |
| **集成测试** | Kind / Minikube | 在真实集群中测试完整的 Operator 生命周期 |
| **端到端测试** | Kubernetes E2E | 最接近生产环境，但运行慢 |

```bash
# envtest 快速测试
make test

# 在 Kind 集群中集成测试
kind create cluster --name test
make install deploy
kubectl apply -f config/samples/
```

### 8.5 常见陷阱

| 陷阱 | 后果 | 解决方案 |
|------|------|---------|
| Reconcile 中更新 Status 后直接 Update | 触发无限 Reconcile 循环 | 用 `r.Status().Update()` 更新 Status |
| 忘记设置 Owner Reference | CR 被删除后资源残留 | 始终调用 `SetControllerReference` |
| Reconcile 不是幂等的 | 重复执行导致副作用 | 每次都先观察状态再操作，而非按步骤执行 |
| RBAC 权限过大 | 安全风险 | 精确声明每个资源的最小权限 |
| 忽略错误处理 | 静默失败，状态不一致 | 每个 API 调用都要检查错误 |
| Finalizer 逻辑报错 | 资源永远删不掉 | Finalizer 清理逻辑要健壮，考虑超时机制 |

---

## 九、总结

回顾本文核心知识：

### 核心概念

| 概念 | 一句话 |
|------|--------|
| **CRD** | 向 K8s 注册自定义资源类型（"语法"） |
| **CR** | CRD 的实例（"数据"） |
| **Controller** | 监听 CR 变化，执行调谐逻辑（"执行引擎"） |
| **Operator** | CRD + Controller 的组合（"完整解决方案"） |
| **Reconciliation Loop** | 观察现状 → 对比期望 → 修复差异（"心跳"） |

### 关键实践

- ✅ 用 **Kubebuilder** 快速搭建 Operator 项目
- ✅ Reconcile 方法必须**幂等**——每次执行结果一样
- ✅ 用 **`r.Status().Update()`** 更新状态，避免无限循环
- ✅ 用 **Owner Reference** 实现级联删除
- ✅ 用 **Finalizer** 处理外部资源清理
- ✅ RBAC 遵循**最小权限原则**
- ✅ 生产环境开启 **Leader Election**

### 学习路径建议

```
第 1 步：理解概念
    └── 读懂本文的 CRD + Controller 机制

第 2 步：动手练习
    └── 用 Kubebuilder 创建 WebApp Operator（本文的代码）

第 3 步：阅读真实 Operator 源码
    └── prometheus-operator（结构清晰，推荐）

第 4 步：开发自己的 Operator
    └── 从团队中找到重复运维的场景

第 5 步：生产化
    └── 加入 Webhook、Status、Finalizer、测试
```

当你第一次用 `kubectl apply -f my-database.yaml` 就自动创建出一个完整的 MySQL 集群时，你会真正理解 Operator 的价值——**不是写 YAML，而是把运维智慧编码成软件**。

---

> **下一篇预告**：我们将学习 K8s 多集群管理——Karmada/Fleet 方案，跨集群应用分发和统一运维。

*本文是「从零开始学 Kubernetes」系列第 35 篇。*

---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

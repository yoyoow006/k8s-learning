# RBAC 权限控制

> 前情回顾：前面四个模块我们讲了 K8s 的核心概念、工作负载资源、存储与配置管理。到目前为止，你可能觉得：K8s 不就是个部署工具吗？确实，但有一个关键问题一直没深入聊——**谁能往集群里部署东西？谁能删 Pod？谁能查看 Secret？** 如果没有权限控制，集群里的每个人都是 root。这篇我们深入聊聊 RBAC，Kubernetes 的权限管理系统。

今天要聊的是 **RBAC（Role-Based Access Control，基于角色的访问控制）**——Kubernetes 安全体系的核心组件，守护集群安全的"门禁系统"。

---

## 为什么要学 RBAC？

想象一下，你有一家公司，所有员工共用一个巨大的办公室，没有门禁卡、没有权限分级、没有审计记录。任何人可以进任何房间，翻任何抽屉，用任何设备。会发生什么？

- 新来的实习生误删了生产服务器的数据库——数据全没了
- 销售人员看到了财务部门的工资单——内部矛盾爆发
- 客服人员修改了核心代码——系统崩溃了
- 发生了安全事故，但没人知道是谁干的——无法追责

没有权限控制的 Kubernetes 集群就是这样一个"混乱办公室"。

### 真实生产环境的痛点

让我们看几个真实的场景：

**场景一：多团队共用集群**

一个 50 人的技术团队，包括前端、后端、测试、运维，共用一个 K8s 集群。没有 RBAC：

- 前端开发小明想查看自己应用的 Pod 日志，结果看到的是整个集群所有 Pod 的日志（包括支付服务的敏感日志）
- 测试团队的小红想重启测试环境的 Deployment，结果误删了生产环境的 Namespace
- 新来的实习生小刚执行 `kubectl delete pods --all`——整个集群的应用全部下线

**场景二：CI/CD 自动化**

Jenkins 需要自动部署应用到集群。没有 RBAC：

- Jenkins 的认证凭证泄露后，攻击者可以用 Jenkins 的身份删除集群中的任何资源
- 没办法限制 Jenkins 只能操作特定 Namespace
- 无法审计哪些操作是 Jenkins 自动执行的，哪些是人为操作

**场景三：合规与审计**

企业合规要求（如等保 2.0、SOC 2）规定：

- 必须记录"谁在什么时候做了什么操作"
- 敏感数据的访问必须有明确的权限控制
- 生产环境的操作权限必须最小化

没有 RBAC，这些要求全部无法满足。

### Kubernetes 的权限挑战

Kubernetes 的 API 非常强大——几乎可以操作集群中的任何东西：

```bash
# 删除整个 Namespace
kubectl delete namespace production

# 读取所有 Secret（包含数据库密码、API Key）
kubectl get secrets --all-namespaces

# 修改集群网络策略
kubectl patch networkpolicy

# 删除所有节点
kubectl delete nodes --all
```

如果没有权限控制，任何能访问 K8s API Server 的人（或者能执行 `kubectl` 的人）都能执行上述操作。这就像把服务器机房的后门钥匙贴在了墙上。

---

# Block 1：RBAC 核心概念

## 1.1 什么是 RBAC？

**RBAC（Role-Based Access Control）** 是一种访问控制机制，核心思想是：

> **将权限分配给角色（Role），再将角色分配给用户/服务/组。**

```text
           ┌──────────────────────────────────────┐
           │         RBAC 授权模型                  │
           └──────────────────────────────────────┘

   用户/服务/组              角色              权限
      User ──────────────▶ Role ──────────────▶ Permissions
      (who)               (template)           (what)
                                                    
   zhangsan ───────────▶ developer ───────────▶ read pods
   lisi    ───────────▶ ops ─────────────────▶ manage all
   ci-bot  ───────────▶ deployer ────────────▶ deploy app
```

RBAC 的好处：

| 好处 | 说明 |
|------|------|
| **简化管理** | 不用给每个用户单独配置权限，按角色批量分配 |
| **易于审计** | 清楚知道哪些角色有什么权限，哪些人属于哪些角色 |
| **最小权限原则** | 精确控制每个角色的权限范围 |
| **职责分离** | 开发、测试、运维各司其职，权限互不干扰 |

### RBAC vs 其他授权模式

Kubernetes 支持多种授权模式，RBAC 是其中最常用的一种：

| 授权模式 | 说明 | 适用场景 |
|---------|------|---------|
| **AlwaysAllow** | 允许所有请求 | 本地开发测试 |
| **AlwaysDeny** | 拒绝所有请求 | 安全审计（几乎不用）|
| **ABAC**（基于属性的访问控制）| 复杂的规则组合 | 复杂场景，但管理困难 |
| **RBAC**（基于角色）| 按角色分配权限 | **大多数场景的推荐选择** |
| **Webhook** | 调用外部服务做授权 | 需要外部系统集成 |

> 💡 从 Kubernetes 1.6 开始，RBAC 成为默认启用的授权模式。从 1.8 开始，RBAC 稳定版成为推荐的授权方式。如果你用的是大多数云厂商托管 K8s（EKS、GKE、AKS、ACK），RBAC 通常是默认开启的。

## 1.2 RBAC 在 Kubernetes 中的位置

Kubernetes 的访问控制分为三个步骤：

```text
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│              │    │              │    │              │
│  1. 认证     │───▶│  2. 授权     │───▶│  3. 准入控制  │
│              │    │              │    │              │
└──────────────┘    └──────────────┘    └──────────────┘
      │                   │                   │
      ▼                   ▼                   ▼
 "你是谁？"        "你能干什么？"       "还有哪些限制？"
 
 证书/Token          RBAC               ResourceQuota
 OIDC/LDAP                              PodSecurityPolicy
                                        ValidatingWebhook
```

**步骤 1：认证（Authentication）**

回答"你是谁"的问题。验证用户身份：

- **客户端证书**：`kubectl --client-certificate=cert.pem`
- **Bearer Token**：ServiceAccount Token
- **外部认证**：OIDC（如 Google、Azure AD）、LDAP、Webhook

**步骤 2：授权（Authorization）**

回答"你能干什么"的问题。这就是 **RBAC** 的工作：

- 检查用户是否有权限执行某个操作
- 操作包括：get、list、watch、create、update、delete、exec 等
- 资源包括：pods、deployments、services、secrets、configmaps 等

**步骤 3：准入控制（Admission Control）**

回答"还有哪些额外限制"的问题：

- **ResourceQuota**：限制资源使用量
- **PodSecurityPolicy**：限制 Pod 的安全配置
- **ValidatingWebhook**：自定义校验逻辑

> 💡 RBAC 只负责授权，不负责认证。用户的身份管理由外部系统提供（证书、OIDC、LDAP 等），RBAC 只负责"用户通过认证后，能做什么"。

## 1.3 RBAC 的设计哲学

Kubernetes 的 RBAC 设计遵循三个核心原则：

### 原则一：默认拒绝（Default Deny）

如果没有明确授予某个权限，则默认拒绝该操作。

```text
没有 RBAC 配置时：
任何用户（除了集群管理员）对任何资源没有任何权限

这是安全的默认行为
```

### 原则二：最小权限原则（Least Privilege）

只授予完成任务所需的最小权限集合。

| ❌ 错误做法 | ✅ 正确做法 |
|-----------|-----------|
| 给开发者 `cluster-admin` | 给开发者 `view` 或 `edit` |
| 给 CI/CD 全集群权限 | 给 CI/CD 单 Namespace 权限 |
| 给 Pod 所有 Secret 权限 | 给 Pod 只读需要的 ConfigMap |

### 原则三：权限继承与组合

RBAC 权限可以叠加：

```text
用户 zhangsan 同时绑定了两个 Role：

Role A：可以读取 pods
Role B：可以读取 deployments

结果：zhangsan 可以同时读取 pods 和 deployments
```

---

# Block 2：RBAC 四大核心资源

Kubernetes 的 RBAC 设计非常简洁，只有四个核心资源：

| 资源 | 作用 | 作用范围 | 示例场景 |
|------|------|---------|---------|
| **Role** | 定义权限规则（能干什么）| 单个命名空间 | 开发环境读取 Pod 权限 |
| **ClusterRole** | 定义权限规则（能干什么）| 集群级别 | 查看所有节点状态 |
| **RoleBinding** | 绑定关系（权限给谁）| 单个命名空间 | 给开发团队分配 Role |
| **ClusterRoleBinding** | 绑定关系（权限给谁）| 集群级别 | 给运维分配集群管理员权限 |

用一句话概括：

```text
Role/ClusterRole      = 权限规则（允许做什么）
RoleBinding/ClusterRoleBinding = 绑定关系（权限给谁）
```

它们的关系可以用下图表示：

```text
┌─────────────────────────────────────────────────────────────┐
│                    RBAC 授权链                                │
└─────────────────────────────────────────────────────────────┘

   命名空间级别：
   ┌──────────┐      ┌──────────┐      ┌──────────┐
   │  Role    │─────▶│RoleBind  │─────▶│  User    │
   │ (权限)   │      │  (绑定)  │      │ (用户)   │
   │  ns:dev  │      │  ns:dev  │      │zhangsan  │
   └──────────┘      └──────────┘      └──────────┘

   集群级别：
   ┌──────────┐      ┌──────────┐      ┌──────────┐
   │ClusterR  │─────▶│ClusterRB│─────▶│  Group   │
   │  (权限)  │      │  (绑定)  │      │ (用户组) │
   │  cluster │      │  cluster │      │  ops-team│
   └──────────┘      └──────────┘      └──────────┘

   特殊组合（集群级权限 + 命名空间级绑定）：
   ┌──────────┐      ┌──────────┐      ┌──────────┐
   │ClusterR  │─────▶│RoleBind  │─────▶│ServiceAcc│
   │  (权限)  │      │  (绑定)  │      │  (服务)   │
   │  cluster │      │  ns:prod │      │  ci-bot  │
   └──────────┘      └──────────┘      └──────────┘
```

**命名空间级别**的权限链：`Role` → `RoleBinding` → 用户，权限只在指定 namespace 生效。

**集群级别**的权限链：`ClusterRole` → `ClusterRoleBinding` → 用户，权限在所有 namespace 生效。

**特殊组合**：`ClusterRole` + `RoleBinding`，意思是"用一个集群级的权限模板，但只在某个 namespace 生效"。这个后面详细讲。

---

## 2.1 Role：命名空间级别的权限

Role 用于定义在**特定命名空间**内的权限规则。

### Role 的 YAML 结构

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: development    # Role 必须指定 namespace
rules:                     # 权限规则列表
- apiGroups: [""]          # API 组，"" 代表核心 API 组
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list"]
```

### rules 字段详解

每个 Role 可以包含多个规则（rules），每个规则包含：

| 字段 | 说明 | 示例 |
|------|------|------|
| `apiGroups` | 资源所属的 API 组 | `[""]`、`["apps"]`、`["batch"]` |
| `resources` | 能操作的资源列表 | `["pods"]`、`["deployments"]` |
| `verbs` | 允许的操作列表 | `["get", "list"]` |
| `resourceNames`（可选）| 限制特定资源名称 | `["pod-1", "pod-2"]` |

### apiGroups：资源属于哪个 API 组

Kubernetes 的 API 按组（Group）划分，不同资源可能在不同组：

| apiGroups | 包含的资源 | 说明 |
|-----------|----------|------|
| `""`（空字符串）| pods, services, configmaps, secrets, persistentvolumes, persistentvolumeclaims | **核心 API 组**，最常见的 |
| `"apps"` | deployments, statefulsets, daemonsets, replicasets | 应用工作负载 |
| `"batch"` | jobs, cronjobs | 批处理任务 |
| `"autoscaling"` | horizontalpodautoscalers, verticalpodautoscalers | 自动伸缩 |
| `"networking.k8s.io"` | ingresses, networkpolicies, ingressclasses | 网络相关 |
| `"rbac.authorization.k8s.io"` | roles, rolebindings, clusterroles, clusterrolebindings | RBAC 自己 |
| `"storage.k8s.io"` | storageclasses, volumeattachments | 存储 |
| `"certificates.k8s.io"` | certificatesigningrequests | 证书管理 |
| `"scheduling.k8s.io"` | priorityclasses | 调度 |
| `"policy"` | poddisruptionbudgets, podsecuritypolicies | 策略 |

> 💡 **容易踩的坑**：`pods/log` 这个资源在 `""` 组里，但很多人以为它在别的组。`pods/log` 是**子资源（subresource）**，表示"访问 Pod 的日志"，它的完整路径是 `/api/v1/namespaces/{namespace}/pods/{name}/log`。写的时候用 `pods/log`，而不是单独写 `logs`。

### resources：能操作什么资源

写资源名的**复数形式**：`pods`（不是 `pod`），`deployments`（不是 `deployment`）。

常见资源示例：

```yaml
resources: ["pods"]                           # Pod
resources: ["pods", "pods/log", "pods/status"]# Pod 及其子资源
resources: ["deployments"]                    # Deployment
resources: ["services"]                       # Service
resources: ["configmaps"]                     # ConfigMap
resources: ["secrets"]                        # Secret
resources: ["persistentvolumeclaims"]        # PVC
resources: ["namespaces"]                     # Namespace（仅 ClusterRole）
resources: ["nodes"]                          # Node（仅 ClusterRole）
```

### verbs：能执行什么操作

| verb | HTTP 方法 | 说明 | 示例 |
|------|----------|------|------|
| `get` | GET | 获取单个资源 | `kubectl get pod my-pod` |
| `list` | GET | 列出资源 | `kubectl get pods` |
| `watch` | GET | 监听资源变化 | Dashboard 实时监控 |
| `create` | POST | 创建资源 | `kubectl create -f pod.yaml` |
| `update` | PUT | 更新整个资源 | `kubectl replace -f pod.yaml` |
| `patch` | PATCH | 部分更新资源 | `kubectl patch deployment ...` |
| `delete` | DELETE | 删除单个资源 | `kubectl delete pod my-pod` |
| `deletecollection` | DELETE | 批量删除 | `kubectl delete pods --all` |
| `exec` | POST | 进入容器执行命令 | `kubectl exec -it my-pod -- bash` |
| `logs` | GET | 查看容器日志 | `kubectl logs my-pod` |
| `portforward` | POST | 端口转发 | `kubectl port-forward pod/my-pod 8080:80` |
| `proxy` | GET/POST | 代理请求 | `kubectl proxy` |

> 💡 `list` 和 `watch` 经常一起使用，`list` 获取当前列表，`watch` 持续监听变化。Dashboard、监控工具、日志聚合系统都需要这两个权限来实时显示集群状态。

### resourceNames：限制特定资源名称

可以限制权限只对特定名称的资源生效：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: specific-pod-reader
  namespace: development
rules:
- apiGroups: [""]
  resources: ["pods"]
  resourceNames: ["pod-1", "pod-2"]  # 只能操作这两个 Pod
  verbs: ["get", "delete"]
```

这样用户只能 `get` 或 `delete` 名为 `pod-1` 和 `pod-2` 的 Pod，对其他 Pod 无权限。

### Role 完整示例

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: developer-role
  namespace: development
  annotations:
    description: "开发团队在 development namespace 的权限"
rules:
# 读取 Pod 和日志
- apiGroups: [""]
  resources: ["pods", "pods/log", "pods/status"]
  verbs: ["get", "list", "watch"]

# 读写 Deployment
- apiGroups: ["apps"]
  resources: ["deployments", "replicasets"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]

# 读取 Service
- apiGroups: [""]
  resources: ["services", "endpoints"]
  verbs: ["get", "list", "watch"]

# 读取 ConfigMap
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]

# 完全禁止访问 Secret
# （不添加任何关于 secrets 的规则，默认拒绝）
```

---

## 2.2 ClusterRole：集群级别的权限

ClusterRole 用于定义**集群级别**的权限，有两种用途：

1. **管理集群级资源**：nodes、namespaces、persistentvolumes、storageclasses
2. **作为权限模板**：配合 RoleBinding 在特定 namespace 使用

### ClusterRole 的 YAML 结构

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: node-viewer
  # 没有 namespace —— 这是集群级别的
rules:
- apiGroups: [""]
  resources: ["nodes"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["storage.k8s.io"]
  resources: ["storageclasses"]
  verbs: ["get", "list"]
```

### ClusterRole vs Role 的区别

| 维度 | Role | ClusterRole |
|------|------|-------------|
| **作用范围** | 单个命名空间 | 集群级别 |
| **metadata** | 必须有 `namespace` | 没有 `namespace` |
| **可管理资源** | 命名空间级资源（pods, deployments 等）| 命名空间级资源 + 集群级资源（nodes, pv 等）|
| **非资源 URL** | ❌ 不支持 | ✅ 支持 |
| **绑定方式** | 只能通过 RoleBinding | 可通过 ClusterRoleBinding 或 RoleBinding |

### ClusterRole 能管理的集群级资源

| 资源类型 | apiGroups | 说明 |
|---------|-----------|------|
| **nodes** | `""` | 集群节点 |
| **namespaces** | `""` | 命名空间 |
| **persistentvolumes** | `""` | 持久化卷 |
| **storageclasses** | `"storage.k8s.io"` | 存储类 |
| **certificatesigningrequests** | `"certificates.k8s.io"` | 证书签名请求 |
| **mutatingwebhookconfigurations** | `"admissionregistration.k8s.io"` | 变更 Webhook |
| **validatingwebhookconfigurations** | `"admissionregistration.k8s.io"` | 校验 Webhook |
| **customresourcedefinitions** | `"apiextensions.k8s.io"` | CRD |

### 非资源端点（Non-Resource URLs）

ClusterRole 还可以授权访问**非资源的 API 路径**：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: metrics-reader
rules:
# 非资源 URL
- nonResourceURLs: ["/metrics", "/metrics/*"]
  verbs: ["get"]
```

常见的非资源端点：

| 端点 | 说明 |
|------|------|
| `/healthz` | 健康检查 |
| `/healthz/*` | 各组件健康检查 |
| `/metrics` | 指标数据 |
| `/api` | API 列表 |
| `/apis` | API 组列表 |
| `/version` | 版本信息 |

> 💡 注意：只有 ClusterRole 支持非资源端点，Role 不支持。

### Kubernetes 内置的 ClusterRole

Kubernetes 预创建了一些常用的 ClusterRole：

```bash
kubectl get clusterroles
```

你会看到：

| ClusterRole | 权限 | 适用 |
|------------|------|------|
| `cluster-admin` | **全部权限**（包括非资源端点）| 集群超级管理员 |
| `admin` | 所有权限（除了 ResourceQuota、Namespace 本身）| namespace 管理员 |
| `edit` | namespace 内读写（除了 Role/RoleBinding/Secret/PodDisruptionBudget）| 开发者 |
| `view` | namespace 内只读 | 只读查看 |
| `system:basic-user` | 基本权限（能读取自己的信息）| 普通用户 |
| `system:authenticated` | 已认证用户的默认权限 | 所有已认证用户 |
| `system:unauthenticated` | 未认证用户的默认权限 | 匿名用户 |

**cluster-admin** 是最强大的角色，拥有所有权限：

```yaml
# cluster-admin 的简化版定义
rules:
- apiGroups: ["*"]
  resources: ["*"]
  verbs: ["*"]
- nonResourceURLs: ["*"]
  verbs: ["*"]
```

> ⚠️ **cluster-admin 慎用**：全权限等于没有权限控制。生产环境应该严格限制拥有 cluster-admin 的人数（通常不超过 3-5 人）。

### ClusterRole 完整示例

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: cluster-readonly
  annotations:
    description: "集群只读权限，可查看所有命名空间和节点"
rules:
# 读取所有命名空间的资源
- apiGroups: [""]
  resources: ["pods", "pods/log", "services", "configmaps", "persistentvolumeclaims", "events"]
  verbs: ["get", "list", "watch"]

# 读取应用资源
- apiGroups: ["apps"]
  resources: ["deployments", "statefulsets", "daemonsets", "replicasets"]
  verbs: ["get", "list", "watch"]

# 读取 Ingress
- apiGroups: ["networking.k8s.io"]
  resources: ["ingresses"]
  verbs: ["get", "list", "watch"]

# 读取节点（集群级资源）
- apiGroups: [""]
  resources: ["nodes"]
  verbs: ["get", "list", "watch"]

# 读取 Namespace
- apiGroups: [""]
  resources: ["namespaces"]
  verbs: ["get", "list"]

# 读取存储类（集群级资源）
- apiGroups: ["storage.k8s.io"]
  resources: ["storageclasses"]
  verbs: ["get", "list"]

# 访问 /metrics 端点
- nonResourceURLs: ["/metrics"]
  verbs: ["get"]
```

---

## 2.3 RoleBinding：把权限给到具体的人

Role 负责定义"能干什么"，RoleBinding 负责定义"给谁"。

### RoleBinding 的 YAML 结构

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: read-pods
  namespace: development
subjects:                     # 权限给谁
- kind: User
  name: zhangsan              # 用户 zhangsan
  apiGroup: rbac.authorization.k8s.io
- kind: Group
  name: developers             # 开发者组
  apiGroup: rbac.authorization.k8s.io
- kind: ServiceAccount
  name: ci-bot                 # ServiceAccount
  namespace: development
roleRef:                       # 引用哪个 Role
  kind: Role
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

### subjects：权限给谁

`subjects` 字段支持三种类型：

#### 类型一：User（用户）

外部用户，由认证系统管理（Kubernetes 不存储用户信息）：

```yaml
subjects:
- kind: User
  name: "zhangsan@example.com"    # 用户标识（通常是 email）
  apiGroup: rbac.authorization.k8s.io
- kind: User
  name: "CN=zhangsan,O=devteam"   # 证书 DN（Distinguished Name）
  apiGroup: rbac.authorization.k8s.io
```

#### 类型二：Group（用户组）

用户的逻辑分组：

```yaml
subjects:
- kind: Group
  name: developers                # 自定义组
  apiGroup: rbac.authorization.k8s.io
- kind: Group
  name: system:authenticated     # K8s 内置组：所有已认证用户
  apiGroup: rbac.authorization.k8s.io
- kind: Group
  name: system:masters            # K8s 内置组：自动获得 cluster-admin
  apiGroup: rbac.authorization.k8s.io
```

Kubernetes 有几个内置的组：

| Group | 说明 | 权限 |
|-------|------|------|
| `system:authenticated` | 所有已认证用户 | 由 system:authenticated ClusterRole 定义 |
| `system:unauthenticated` | 未认证用户 | 由 system:unauthenticated ClusterRole 定义 |
| `system:masters` | 超级管理员组 | 自动获得 cluster-admin 权限 |

#### 类型三：ServiceAccount（服务账户）

Pod 使用的内置身份标识：

```yaml
subjects:
- kind: ServiceAccount
  name: ci-bot                    # ServiceAccount 名称
  namespace: development          # ServiceAccount 所在的 namespace
```

> ⚠️ **K8s 本身不管理用户账户**。User 和 Group 来自外部认证（证书、OIDC、LDAP、Webhook 等）。K8s 原生只管理 ServiceAccount。当你看到 `User` 类型的 subject，这个用户的认证信息一定来自外部系统。

### roleRef：引用哪个 Role

`roleRef` 字段指定要绑定的 Role 或 ClusterRole：

```yaml
roleRef:
  kind: Role                      # 可以是 Role 或 ClusterRole
  name: pod-reader                # Role 的名称
  apiGroup: rbac.authorization.k8s.io
```

**重要**：`roleRef` 是**不可变的**（immutable）。一旦创建，不能修改：

```yaml
# ❌ 错误：修改 roleRef 后 apply，不会生效
kind: RoleBinding
roleRef:
  kind: Role
  name: new-role-name    # 改了这个，K8s 会忽略
```

想换绑的 Role？删掉 RoleBinding 重建：

```bash
kubectl delete rolebinding read-pods
kubectl apply -f rolebinding.yaml
```

这是 Kubernetes 故意设计的，防止权限被偷偷篡改。

### RoleBinding 完整示例

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: developer-binding
  namespace: development
  annotations:
    description: "给开发团队分配 development namespace 的权限"
subjects:
# 单个用户
- kind: User
  name: zhangsan@example.com
  apiGroup: rbac.authorization.k8s.io

# 用户组
- kind: Group
  name: developers
  apiGroup: rbac.authorization.k8s.io

# ServiceAccount
- kind: ServiceAccount
  name: app-reader
  namespace: development

roleRef:
  kind: Role
  name: developer-role
  apiGroup: rbac.authorization.k8s.io
```

---

## 2.4 ClusterRoleBinding：集群级别的绑定

ClusterRoleBinding 格式与 RoleBinding 几乎相同，但：

1. 没有 `namespace` 字段
2. `roleRef` 引用 ClusterRole
3. 权限在**整个集群**的所有命名空间生效

### ClusterRoleBinding 的 YAML 结构

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: admin-binding
subjects:
- kind: User
  name: admin@example.com
  apiGroup: rbac.authorization.k8s.io
- kind: Group
  name: ops-team
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: cluster-admin          # K8s 内置的超级管理员角色
  apiGroup: rbac.authorization.k8s.io
```

### ClusterRoleBinding 的威力

创建一个 ClusterRoleBinding 给 `cluster-admin`，相当于把整个集群的控制权交出去了：

```yaml
# 这会让 ops-team 获得集群的完全控制权
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: ops-admin
subjects:
- kind: Group
  name: ops-team
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: cluster-admin
  apiGroup: rbac.authorization.k8s.io
```

`ops-team` 中的用户现在可以：
- 删除任何 Namespace
- 修改任何资源
- 读取所有 Secret
- 删除所有节点
- 创建/删除 RBAC 规则（包括移除自己的权限）

> ⚠️ **ClusterRoleBinding 的风险极高**。在创建 ClusterRoleBinding 之前，务必确认：
> 1. subjects 是正确的
> 2. roleRef 引用的 ClusterRole 是预期的
> 3. 这个绑定是必要的

### 何时使用 ClusterRoleBinding？

| 场景 | 推荐方案 |
|------|---------|
| 需要管理集群级资源（nodes、pv 等）| ClusterRoleBinding |
| 需要在多个 namespace 有相同权限 | ClusterRoleBinding 或多个 RoleBinding |
| 只在特定 namespace 操作 | RoleBinding（不要用 ClusterRoleBinding） |
| 给运维/平台团队 | ClusterRoleBinding（但限制权限，别都给 cluster-admin） |

---

## 2.5 特殊组合：ClusterRole + RoleBinding

这是一个容易让人困惑但非常实用的组合。

### 它是什么？

**用集群级的 ClusterRole 作为权限模板，但通过 RoleBinding 只在特定 namespace 生效。**

```yaml
# RoleBinding 引用 ClusterRole（注意 kind 是 ClusterRole）
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: use-clusterrole-in-dev
  namespace: development
subjects:
- kind: User
  name: zhangsan@example.com
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole             # 引用 ClusterRole
  name: secret-reader           # 但只在 development namespace 生效
  apiGroup: rbac.authorization.k8s.io
```

### 为什么需要这个组合？

假设你有 10 个 Namespace，需要给开发团队"读取 ConfigMap 和 Secret"的权限：

**不用这个组合**：需要创建 10 个 Role（每个 Namespace 一个）+ 10 个 RoleBinding

**用这个组合**：创建 1 个 ClusterRole（权限模板）+ 10 个 RoleBinding

```yaml
# 1. 创建集群级的权限模板
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: config-secret-reader
rules:
- apiGroups: [""]
  resources: ["configmaps", "secrets"]
  verbs: ["get", "list"]

---
# 2. 在每个 namespace 绑定（只需要 RoleBinding）
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: dev-config-reader
  namespace: dev
subjects:
- kind: Group
  name: developers
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: config-secret-reader
  apiGroup: rbac.authorization.k8s.io

---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: staging-config-reader
  namespace: staging
subjects:
- kind: Group
  name: developers
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: config-secret-reader
  apiGroup: rbac.authorization.k8s.io
```

### 三种绑定模式对比

| 绑定模式 | 权限来源 | 作用范围 | 适用场景 |
|---------|---------|---------|---------|
| Role → RoleBinding | Role | 单个 namespace | 需要为每个 namespace 定制权限 |
| ClusterRole → ClusterRoleBinding | ClusterRole | 整个集群 | 管理集群级资源 |
| **ClusterRole → RoleBinding** | ClusterRole | 单个 namespace | 复用权限模板，多 namespace 同构权限 |

> 💡 **推荐实践**：对于需要在多个 namespace 应用相同权限的场景，创建一个 ClusterRole 作为模板，然后在每个 namespace 用 RoleBinding 绑定。这样可以减少重复，便于维护。

---

# Block 3：ServiceAccount + RBAC 实战

上面提到 Kubernetes 不管理 User，那日常开发中最常用的是什么？

答案是：**ServiceAccount**——Pod 在集群中的身份标识。

## 3.1 ServiceAccount 是什么？

ServiceAccount（简称 SA）是 Kubernetes 中为**Pod 提供身份标识**的 API 对象。

### ServiceAccount 的特征

| 特征 | 说明 |
|------|------|
| **命名空间级别** | 每个 namespace 有独立的 SA |
| **自动创建** | namespace 创建时自动生成 `default` SA |
| **Token 挂载** | Pod 启动时自动将 SA Token 挂载到容器 |
| **RBAC 绑定** | 可以绑定 Role/ClusterRole 授予权限 |
| **API 访问** | Pod 内的应用可以用 Token 访问 K8s API |

### 默认的 ServiceAccount

每个 namespace 创建时会自动生成一个名为 `default` 的 ServiceAccount：

```bash
kubectl get sa -n default
# NAME      SECRETS   AGE
# default   1         10d
```

不显式指定时，Pod 使用这个 default 账户：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
spec:
  serviceAccountName: default   # 默认值，可以省略
  containers:
  - name: app
    image: nginx
```

> ⚠️ **注意**：default ServiceAccount 的权限**非常有限**——它几乎不能做任何有意义的操作。这是安全的默认行为。

### 查看 ServiceAccount 的详情

```bash
kubectl get sa default -n default -o yaml
```

你会看到：

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: default
  namespace: default
secrets:
- name: default-token-xxxxx
```

这个 `default-token-xxxxx` Secret 包含了 SA 的认证 Token。

### ServiceAccount Token 的挂载

使用 `default` SA 的 Pod，Token 会被自动挂载到容器：

```bash
kubectl exec my-app -- ls /var/run/secrets/kubernetes.io/serviceaccount/
# ca.crt       token
```

- `ca.crt`：集群 CA 证书
- `token`：SA 的认证 Token
- `namespace`（某些版本）：当前 namespace 名称

应用可以用这些凭证访问 K8s API：

```bash
# 在 Pod 内执行
TOKEN=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token)
curl -k -H "Authorization: Bearer $TOKEN" \
  https://kubernetes.default.svc/api/v1/namespaces/default/pods
```

## 3.2 创建自定义 ServiceAccount

虽然 `default` SA 最方便，但权限太小。实战中通常会为应用创建专用的 SA。

### 创建 ServiceAccount

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: config-reader
  namespace: development
  annotations:
    description: "用于读取 ConfigMap 的 ServiceAccount"
```

或者用命令行：

```bash
kubectl create sa config-reader -n development
```

### Pod 使用自定义 ServiceAccount

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
  namespace: development
spec:
  serviceAccountName: config-reader    # 指定 ServiceAccount
  containers:
  - name: app
    image: my-app:latest
```

## 3.3 实战：给 Pod 授予 ConfigMap 读写权限

让我们通过一个完整的实战来理解 SA + RBAC 的配合。

### 场景描述

一个应用需要读取自己 namespace 下的 ConfigMap 来加载配置，但不能操作其他资源。

### 第一步：创建 ServiceAccount

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: config-reader
  namespace: development
```

应用：

```bash
kubectl apply -f sa.yaml
```

### 第二步：创建 Role

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: configmap-reader
  namespace: development
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]
```

应用：

```bash
kubectl apply -f role.yaml
```

### 第三步：创建 RoleBinding

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: bind-config-reader
  namespace: development
subjects:
- kind: ServiceAccount
  name: config-reader
  namespace: development
roleRef:
  kind: Role
  name: configmap-reader
  apiGroup: rbac.authorization.k8s.io
```

应用：

```bash
kubectl apply -f binding.yaml
```

### 第四步：Pod 使用这个 ServiceAccount

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
  namespace: development
spec:
  serviceAccountName: config-reader    # 指定 ServiceAccount
  containers:
  - name: app
    image: my-app:latest
    env:
    - name: KUBERNETES_NAMESPACE
      valueFrom:
        fieldRef:
          fieldPath: metadata.namespace
```

### 验证权限

```bash
# 检查 ServiceAccount 能否读取 configmaps
kubectl auth can-i get configmaps \
  --as=system:serviceaccount:development:config-reader \
  -n development

# 输出：yes

# 检查 ServiceAccount 能否删除 pods（应该不行）
kubectl auth can-i delete pods \
  --as=system:serviceaccount:development:config-reader \
  -n development

# 输出：no

# 列出某个 ServiceAccount 的所有权限
kubectl auth can-i --list \
  --as=system:serviceaccount:development:config-reader \
  -n development
```

> 💡 `--as=system:serviceaccount:<namespace>:<name>` 是模拟 ServiceAccount 身份的固定格式。

### 完整的 YAML（一次性部署）

实际使用时，通常会把所有资源放在一个 YAML 文件中：

```yaml
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: config-reader
  namespace: development
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: configmap-reader
  namespace: development
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: bind-config-reader
  namespace: development
subjects:
- kind: ServiceAccount
  name: config-reader
  namespace: development
roleRef:
  kind: Role
  name: configmap-reader
  apiGroup: rbac.authorization.k8s.io
---
apiVersion: v1
kind: Pod
metadata:
  name: my-app
  namespace: development
spec:
  serviceAccountName: config-reader
  containers:
  - name: app
    image: my-app:latest
```

## 3.4 实用命令：kubectl auth can-i

`kubectl auth can-i` 是验证权限的利器，写完 RBAC 规则后务必用它验证。

### 基本用法

```bash
# 检查当前用户能否列出 development 的 pods
kubectl auth can-i list pods -n development

# 检查当前用户能否删除 nodes
kubectl auth can-i delete nodes

# 检查当前用户能否访问 /metrics
kubectl auth can-i get /metrics
```

### 模拟其他用户

```bash
# 模拟某个用户
kubectl auth can-i delete pods \
  --as=zhangsan@example.com \
  -n development

# 模拟某个 ServiceAccount
kubectl auth can-i get secrets \
  --as=system:serviceaccount:development:config-reader \
  -n development

# 模拟某个组
kubectl auth can-i create deployments \
  --as-group=developers \
  -n development
```

### 列出所有权限

```bash
# 列出当前用户的所有权限
kubectl auth can-i --list

# 列出某个 ServiceAccount 的所有权限
kubectl auth can-i --list \
  --as=system:serviceaccount:development:config-reader \
  -n development
```

输出示例：

```
Resources                                     Non-Resource URLs
---------                                     -----------------
pods/log                                      []
pods/exec                                     []
pods/portforward                              []
pods/proxy                                    []
pods                                         [*]
configmaps                                   [*]
```

### 实用场景

**场景一：排查权限问题**

用户反映"我看不到 Pod 日志"，排查：

```bash
kubectl auth can-i get pods -n production
# no → 没权限，需要加 Role

kubectl auth can-i pods/log -n production
# no → 有 pods 的 get 权限，但没有 pods/log 权限
# 需要在 Role 中添加 pods/log 资源
```

**场景二：验证 RBAC 规则是否正确**

刚创建了一个 Role，想确认效果：

```bash
# 模拟目标用户
kubectl auth can-i get deployments \
  --as=developer@example.com \
  -n development

# yes → 权限配置正确
```

## 3.5 kubectl auth reconcile：增量更新 RBAC

RBAC 规则的一个痛点：`kubectl apply` 会**全量覆盖**现有规则。

假设你有个 Role：

```yaml
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get"]
```

用 `kubectl apply` 更新：

```yaml
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get"]
```

结果：原有的 `pods` 权限会被**删除**，只保留 `configmaps` 权限。

### 解决方案：kubectl auth reconcile

`kubectl auth reconcile` 命令可以**增量更新** RBAC 规则，只添加缺失的权限，不影响已有的：

```bash
# 合并 RBAC 规则
kubectl auth reconcile -f new-rules.yaml
```

### 实战示例

初始 Role（roles.yaml）：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: developer
  namespace: development
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
```

应用：

```bash
kubectl apply -f roles.yaml
```

新增规则（new-rules.yaml）：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: developer
  namespace: development
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get"]
```

用 `kubectl apply` 会覆盖，用 `kubectl auth reconcile` 会合并：

```bash
kubectl auth reconcile -f new-rules.yaml
```

最终 Role 有**两个**规则：

```yaml
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get"]
```

> 💡 **注意**：`kubectl auth reconcile` 只能添加规则，不能删除。如果需要删除权限，还是得用 `kubectl apply` 全量覆盖。

---

# Block 4：典型实战场景

## 场景 1：开发团队只读权限

### 需求

开发团队需要：
- 查看 Pod 状态和日志
- 查看 Deployment 状态
- 查看 Service 端点
- 查看 ConfigMap 配置

但不能：
- 创建/删除/修改任何资源
- 查看 Secret（敏感数据）

### 实现方案

```yaml
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: developer-readonly
  namespace: development
  annotations:
    description: "开发团队在 development namespace 的只读权限"
rules:
# 读取 Pod 和日志
- apiGroups: [""]
  resources: ["pods", "pods/log", "pods/status"]
  verbs: ["get", "list", "watch"]

# 读取 Service
- apiGroups: [""]
  resources: ["services", "endpoints"]
  verbs: ["get", "list", "watch"]

# 读取 ConfigMap
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]

# 读取应用资源
- apiGroups: ["apps"]
  resources: ["deployments", "statefulsets", "daemonsets", "replicasets"]
  verbs: ["get", "list", "watch"]

# 读取 Ingress
- apiGroups: ["networking.k8s.io"]
  resources: ["ingresses"]
  verbs: ["get", "list", "watch"]

# 读取 Event
- apiGroups: [""]
  resources: ["events"]
  verbs: ["get", "list", "watch"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: bind-developer-readonly
  namespace: development
subjects:
- kind: Group
  name: developers
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: Role
  name: developer-readonly
  apiGroup: rbac.authorization.k8s.io
```

### 验证

```bash
# 检查开发团队成员能否列出 pods
kubectl auth can-i list pods -n development \
  --as=developer-zhangsan@example.com
# yes

# 检查能否删除 pods（应该不行）
kubectl auth can-i delete pods -n development \
  --as=developer-zhangsan@example.com
# no

# 检查能否读取 secrets（应该不行）
kubectl auth can-i get secrets -n development \
  --as=developer-zhangsan@example.com
# no
```

### 改进：使用内置 ClusterRole

Kubernetes 内置的 `view` ClusterRole 已经提供了只读权限，可以直接用：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: bind-developer-view
  namespace: development
subjects:
- kind: Group
  name: developers
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: view
  apiGroup: rbac.authorization.k8s.io
```

> 💡 如果内置 ClusterRole 满足需求，优先使用内置的，减少维护成本。

---

## 场景 2：CI/CD 自动部署权限

### 需求

CI/CD 流水线（Jenkins/GitLab CI/GitHub Actions）需要：
- 创建和更新 Deployment
- 查看 Pod 状态和日志（用于验证部署）
- 读取 ConfigMap（配置信息）
- 读取特定的镜像拉取 Secret

但不能：
- 操作 Secret（除了特定的 image-pull-secret）
- 删除 Namespace
- 修改 Role/RoleBinding
- 操作其他 namespace 的资源

### 实现方案

```yaml
---
# 第一步：创建 ServiceAccount
apiVersion: v1
kind: ServiceAccount
metadata:
  name: ci-deployer
  namespace: production
  annotations:
    description: "CI/CD 流水线使用的 ServiceAccount"

---
# 第二步：创建 Role
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: deployer
  namespace: production
  annotations:
    description: "CI/CD 流水线部署权限"
rules:
# 管理 Deployment 和 ReplicaSet
- apiGroups: ["apps"]
  resources: ["deployments", "replicasets"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]

# 查看 Pod 状态和日志（用于验证部署结果）
- apiGroups: [""]
  resources: ["pods", "pods/log", "pods/status"]
  verbs: ["get", "list", "watch"]

# 读取 ConfigMap（配置信息）
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list"]

# 读取特定的 Secret（镜像拉取凭证）
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["registry-credentials", "image-pull-secret"]
  verbs: ["get"]

# 查看 Event（用于排查部署问题）
- apiGroups: [""]
  resources: ["events"]
  verbs: ["get", "list", "watch"]

---
# 第三步：创建 RoleBinding
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: bind-ci-deployer
  namespace: production
subjects:
- kind: ServiceAccount
  name: ci-deployer
  namespace: production
roleRef:
  kind: Role
  name: deployer
  apiGroup: rbac.authorization.k8s.io
```

### 关键点说明

1. **精确的 Secret 权限**：使用 `resourceNames` 限制只能访问特定的 Secret，不能遍历所有 Secret

2. **完整的 Deployment 生命周期**：包括 `delete` 权限，支持回滚

3. **Pod 日志查看**：`pods/log` 用于验证部署是否成功

### 在 CI/CD 中使用

```bash
# 获取 ServiceAccount Token
SA_SECRET=$(kubectl get sa ci-deployer -n production -o jsonpath='{.secrets[0].name}')
TOKEN=$(kubectl get secret $SA_SECRET -n production -o jsonpath='{.data.token}' | base64 -d)

# 用 Token 认证
kubectl --token=$TOKEN apply -f deployment.yaml -n production

# 验证部署
kubectl --token=$TOKEN get pods -n production
kubectl --token=$TOKEN logs -n production deployment/my-app
```

### 最佳实践

1. **定期轮换 Secret**：ServiceAccount 的 Token 是长期有效的，建议定期轮换

2. **Token 额外保护**：可以将 Token 存储在 Vault 等密钥管理系统中，CI/CD 运行时动态获取

3. **审计日志**：开启 Audit Logging，记录 CI/CD 的所有操作

---

## 场景 3：命名空间管理员权限

### 需求

某个团队的 Team Lead 需要：
- 完全管理自己 namespace 的所有资源
- 不能查看/修改其他 namespace
- 不能修改集群级资源（nodes、pv 等）

### 实现方案

使用内置的 `admin` ClusterRole：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: team-lead-admin
  namespace: team-a
subjects:
- kind: User
  name: team-lead@example.com
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: admin
  apiGroup: rbac.authorization.k8s.io
```

`admin` ClusterRole 的权限包括：

| 资源类型 | 权限 |
|---------|------|
| 所有应用资源（pods、deployments 等）| 完全权限 |
| ConfigMap/Secret | 完全权限 |
| Service/Ingress | 完全权限 |
| PVC | 完全权限 |
| Role/RoleBinding | 完全权限 |
| ResourceQuota | ❌ 无权限 |
| Namespace 本身 | ❌ 无权限 |
| LimitRange | 完全权限 |

---

## 场景 4：多租户隔离

### 需求

一个 SaaS 平台，每个客户有独立的 namespace：
- 客户 A 的管理员只能管理 namespace `tenant-a`
- 客户 B 的管理员只能管理 namespace `tenant-b`
- 平台运维可以管理所有 namespace

### 实现方案

使用 ClusterRole 作为模板，在每个 namespace 创建 RoleBinding：

```yaml
---
# 权限模板
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: tenant-admin
rules:
# 完全管理 namespace 内资源
- apiGroups: ["*"]
  resources: ["*"]
  verbs: ["*"]

---
# 客户 A 的绑定
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: tenant-a-admin
  namespace: tenant-a
subjects:
- kind: User
  name: admin-a@company.com
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: tenant-admin
  apiGroup: rbac.authorization.k8s.io

---
# 客户 B 的绑定
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: tenant-b-admin
  namespace: tenant-b
subjects:
- kind: User
  name: admin-b@company.com
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: tenant-admin
  apiGroup: rbac.authorization.k8s.io
```

### 自动化部署

对于大规模多租户场景，可以用脚本自动创建 namespace 和绑定：

```bash
#!/bin/bash
# create-tenant.sh

TENANT_ID=$1
ADMIN_EMAIL=$2

# 创建 namespace
kubectl create namespace tenant-$TENANT_ID

# 创建 RoleBinding
cat <<EOF | kubectl apply -f -
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: tenant-admin
  namespace: tenant-$TENANT_ID
subjects:
- kind: User
  name: $ADMIN_EMAIL
  apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: tenant-admin
  apiGroup: rbac.authorization.k8s.io
EOF

echo "Tenant $TENANT_ID created, admin: $ADMIN_EMAIL"
```

使用：

```bash
./create-tenant.sh customer01 admin@customer01.com
./create-tenant.sh customer02 admin@customer02.com
```

---

## 场景 5：只读 Secret 权限

### 需求

应用需要读取 Secret（数据库密码），但不能：
- 修改 Secret
- 删除 Secret
- 创建新的 Secret
- 查看 list 操作（防止遍历所有 Secret）

### 实现方案

```yaml
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: secret-reader
  namespace: production

---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: secret-getter
  namespace: production
rules:
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["db-credentials", "api-key"]  # 限制只能访问这两个 Secret
  verbs: ["get"]                                # 只允许 get，不允许 list

---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: bind-secret-reader
  namespace: production
subjects:
- kind: ServiceAccount
  name: secret-reader
  namespace: production
roleRef:
  kind: Role
  name: secret-getter
  apiGroup: rbac.authorization.k8s.io
```

### 验证

```bash
# 检查能否 get 特定 Secret
kubectl auth can-i get secret/db-credentials \
  --as=system:serviceaccount:production:secret-reader \
  -n production
# yes

# 检查能否 list Secret（应该不行）
kubectl auth can-i list secrets \
  --as=system:serviceaccount:production:secret-reader \
  -n production
# no

# 检查能否 get 其他 Secret（应该不行）
kubectl auth can-i get secret/other-secret \
  --as=system:serviceaccount:production:secret-reader \
  -n production
# no
```

> 💡 **最小权限原则的典范**：只给 `get` 权限，不给 `list` 权限；用 `resourceNames` 限制只能访问特定的 Secret。这样即使 Secret Token 泄露，攻击者能做的事情也极其有限。

---

# Block 5：常见踩坑与最佳实践

## 5.1 常见踩坑

### 坑 1：Role 忘了指定 namespace

**现象**：

```yaml
# ❌ 错误：Role 没有指定 namespace
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: my-role
  # 缺少 namespace 字段
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get"]
```

执行 `kubectl apply` 后报错：

```
The Role "my-role" is invalid: metadata.namespace: Missing or empty
```

**原因**：Role 是命名空间级别的资源，必须指定 namespace。

**解决方案**：

```yaml
# ✅ 正确
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: my-role
  namespace: development    # 必须指定
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get"]
```

### 坑 2：roleRef 创建后不能改

**现象**：

```yaml
# 修改 roleRef
kind: RoleBinding
roleRef:
  kind: Role
  name: new-role-name    # 想改成别的 Role
```

执行 `kubectl apply` 没报错，但查看后发现 `roleRef` 没变。

**原因**：`roleRef` 是**不可变的**（immutable）。这是 Kubernetes 故意设计的，防止权限被偷偷篡改。

**解决方案**：删掉 RoleBinding 重建

```bash
kubectl delete rolebinding my-binding
kubectl apply -f rolebinding.yaml
```

### 坑 3：用 "all" 当 verb

**现象**：

```yaml
# ❌ 错误：没有叫 "all" 的 verb
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["all"]
```

**原因**：Kubernetes 不支持 `all` 这个 verb。

**解决方案**：明确列出所有操作，或者用 `*` 通配符（某些 K8s 版本支持）：

```yaml
# ✅ 方案一：明确列出
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]

# ✅ 方案二：用通配符（K8s 1.25+）
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["*"]
```

### 坑 4：Pod 指定了 ServiceAccount 但没权限

**现象**：Pod 内的应用访问 K8s API 失败（403 Forbidden），ServiceAccount 和 RoleBinding 都配了。

**原因排查清单**：

```bash
# 1. ServiceAccount 存在吗？
kubectl get sa config-reader -n production

# 2. RoleBinding 绑定到了正确的 namespace？
kubectl get rolebinding -n production

# 3. subjects 里的 ServiceAccount namespace 写对了？
kubectl describe rolebinding bind-config-reader -n production

# 4. roleRef 引用的 Role/ClusterRole 存在？
kubectl get role configmap-reader -n production

# 5. Role 的 rules 对吗？
kubectl describe role configmap-reader -n production
```

### 坑 5：apiGroups 写错

**现象**：配了权限，但 `kubectl auth can-i` 显示 no。

**常见错误**：

```yaml
# ❌ 错误：Deployment 在 apps 组，不是核心组
rules:
- apiGroups: [""]           # 错了！
  resources: ["deployments"]
  verbs: ["get"]
```

**解决方案**：

```yaml
# ✅ 正确：Deployment 在 apps 组
rules:
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get"]
```

| 资源 | 正确的 apiGroups |
|------|-----------------|
| Pod | `[""]` |
| Service | `[""]` |
| Deployment | `["apps"]` |
| StatefulSet | `["apps"]` |
| Ingress | `["networking.k8s.io"]` |
| CronJob | `["batch"]` |
| StorageClass | `["storage.k8s.io"]` |

### 坑 6：资源名用单数

**现象**：

```yaml
# ❌ 错误：资源名应该是复数
rules:
- apiGroups: [""]
  resources: ["pod"]    # 错了
  verbs: ["get"]
```

**解决方案**：用复数形式

```yaml
# ✅ 正确
rules:
- apiGroups: [""]
  resources: ["pods"]   # 复数
  verbs: ["get"]
```

### 坑 7：SubResource 的语法

**现象**：想授权查看 Pod 日志，但配了 `resources: ["logs"]` 不生效。

**原因**：子资源（SubResource）的语法是 `parentresource/subresource`。

**解决方案**：

```yaml
# ✅ 正确
rules:
- apiGroups: [""]
  resources: ["pods/log"]
  verbs: ["get"]
```

常见子资源：

| 父资源 | 子资源 | 完整语法 |
|--------|--------|---------|
| Pod | log | `pods/log` |
| Pod | exec | `pods/exec` |
| Pod | portforward | `pods/portforward` |
| Pod | status | `pods/status` |
| Service | proxy | `services/proxy` |

### 坑 8：ClusterRole + RoleBinding 的误解

**现象**：以为 ClusterRole 绑定给 RoleBinding 后，权限在整个集群生效。

**原因**：ClusterRole + RoleBinding 的组合，权限**只在 RoleBinding 所在的 namespace 生效**。

**理解**：

```yaml
# 这个权限只在 development namespace 生效，不是全集群
kind: RoleBinding
metadata:
  namespace: development    # 作用域是这里
roleRef:
  kind: ClusterRole
  name: some-clusterrole
```

---

## 5.2 最佳实践清单

| # | 实践 | 级别 |
|---|------|------|
| 1 | 遵循最小权限原则 | ⭐⭐⭐ |
| 2 | 优先使用内置 ClusterRole（view、edit、admin）| ⭐⭐⭐ |
| 3 | 生产环境严格限制 cluster-admin | ⭐⭐⭐ |
| 4 | ServiceAccount 权限精确化（用 resourceNames）| ⭐⭐⭐ |
| 5 | Secret 权限只给 get，不给 list | ⭐⭐⭐ |
| 6 | 用 `kubectl auth can-i` 验证权限 | ⭐⭐⭐ |
| 7 | 定期审计 RBAC 规则 | ⭐⭐ |
| 8 | 开启 Audit Logging 记录操作 | ⭐⭐ |
| 9 | 多 namespace 场景用 ClusterRole 模板 | ⭐⭐ |
| 10 | RBAC 规则纳入 Git 版本管理 | ⭐⭐ |

### 实践 1：遵循最小权限原则

**错误做法**：

```yaml
# ❌ 给开发者 cluster-admin
subjects:
- kind: Group
  name: developers
roleRef:
  kind: ClusterRole
  name: cluster-admin    # 太危险
```

**正确做法**：

```yaml
# ✅ 给开发者 view 或 edit
subjects:
- kind: Group
  name: developers
roleRef:
  kind: ClusterRole
  name: view              # 只读
  # 或 name: edit         # 读写，但不能改 RBAC
```

### 实践 2：优先使用内置 ClusterRole

Kubernetes 内置的 ClusterRole 已经覆盖了大多数场景：

| 内置 ClusterRole | 适用场景 |
|-----------------|---------|
| `view` | 只读查看 |
| `edit` | 读写（除了 RBAC 和 Secret）|
| `admin` | Namespace 管理员 |
| `cluster-admin` | 集群管理员（谨慎使用）|

除非有特殊需求，否则优先用内置的，减少维护成本。

### 实践 3：ServiceAccount 权限精确化

```yaml
# ❌ 错误：可以访问所有 Secret
rules:
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get", "list"]
```

```yaml
# ✅ 正确：只能访问特定的 Secret
rules:
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["db-credentials", "api-key"]
  verbs: ["get"]          # 只有 get，没有 list
```

### 实践 4：开启 Audit Logging

生产环境必须开启审计日志，记录谁在什么时候做了什么：

修改 API Server 配置：

```yaml
# /etc/kubernetes/manifests/kube-apiserver.yaml
apiVersion: v1
kind: Pod
metadata:
  name: kube-apiserver
  namespace: kube-system
spec:
  containers:
  - command:
    - kube-apiserver
    - --audit-log-path=/var/log/kubernetes/audit.log
    - --audit-policy-file=/etc/kubernetes/audit-policy.yaml
    volumeMounts:
    - name: audit
      mountPath: /etc/kubernetes/audit-policy.yaml
      readOnly: true
    - name: audit-log
      mountPath: /var/log/kubernetes
```

审计策略示例：

```yaml
# audit-policy.yaml
apiVersion: audit.k8s.io/v1
kind: Policy
rules:
# 记录所有对 Secret 的操作
- level: RequestResponse
  resources:
  - group: ""
    resources: ["secrets"]

# 记录所有删除操作
- level: Request
  verbs: ["delete", "deletecollection"]

# 记录 RBAC 变更
- level: RequestResponse
  resources:
  - group: "rbac.authorization.k8s.io"
    resources: ["roles", "rolebindings", "clusterroles", "clusterrolebindings"]
```

### 实践 5：RBAC 规则纳入 Git 版本管理

```bash
# 项目结构
rbac/
├── base/
│   ├── clusterroles/
│   │   ├── readonly.yaml
│   │   └── developer.yaml
│   ├── rolebindings/
│   │   ├── dev-binding.yaml
│   │   └── prod-binding.yaml
│   └── serviceaccounts/
│       ├── app-sa.yaml
│       └── ci-sa.yaml
└── overlays/
    ├── development/
    │   └── kustomization.yaml
    └── production/
        └── kustomization.yaml
```

用 Kustomize 管理：

```yaml
# overlays/production/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: production
resources:
- ../../base/clusterroles/readonly.yaml
- ../../base/rolebindings/prod-binding.yaml
- ../../base/serviceaccounts/app-sa.yaml
```

部署：

```bash
kubectl apply -k rbac/overlays/production
```

---

# 总结

## 核心知识点回顾

### RBAC 四大核心资源

| 资源 | 作用 | 范围 |
|------|------|------|
| **Role** | 定义权限规则 | 命名空间 |
| **ClusterRole** | 定义权限规则 | 集群 |
| **RoleBinding** | 绑定身份与权限 | 命名空间 |
| **ClusterRoleBinding** | 绑定身份与权限 | 集群 |

### 授权链路

```text
命名空间级：User/Group/ServiceAccount ──▶ RoleBinding ──▶ Role ──▶ Permissions
集群级：      User/Group/ServiceAccount ──▶ ClusterRoleBinding ──▶ ClusterRole ──▶ Permissions
模板模式：    User/Group/ServiceAccount ──▶ RoleBinding ──▶ ClusterRole ──▶ Permissions (仅当前 ns)
```

### 关键概念

| 概念 | 说明 |
|------|------|
| `apiGroups` | 资源所属的 API 组 |
| `resources` | 能操作的资源（复数形式）|
| `verbs` | 允许的操作（get、list、watch、create 等）|
| `resourceNames` | 限制特定资源名称 |
| `subjects` | 权限给谁（User、Group、ServiceAccount）|
| `roleRef` | 引用哪个 Role/ClusterRole（不可变）|

### 常用内置 ClusterRole

| ClusterRole | 权限范围 | 适用 |
|------------|---------|------|
| `view` | 只读 | 开发查看 |
| `edit` | 读写（除 RBAC/Secret）| 开发部署 |
| `admin` | Namespace 管理员 | Team Lead |
| `cluster-admin` | 全集群权限 | 运维（慎用）|

### 记忆口诀

> **RBAC 四资源，Role 与 ClusterRole 定义权限，Binding 绑定主体。**
> **apiGroups 定分组，resources 写复数，verbs 列操作。**
> **最小权限是原则，view/edit 够用，cluster-admin 少给。**
> **ServiceAccount 是 Pod 身份，精确授权用 resourceNames。**
> **roleRef 不可变，想换只能删重建。**
> **kubectl auth can-i 验证，别靠猜。**
> **ClusterRole 加 RoleBinding，权限模板复用，多 Namespace 同构。**

---

## 下篇预告

RBAC 解决了"谁能在集群里干什么"的问题，但 Pod 在集群中的身份标识——**ServiceAccount**——还有不少细节值得深聊。

ServiceAccount 如何创建？Token 怎么管理？Token 会过期吗？多个 Pod 共享一个 ServiceAccount 还是每个 Pod 一个？ServiceAccount 和外部认证系统（OIDC、LDAP）如何集成？Token 如何挂载到 Pod 中？

ServiceAccount 深入篇，下回见。

---

*📚 本系列所有文章代码示例均可在 GitHub 仓库找到：[k8s-learning](https://github.com/example/k8s-learning)*

*💬 有疑问？欢迎在评论区讨论！*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

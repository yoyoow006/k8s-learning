# ServiceAccount 深入

> 前情回顾：上一篇我们聊了 **RBAC 权限控制**——那个为 Kubernetes 集群提供精细化权限管理的「安全守门员」。通过 Role、ClusterRole、RoleBinding、ClusterBinding 的组合，我们可以控制谁能对什么资源做什么操作。而 RBAC 中最常用的身份主体，就是 ServiceAccount。

但 ServiceAccount 本身有不少细节值得深入——Token 怎么挂载到 Pod 里？1.24 版本前后 Token 有什么变化？多个 Pod 共享一个 SA 好还是一个 Pod 一个 SA 好？生产环境如何管理 ServiceAccount 的生命周期？这篇就来彻底搞懂。

---

## 为什么要深入 ServiceAccount？

想象一下，你管理着一家大型公司的办公大楼。

每个员工进入大楼都需要佩戴工牌——这张工牌证明你是谁、你能访问哪些楼层、你有什么权限。

- **人类用户**（运维、开发人员）用个人的 kubeconfig 文件作为工牌，里面的证书就像他们的身份证
- **Pod**（应用容器）也需要一种工牌来证明"我是谁"，这就是 **ServiceAccount**

ServiceAccount（简称 SA）就是 **Pod 在 Kubernetes 集群中的身份证**。

### 为什么 Pod 需要身份？

你可能会问："Pod 只是跑应用的容器，为什么需要身份？"

**场景一：应用需要访问 Kubernetes API**

你的应用可能需要：
- 动态创建/删除 Pod（比如任务调度系统）
- 读取 ConfigMap/Secret 配置
- 获取当前 Pod 的信息
- 监控其他 Pod 的状态

没有有效的身份，API Server 会拒绝这些请求。

**场景二：最小权限原则**

生产环境中，我们应该遵循"最小权限原则"——每个应用只拥有它需要的最小权限。如果你的应用只需要读取 Pod，就不应该给它删除 Pod 的权限。ServiceAccount 是实现这一原则的基础。

**场景三：审计和合规性**

当集群中出现问题时，审计日志需要告诉我们"是谁做了这个操作"。有了独立的 ServiceAccount，我们可以清晰地知道是哪个应用执行了什么操作，而不是所有操作都归到一个模糊的 "default" 账号下。

---

# Block 1：ServiceAccount 核心概念

## 1.1 ServiceAccount 是什么？

ServiceAccount 是 Kubernetes 中用于 **为 Pod 提供身份标识** 的 API 对象。

核心特征：

| 特征 | 说明 |
|------|------|
| **命名空间级别** | ServiceAccount 属于特定 namespace，不能跨 namespace 使用 |
| **自动创建** | 每个 namespace 创建时自动生成一个名为 `default` 的 SA |
| **轻量级** | SA 本身不包含密钥数据，Token 是通过 TokenRequest API 动态生成的 |
| **可绑定 RBAC** | 通过 RoleBinding/ClusterRoleBinding 绑定权限 |
| **可自动挂载** | 创建 Pod 时自动将 SA 的 Token 挂载到容器内 |

### 与 User Account 的区别

Kubernetes 中有两类账户：

| 维度 | ServiceAccount | User Account |
|------|----------------|---------------|
| **服务对象** | Pod（进程） | 人类用户 |
| **管理方式** | Kubernetes API 创建 | 由管理员在外部管理（证书、OIDC） |
| **存储位置** | Kubernetes etcd | 外部（证书文件、LDAP、OIDC Provider） |
| **命名空间** | 是 | 否 |
| **权限模型** | 通过 RBAC 绑定 | 通过 RBAC 绑定 |

> 💡 **记住**：User Account 是给人类用的（kubectl 客户端），ServiceAccount 是给 Pod 用的（应用访问 API）。

## 1.2 默认的 ServiceAccount

**每个 namespace 创建时，K8s 会自动创建一个名为 `default` 的 ServiceAccount：**

```bash
# 创建 namespace
kubectl create ns demo

# 查看 SA
kubectl get sa -n demo
NAME      SECRETS   AGE
default   0         3s    # 自动创建

# 查看 default SA 详情
kubectl describe sa default -n demo
Name:                default
Namespace:           demo
Labels:              <none>
Annotations:         <none>
Image pull secrets:  <none>
Mountable secrets:   <none>
Tokens:              <none>
```

每个 Pod 如果不显式指定 ServiceAccount，就会自动使用所在 namespace 的 `default` SA。这就像新生儿出生自动上了户口——不需要你主动操作。

### 深入理解：为什么是 SECRETS: 0？

你可能注意到上面的输出中 `SECRETS` 列显示为 `0`。这是 Kubernetes 1.24 之后的重大变化——**不再自动为 ServiceAccount 创建 Secret**。

在 1.24 之前：
```text
SECRETS   AGE
1         3s    # 自动创建一个 Token Secret
```

1.24+：
```text
SECRETS   AGE
0         3s    # 不再创建 Secret，Token 动态生成
```

这个变化背后的原因我们后面会详细讨论。

### ServiceAccount 的完整结构

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: my-app-sa
  namespace: default
  uid: 1a2b3c4d-5e6f-7g8h-9i0j-1k2l3m4n5o6p
  resourceVersion: "12345"
  creationTimestamp: "2024-01-15T10:00:00Z"
  labels:
    app: my-app
    team: backend
  annotations:
    description: "ServiceAccount for my-app"
imagePullSecrets:   # 镜像拉取凭证（可选）
- name: registry-secret
secrets:           # 在 1.24+ 中这个字段为空
- name: my-sa-token-xxxxx
automountServiceAccountToken: true  # 是否自动挂载 Token（默认 true）
```

### 完整的类比

| 概念 | 现实类比 | Kubernetes 实现 |
|------|----------|-----------------|
| ServiceAccount | 身份证（长期有效） | SA 对象，包含元数据和 UID |
| Token | 临时通行证（有保质期） | 通过 TokenRequest API 动态生成的 JWT |
| namespace | 一个部门/区域 | namespace 隔离边界 |
| default SA | 默认访客牌 | 每个 namespace 自动创建的 SA |
| RBAC | 权限规则 | Role/ClusterRole + RoleBinding/ClusterRoleBinding |

---

# Block 2：Token 挂载机制深度解析

## 2.1 Token 挂载的完整流程

Pod 里的应用要访问 K8s API，需要一个有效的 Token。这个 Token 是怎么挂载进去的呢？

**完整流程：**

```text
┌─────────────────────────────────────────────────────────────┐
│ 1. 用户创建 Pod，指定 serviceAccountName                    │
│    kubectl apply -f pod.yaml                                │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. API Server 接收请求，验证 ServiceAccount 是否存在        │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Admission Controller（ServiceAccount 准入控制器）       │
│    - 如果没有指定 serviceAccountName，使用 default          │
│    - 检查 SA 是否存在                                       │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. kubelet 收到 Pod 创建指令                               │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. kubelet 调用 TokenRequest API 获取 Token                │
│    POST /api/v1/namespaces/{ns}/serviceaccounts/{sa}/token │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 6. API Server 签发 JWT Token                               │
│    - 包含 aud（受众）、exp（过期时间）等字段                │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 7. kubelet 将 Token 挂载到 Pod 的指定目录                  │
│    /var/run/secrets/kubernetes.io/serviceaccount/         │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│ 8. Pod 中的应用可以读取这些文件访问 API Server            │
└─────────────────────────────────────────────────────────────┘
```

## 2.2 挂载目录详解

挂载目录：`/var/run/secrets/kubernetes.io/serviceaccount/`

里面有 **三个文件**：

```bash
# 进入 Pod 内部查看
kubectl exec -it <pod-name> -- ls -la /var/run/secrets/kubernetes.io/serviceaccount/
total 4
drwxrwxrwt 3 root root  140 Jan 15 10:00 .
drwxrwxrwt 3 root root  100 Jan 15 10:00 ..
-rw-r--r-- 1 root root 1090 Jan 15 10:00 ca.crt       # CA 证书，验证 API Server 的 HTTPS
-rw-r--r-- 1 root root   10 Jan 15 10:00 namespace    # 当前 Pod 所在的 namespace（明文）
-rw-r--r-- 1 root root 1234 Jan 15 10:00 token        # JWT 格式的认证 Token
```

### 三个文件的详细说明

#### ca.crt（CA 证书）

```bash
# 查看 CA 证书内容
kubectl exec -it test-sa -n demo -- cat /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
-----BEGIN CERTIFICATE-----
MIIDXTCCAkWgAwIBAgIJAKL0UG+mRKqzMA0GCSqGSIb3DQEBCwUAMEUxCzAJBgNV
BAYTAkFVMRMwEQYDVQQIDApTb21lLVN0YXRlMSEwHwYDVQQKDBhJbnRlcm5ldCBX
...
-----END CERTIFICATE-----
```

**作用**：
- 验证 API Server 的 HTTPS 证书，防止中间人攻击
- 建立 TLS 信任链
- 客户端库用它来验证 API Server 的身份

**为什么需要它？**

Kubernetes API Server 使用自签名证书或内部 CA 签发的证书。容器内的应用默认不信任这些证书，需要 CA 证书来建立信任。

#### namespace（命名空间）

```bash
# 查看 namespace
kubectl exec -it test-sa -n demo -- cat /var/run/secrets/kubernetes.io/serviceaccount/namespace
demo
```

**作用**：
- 告诉应用当前 Pod 在哪个 namespace
- 有些 API 调用需要知道 namespace（如获取同 namespace 的资源）
- 客户端库用它来构建 API 请求路径

#### token（JWT Token）

```bash
# 查看 token 内容（JWT 三段式）
kubectl exec -it test-sa -n demo -- cat /var/run/secrets/kubernetes.io/serviceaccount/token
eyJhbGciOiJSUzI1NiIsImtpZCI6IkN0QnFZWn..."
```

**JWT Token 结构**：

```text
eyJhbGciOiJSUzI1NiIsImtpZCI6IkN0QnFZWno4S1E4U1RWY3...ZyI6IlNlcnZpY2VBY2NvdW50In0.eyJpc3MiOiJodHRwczovL2t1YmVybmV0ZXMuZGVmYXVsdC5zdmMiLCJzdWIiOiJzeXN0ZW06c2VydmljZWFjY291bnQ6ZGVtbzpteS1hcHAtc2EiLCJhdWQiOlsiYXBpIl0sImV4cCI6MTcxOTYwMDAwMCwiaWF0IjoxNzE5NTk2NDAwLCJrdWJlcm5ldGVzIjp7Im5hbWVzcGFjZSI6ImRlbW8iLCJzZXJ2aWNlYWNjb3VudCI6eyJuYW1lIjoibXktYXBwLXNhIiwidWlkIjoiMWEyYjNjNGQtNWU2Zi03ZzhoLTlpMGotMWsybDNtNG41bzZwIn19fQ.a1b2c3d4e5f6...
└─────────┬─────────┘ └──────────────────────┬───────────────────────┘ └─────────────────────────────────────────┬──────────────────────────────────────────┘
   Header                        Payload                                                  Signature
```

**三个部分详解**：

1. **Header**：算法和密钥 ID
```json
{
  "alg": "RS256",        // 签名算法
  "kid": "CtBqVZo8KE8STVc9...",  // 密钥 ID
  "typ": "ServiceAccount"
}
```

2. **Payload**：实际的声明
```json
{
  "iss": "https://kubernetes.default.svc",    // 签发者
  "sub": "system:serviceaccount:demo:my-app-sa", // 主体
  "aud": ["api"],                               // 受众（谁可以用这个 Token）
  "exp": 1719600000,                            // 过期时间（Unix 时间戳）
  "iat": 1719596400,                            // 签发时间
  "kubernetes.io": {                            // Kubernetes 特定信息
    "namespace": "demo",
    "serviceaccount": {
      "name": "my-app-sa",
      "uid": "1a2b3c4d-5e6f-7g8h-9i0j-1k2l3m4n5o6p"
    }
  }
}
```

3. **Signature**：用 API Server 的私钥签名，防止篡改

## 2.3 在应用中使用 Token

### 标准客户端库自动处理

大多数 Kubernetes 客户端库会**自动读取这三个文件**，不需要你手动配置：

**Go (client-go):**

```go
import (
    "k8s.io/client-go/rest"
    "k8s.io/client-go/kubernetes"
)

// 在 Pod 内，会自动使用 in-cluster 配置
config, err := rest.InClusterConfig()
if err != nil {
    panic(err.Error())
}

// 自动读取：
// - /var/run/secrets/kubernetes.io/serviceaccount/token
// - /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
// - /var/run/secrets/kubernetes.io/serviceaccount/namespace

clientset, err := kubernetes.NewForConfig(config)
```

**Python:**

```python
from kubernetes import config, client

# 在 Pod 内，自动加载 in-cluster 配置
config.load_incluster_config()

# 自动读取 ServiceAccount Token 文件
v1 = client.CoreV1Api()
pods = v1.list_namespaced_pod(namespace="default")
```

**Java:**

```java
import io.kubernetes.client.openapi.ApiClient;
import io.kubernetes.client.openapi.Configuration;
import io.kubernetes.client.openapi.apis.CoreV1Api;

// 自动加载 in-cluster 配置
ApiClient client = ClientBuilder.cluster().build();
Configuration.setDefaultApiClient(client);

CoreV1Api api = new CoreV1Api();
```

### 手动使用 Token（curl 示例）

```bash
# 在 Pod 内用 curl 访问 API
kubectl exec -it my-app -n demo -- sh

# 获取 Token
TOKEN=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token)

# 获取 namespace
NS=$(cat /var/run/secrets/kubernetes.io/serviceaccount/namespace)

# 访问 API Server
curl -sk \
  -H "Authorization: Bearer $TOKEN" \
  https://kubernetes.default.svc/api/v1/namespaces/$NS/pods
```

> 💡 **小提示**：如果你在 Pod 里跑的应用不需要访问 K8s API（比如纯 Web 前端），这个 Token 挂载就是多余的，后面会讲怎么禁用。

## 2.4 Token 的存储方式

Token 在容器中是通过 `Projected Volume` 机制挂载的：

```yaml
# Pod spec 中实际的 volume 配置（K8s 自动添加）
volumes:
- name: kube-api-access-xxxxx
  projected:
    defaultMode: 420
    sources:
    - serviceAccountToken:
        audience: api
        expirationSeconds: 3600    # 1 小时过期
        path: token
    - configMap:
        items:
        - key: ca.crt
          path: ca.crt
        name: kube-root-ca.crt
    - downwardAPI:
        items:
        - fieldRef:
            fieldPath: metadata.namespace
          path: namespace
```

**Projected Volume 的优势**：
- 多个源可以合并到一个 volume
- Token 可以自动刷新（后面会详细讲）
- 不需要预先创建 Secret 对象

---

# Block 3：Token 的演变——从静态到 Bound Token

这是 ServiceAccount 最容易被忽略、但生产环境必须了解的变化。

## 3.1 1.24 之前：静态 Token（Secret 存储）

**老机制：**

### Token 存储方式

- 创建 SA 时，K8s 自动创建一个 Secret，里面包含 Token
- Token 是**永久有效的**，不会过期
- Token 内容固定不变，除非手动删除 Secret
- Secret 被挂载到 Pod 中

```yaml
# 老版本：SA 关联一个 Token Secret
apiVersion: v1
kind: ServiceAccount
metadata:
  name: my-sa
secrets:
  - name: my-sa-token-xxxxx   # 永久 Token 存在 Secret 里
```

查看这个 Secret：

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: my-sa-token-xxxxx
  annotations:
    kubernetes.io/service-account.name: my-sa
type: kubernetes.io/service-account-token
data:
  ca.crt: LS0tLS1CRUdJTi...   # base64 编码的 CA 证书
  namespace: ZGV1w==            # base64 编码的 namespace
  token: ZXlKaGJHY2lPaUp...    # base64 编码的 Token（永久有效）
```

### Token 的 JWT 内容（1.24 之前）

```json
{
  "iss": "kubernetes/serviceaccount",
  "kubernetes.io": {
    "namespace": "default",
    "serviceaccount": {
      "name": "my-sa",
      "uid": "1a2b3c4d-..."
    },
    "secrets": ["my-sa-token-xxxxx"]
  },
  "sub": "system:serviceaccount:default:my-sa"
  // 注意：没有 aud（受众）、没有 exp（过期时间）→ 永不过期
}
```

### 静态 Token 的问题

| 问题 | 说明 | 风险 |
|------|------|------|
| **永不过期** | Token 没有过期时间，一直有效 | 泄露后长期有效 |
| **无受众限制** | 没有 `aud` 字段，任何服务都能用 | 无法限制 Token 的使用范围 |
| **无唯一标识** | 没有 `jti`（JWT ID） | 无法吊销单个 Token |
| **Secret 管理** | 每个 SA 一个 Secret，增加负担 | etcd 存储压力大 |
| **无法轮换** | Token 不变，无法主动轮换 | 密钥生命周期管理困难 |

## 3.2 1.24+：Bound Service Account Token（推荐）

**新机制：**

### TokenRequest API

- Token 不再存在 Secret 里，而是通过 **TokenRequest API** 动态签发
- Token 包含 `aud`（受众）、`exp`（过期时间）、`jti`（唯一 ID）
- **短寿命**：默认 1 小时过期，到期自动刷新
- 按需创建，不预先存储

### 手动创建 Bound Token

```bash
# 创建一个 Bound Token（指定受众和有效期）
kubectl create token my-sa --audience=api --duration=1h -n demo

# 输出：
eyJhbGciOiJSUzI1NiIsImtpZCI6IkN0QnFZ...（完整的 JWT Token）

# 查看解码后的内容
kubectl create token my-sa --audience=api --duration=1h -n demo | jwt decode
```

### Token 的 JWT 内容（1.24+）

```json
{
  "aud": ["api"],                            // 受众：谁可以用这个 Token
  "exp": 1719600000,                         // 过期时间：Unix 时间戳
  "iat": 1719596400,                         // 签发时间
  "iss": "https://kubernetes.default.svc",   // 签发者
  "jti": "a3f2c1d4-5b6e-7f8a-9b0c-1d2e3f4a5b6c",  // 唯一标识符
  "kubernetes.io": {
    "namespace": "demo",
    "serviceaccount": {
      "name": "my-sa",
      "uid": "1a2b3c4d-5e6f-7g8h-9i0j-1k2l3m4n5o6p"
    }
  },
  "sub": "system:serviceaccount:demo:my-sa"  // 主体
}
```

### Bound Token 的优势

| 特性 | 说明 | 优势 |
|------|------|------|
| **短寿命** | 默认 1 小时过期 | 泄露后影响时间短 |
| **自动刷新** | kubelet 自动在过期前获取新 Token | 应用无需感知 |
| **受众限制** | `aud` 字段指定谁能用 | 可限制 Token 使用范围 |
| **唯一标识** | `jti` 字段区分不同 Token | 可追踪和吊销 |
| **按需生成** | 不预先存储在 etcd | 减轻 etcd 压力 |

## 3.3 Token 的自动刷新机制

### 刷新流程

```text
┌─────────────────────────────────────────────────────────────┐
│                    Pod 启动，kubelet 挂载 Token              │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              Token 有效期：1 小时（默认）                    │
│              exp = 当前时间 + 3600 秒                        │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              约 80% 有效期后（48 分钟）                      │
│              kubelet 检测到 Token 即将过期                    │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              kubelet 调用 TokenRequest API                   │
│              获取新的 Token                                   │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              新 Token 写入 Pod 的挂载目录                    │
│              /var/run/secrets/.../token                      │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              应用读取文件，获得新 Token                       │
│              旧的 Token 失效                                  │
└─────────────────────────────────────────────────────────────┘
```

### 关键参数

**Pod 的 `serviceAccountToken` projection 参数：**

```yaml
volumes:
- name: kube-api-access-xxxxx
  projected:
    sources:
    - serviceAccountToken:
        audience: api              # 受众
        expirationSeconds: 3600     # 有效期（秒）
        path: token
```

**API Server 的启动参数：**

```bash
--service-account-apiserver-issuer: https://kubernetes.default.svc
--service-account-api-audiences: api,vault
--service-account-issuer: https://kubernetes.default.svc
--service-account-max-token-expiration: 24h  # 最大有效期
--service-account-extend-token-expiration=true  # 1.21+ 允许延长 Token 有效期
```

## 3.4 版本兼容性说明

### 1.23 → 1.24 的变化

| 方面 | 1.23 | 1.24+ |
|------|------|-------|
| **Legacy Token 自动创建** | ✅ 默认创建 | ❌ 不再创建 |
| **Secret-based Token** | 支持 | 支持（但需手动创建） |
| **Bound Token** | 支持（需启用） | ✅ 默认启用 |
| **--service-account-issuer** | 可选 | 推荐 |
| **获取 Token 方式** | Secret | TokenRequest API |

### 迁移策略

**渐进式迁移：**

1. **1.24 版本时**：已有的 SA Token Secret 还能用，但新 SA 不再自动生成
2. **升级建议**：
   ```bash
   # 检查是否有旧的 Token Secret
   kubectl get secrets --all-namespaces -l kubernetes.io/service-account.name

   # 逐步迁移应用使用 Bound Token
   # 大多数客户端库自动支持，无需修改代码
   ```

3. **手动创建 Legacy Token（如果需要）**：
   ```bash
   # 1.24+ 可以手动创建 Secret-based Token
   kubectl apply -f - <<EOF
   apiVersion: v1
   kind: Secret
   metadata:
     name: my-sa-token
     annotations:
       kubernetes.io/service-account.name: my-sa
   type: kubernetes.io/service-account-token
   EOF
   ```

> ⚠️ **注意**：1.24 是一个渐进式迁移。如果你从 1.23 升级到 1.24，已有的 SA Token Secret 还能用，但新创建的 SA 不再自动生成 Token Secret。可以通过 `--service-account-extend-token-expiration` 等参数控制行为。

---

# Block 4：创建和使用 ServiceAccount

## 4.1 创建 ServiceAccount

### 方式一：YAML 声明式（推荐）

```yaml
# sa.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: my-app-sa
  namespace: demo
  labels:
    app: my-app
    team: backend
  annotations:
    description: "ServiceAccount for my-app"
automountServiceAccountToken: true   # 是否自动挂载 Token
imagePullSecrets:                     # 镜像拉取凭证
- name: registry-secret
```

```bash
kubectl apply -f sa.yaml
```

### 方式二：kubectl create

```bash
# 基本创建
kubectl create sa my-app-sa -n demo

# 指定镜像拉取凭证
kubectl create sa my-app-sa -n demo --image-pull-secret=reg-secret

# 从文件创建
kubectl apply -f sa.yaml
```

### 验证创建

```bash
# 查看 SA
kubectl get sa my-app-sa -n demo -o yaml

# 查看 SA 详情
kubectl describe sa my-app-sa -n demo
```

## 4.2 在 Pod 中使用 ServiceAccount

### 单个 Pod 指定 SA

```yaml
# pod-with-sa.yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
  namespace: demo
spec:
  serviceAccountName: my-app-sa   # 指定 SA
  automountServiceAccountToken: true  # 是否挂载 Token（可选）
  containers:
  - name: app
    image: nginx
    env:
    - name: POD_NAME
      valueFrom:
        fieldRef:
          fieldPath: metadata.name
```

```bash
kubectl apply -f pod-with-sa.yaml
```

### Deployment 指定 SA

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
  namespace: demo
spec:
  replicas: 3
  selector:
    matchLabels:
      app: my-app
  template:
    metadata:
      labels:
        app: my-app
    spec:
      serviceAccountName: my-app-sa   # 所有 Pod 都用这个 SA
      containers:
      - name: app
        image: my-app:v1.0
```

### StatefulSet 指定 SA

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
  namespace: demo
spec:
  serviceName: mysql
  replicas: 3
  selector:
    matchLabels:
      app: mysql
  template:
    metadata:
      labels:
        app: mysql
    spec:
      serviceAccountName: mysql-sa
      containers:
      - name: mysql
        image: mysql:8.0
```

### DaemonSet 指定 SA

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: logging-agent
  namespace: demo
spec:
  selector:
    matchLabels:
      app: logging-agent
  template:
    metadata:
      labels:
        app: logging-agent
    spec:
      serviceAccountName: logging-sa
      containers:
      - name: agent
        image: fluent/fluentd:v1.16
```

## 4.3 验证 Pod 的 ServiceAccount

```bash
# 验证 Pod 使用的 SA
kubectl get pod my-app -n demo -o jsonpath='{.spec.serviceAccountName}'
my-app-sa

# 验证 Token 已挂载
kubectl exec -it my-app -n demo -- ls /var/run/secrets/kubernetes.io/serviceaccount/
ca.crt   namespace   token

# 验证 Token 内容
kubectl exec -it my-app -n demo -- cat /var/run/secrets/kubernetes.io/serviceaccount/token
eyJhbGciOiJSUzI1NiIsImtpZCI6...

# 解码 Token 查看详细信息
TOKEN=$(kubectl exec -it my-app -n demo -- cat /var/run/secrets/kubernetes.io/serviceaccount/token)
echo $TOKEN | cut -d. -f2 | base64 -d | jq .
```

## 4.4 配合 RBAC 使用

创建 SA 只是有了身份，还需要通过 RBAC 授予权限：

### 场景一：授予 Pod 只读权限

```yaml
# rbac.yaml
---
# 1. 创建 Role（定义权限）
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: demo
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
---
# 2. 创建 RoleBinding（绑定 SA 到 Role）
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: my-app-sa-reader
  namespace: demo
subjects:
- kind: ServiceAccount
  name: my-app-sa       # 绑定到 SA
  namespace: demo
roleRef:
  kind: Role
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

```bash
kubectl apply -f rbac.yaml
```

### 场景二：授予 Deployment 创建权限

```yaml
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: deployment-manager
  namespace: demo
rules:
- apiGroups: ["apps"]
  resources: ["deployments", "replicasets"]
  verbs: ["get", "list", "watch", "create", "update", "patch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: app-manager-binding
  namespace: demo
subjects:
- kind: ServiceAccount
  name: app-manager-sa
  namespace: demo
roleRef:
  kind: Role
  name: deployment-manager
  apiGroup: rbac.authorization.k8s.io
```

### 场景三：跨 namespace 访问（使用 ClusterRole）

```yaml
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: pod-reader-all
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: my-app-sa-reader-multi
  namespace: demo
subjects:
- kind: ServiceAccount
  name: my-app-sa
  namespace: demo
roleRef:
  kind: ClusterRole
  name: pod-reader-all
  apiGroup: rbac.authorization.k8s.io
```

### 在 Pod 内验证权限

```bash
# 在 Pod 内用 curl 访问 API
kubectl exec -it my-app -n demo -- sh

# 获取 Token
TOKEN=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token)

# 获取 namespace
NS=$(cat /var/run/secrets/kubernetes.io/serviceaccount/namespace)

# 尝试访问 API
curl -sk -H "Authorization: Bearer $TOKEN" \
  https://kubernetes.default.svc/api/v1/namespaces/$NS/pods

# 尝试删除 Pod（应该失败，因为我们只授予了只读权限）
curl -sk -X DELETE -H "Authorization: Bearer $TOKEN" \
  https://kubernetes.default.svc/api/v1/namespaces/$NS/pods/test-pod
# 返回：Forbidden（预期的）
```

---

# Block 5：多 Pod 共享 SA vs 每个 Pod 独立 SA

这是一个架构设计问题，没有标准答案，但有最佳实践。

## 5.1 策略一：每个应用一个 SA（推荐）

```text
Namespace: production
├── frontend-sa  → frontend Pod
├── backend-sa   → backend Pod
├── worker-sa    → worker Pod
└── cronjob-sa   → cronjob Pod

每个 SA 绑定不同的 RBAC 权限
```

**实现示例：**

```yaml
---
# frontend SA（只需要读取 ConfigMap）
apiVersion: v1
kind: ServiceAccount
metadata:
  name: frontend-sa
  namespace: production
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: config-reader
  namespace: production
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: frontend-config-reader
  namespace: production
subjects:
- kind: ServiceAccount
  name: frontend-sa
  namespace: production
roleRef:
  kind: Role
  name: config-reader
  apiGroup: rbac.authorization.k8s.io

---
# backend SA（需要读写 Pod、Secret）
apiVersion: v1
kind: ServiceAccount
metadata:
  name: backend-sa
  namespace: production
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-manager
  namespace: production
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log", "secrets"]
  verbs: ["get", "list", "watch", "create", "update", "delete"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: backend-pod-manager
  namespace: production
subjects:
- kind: ServiceAccount
  name: backend-sa
  namespace: production
roleRef:
  kind: Role
  name: pod-manager
  apiGroup: rbac.authorization.k8s.io

---
# worker SA（只需要写入日志）
apiVersion: v1
kind: ServiceAccount
metadata:
  name: worker-sa
  namespace: production
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: log-writer
  namespace: production
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  resourceNames: ["log-config"]
  verbs: ["get", "update"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: worker-log-writer
  namespace: production
subjects:
- kind: ServiceAccount
  name: worker-sa
  namespace: production
roleRef:
  kind: Role
  name: log-writer
  apiGroup: rbac.authorization.k8s.io
```

**优点：**

| 优点 | 说明 |
|------|------|
| **权限最小化** | 每个 SA 只有所需的权限 |
| **审计清晰** | 日志里能看到是哪个应用操作了集群 |
| **独立轮换** | 一个 SA 出问题不影响其他应用 |
| **安全隔离** | 一个 SA 泄露，不波及全局 |
| **故障隔离** | 撤销某个应用的权限不影响其他应用 |

**适用场景：** 生产环境、不同安全等级的应用、团队规模较大、合规要求高

## 5.2 策略二：一个团队/一组应用共享 SA

```text
Namespace: team-a
├── shared-sa → frontend Pod
├── shared-sa → backend Pod
└── shared-sa → worker Pod

所有应用共享同一个 SA 和权限
```

**实现示例：**

```yaml
---
# 团队共享 SA
apiVersion: v1
kind: ServiceAccount
metadata:
  name: team-shared-sa
  namespace: team-a
---
# 共享权限（所有应用所需权限的并集）
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: team-apps-shared-role
  namespace: team-a
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log", "configmaps", "secrets"]
  verbs: ["get", "list", "watch", "create", "update", "delete"]
- apiGroups: ["apps"]
  resources: ["deployments", "replicasets"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: team-shared-binding
  namespace: team-a
subjects:
- kind: ServiceAccount
  name: team-shared-sa
  namespace: team-a
roleRef:
  kind: Role
  name: team-apps-shared-role
  apiGroup: rbac.authorization.k8s.io
```

**优点：**

| 优点 | 说明 |
|------|------|
| **管理简单** | 不用维护多个 SA 和 RBAC |
| **团队协作** | 同组应用互信，共享权限 |
| **配置简化** | 减少重复的 RBAC 配置 |

**缺点：**

| 缺点 | 说明 |
|------|------|
| **权限膨胀** | SA 的权限是所有应用所需权限的并集 |
| **无法区分操作来源** | 无法区分是哪个 Pod 做的操作 |
| **安全风险高** | 一个泄露全部遭殃 |
| **难以精细控制** | 无法针对单个应用调整权限 |

**适用场景：** 开发/测试环境、功能相同的一组微服务、权限需求完全一致的场景

## 5.3 策略三：分层 SA（混合模式）

```text
Namespace: production
├── base-sa        → 基础权限（所有应用共享）
├── app-read-sa    → 只读权限（监控、日志）
├── app-write-sa   → 写入权限（核心应用）
└── app-admin-sa   → 管理权限（特殊任务）
```

**实现示例：**

```yaml
---
# 基础 SA（只读 Pod 和 ConfigMap）
apiVersion: v1
kind: ServiceAccount
metadata:
  name: base-sa
  namespace: production
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: base-role
  namespace: production
rules:
- apiGroups: [""]
  resources: ["pods", "configmaps"]
  verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: base-binding
  namespace: production
subjects:
- kind: ServiceAccount
  name: base-sa
  namespace: production
roleRef:
  kind: Role
  name: base-role
  apiGroup: rbac.authorization.k8s.io

---
# 核心 SA（完整操作权限）
apiVersion: v1
kind: ServiceAccount
metadata:
  name: core-app-sa
  namespace: production
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: core-app-role
  namespace: production
rules:
- apiGroups: [""]
  resources: ["*"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
- apiGroups: ["apps"]
  resources: ["*"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: core-app-binding
  namespace: production
subjects:
- kind: ServiceAccount
  name: core-app-sa
  namespace: production
roleRef:
  kind: Role
  name: core-app-role
  apiGroup: rbac.authorization.k8s.io

---
# 监控 SA（只读所有资源）
apiVersion: v1
kind: ServiceAccount
metadata:
  name: monitoring-sa
  namespace: production
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: monitoring-role
rules:
- apiGroups: [""]
  resources: ["pods", "nodes", "services", "endpoints"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["apps"]
  resources: ["deployments", "statefulsets", "daemonsets"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: monitoring-binding
subjects:
- kind: ServiceAccount
  name: monitoring-sa
  namespace: production
roleRef:
  kind: ClusterRole
  name: monitoring-role
  apiGroup: rbac.authorization.k8s.io
```

## 5.4 策略对比

| 维度 | 独立 SA | 共享 SA | 分层 SA |
|------|---------|---------|---------|
| **安全性** | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ |
| **管理成本** | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| **审计能力** | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ |
| **灵活性** | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ |
| **适用环境** | 生产 | 开发/测试 | 生产大型 |
| **团队规模** | 不限 | 小团队 | 大团队 |

## 5.5 实战场景

### 场景一：微服务架构（独立 SA）

```text
Namespace: ecommerce
├── frontend-sa     → 前端服务（只读 ConfigMap）
├── product-sa     → 商品服务（读写 Pod）
├── order-sa        → 订单服务（读写 Pod、Secret）
├── payment-sa      → 支付服务（只读写特定 Secret）
└── notification-sa → 通知服务（只读 Pod）
```

每个微服务有独立的 SA，权限完全隔离。即使订单服务被攻破，攻击者也无法访问支付服务的 Secret。

### 场景二：单体应用拆分（共享 SA）

```text
Namespace: legacy-app
├── legacy-sa → web Pod
├── legacy-sa → worker Pod
└── legacy-sa → cron Pod
```

对于正在重构中的单体应用，可以先用共享 SA 简化管理，重构完成后再拆分独立 SA。

### 场景三：多租户系统（分层 SA）

```text
Namespace: multi-tenant
├── tenant-common-sa  → 公共资源访问
├── tenant-a-sa      → 租户 A 专用
├── tenant-b-sa      → 租户 B 专用
└── tenant-admin-sa  → 管理员操作
```

> 💡 **实践建议**：生产环境坚持一个应用一个 SA。开发环境可以用 default SA 或团队共享 SA 降低管理成本。不要怕 SA 多——SA 是轻量级资源，创建和维护成本很低。

---

# Block 6：禁用自动挂载 Token

**不是每个 Pod 都需要访问 K8s API。** 如果你的应用只是提供 HTTP 服务，不操作集群资源，自动挂载的 Token 就是安全隐患——一旦 Pod 被攻破，攻击者可以拿着 Token 去探测集群。

K8s 提供了两种级别的禁用方式：

## 6.1 SA 级别禁用

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: my-app-sa
  namespace: demo
automountServiceAccountToken: false   # 该 SA 的所有 Pod 都不挂载 Token
```

**影响范围：** 所有使用这个 SA 的 Pod 都不会挂载 Token

**适用场景：** 某个 SA 完全不需要访问 API（如纯前端应用）

## 6.2 Pod 级别禁用（优先级更高）

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
spec:
  serviceAccountName: my-app-sa
  automountServiceAccountToken: false   # 这个 Pod 不挂载 Token
  containers:
  - name: app
    image: nginx
```

**优先级：** Pod 级别的设置会覆盖 SA 级别的设置

**适用场景：** 个别 Pod 不需要 Token，但同一 SA 的其他 Pod 需要

## 6.3 验证 Token 没有挂载

```bash
# 创建禁用 Token 的 Pod
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: no-token-pod
  namespace: demo
spec:
  automountServiceAccountToken: false
  containers:
  - name: nginx
    image: nginx
EOF

# 验证
kubectl exec -it no-token-pod -n demo -- ls /var/run/secrets/kubernetes.io/serviceaccount/
ls: cannot access '/var/run/secrets/kubernetes.io/serviceaccount/': No such file or directory
```

## 6.4 需要禁用 Token 的场景

| 场景 | 说明 |
|------|------|
| **纯 Web 前端** | Nginx、Apache 等静态服务 |
| **无状态应用** | 不操作集群资源的业务应用 |
| **第三方应用** | 无法信任的应用 |
| **高安全要求** | 金融、医疗等合规要求高的场景 |

## 6.5 需要 Token 的场景

| 场景 | 说明 |
|------|------|
| **Operator** | 需要 CRD 操作权限 |
| **CI/CD 工具** | Jenkins、GitLab Runner 等 |
| **监控 Agent** | Prometheus、Datadog Agent 等 |
| **日志收集** | Fluentd、Filebeat 等 |
| **任务调度** | CronJob、Airflow 等 |

> ⚠️ **生产环境建议**：对所有不需要访问 K8s API 的 Pod 禁用 Token 自动挂载。这是 CIS Kubernetes Benchmark 的推荐项。

---

# Block 7：生产环境最佳实践

## 7.1 ServiceAccount 命名规范

**推荐的命名规范：**

```yaml
# 格式：{app-name}-{component}[-sa]
metadata:
  name: frontend-web-sa          # frontend 应用的 web 组件
  name: backend-api-sa           # backend 应用的 api 组件
  name: worker-job-sa            # worker 任务的 job 组件
  name: monitoring-prometheus-sa  # 监控系统的 prometheus 组件
```

**命名规范对比：**

| ❌ 不推荐 | ✅ 推荐 | 原因 |
|----------|--------|------|
| `sa1` | `frontend-sa` | 语义化，易于理解 |
| `app-service-account` | `app-sa` | 过长，`-sa` 后缀足够 |
| `MyAppSa` | `myapp-sa` | K8s 推荐小写 |
| `123-app` | `app-123` | 不以数字开头 |

## 7.2 RBAC 权限设计原则

**最小权限原则：**

```yaml
# ❌ 过度授权
rules:
- apiGroups: ["*"]
  resources: ["*"]
  verbs: ["*"]

# ✅ 精确授权
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list"]
  resourceNames: ["app-config"]  # 限定到特定资源名
```

**权限分级：**

| 级别 | 权限范围 | 适用场景 |
|------|---------|---------|
| **只读** | get, list, watch | 监控、日志 |
| **读写** | get, list, watch, create, update, patch | 一般应用 |
| **管理** | 所有动词 | 管理工具 |
| **删除** | delete, deletecollection | 清理任务 |

## 7.3 Secret 管理与 ServiceAccount

### imagePullSecrets 挂载到 ServiceAccount

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app-sa
  namespace: production
imagePullSecrets:
- name: docker-registry-secret   # 所有使用这个 SA 的 Pod 都能拉取私有镜像
```

**优势：**
- 不需要在每个 Pod 中指定 imagePullSecrets
- 统一管理镜像拉取凭证

## 7.4 多环境 ServiceAccount 管理策略

### 策略一：命名空间隔离

```text
dev-namespace    → dev-sa（开发权限）
staging-namespace → staging-sa（测试权限）
prod-namespace   → prod-sa（生产权限）
```

### 策略二：标签区分

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app-sa
  namespace: production
  labels:
    env: production
    team: backend
    tier: application
    cost-center: "12345"
```

### 策略三：Kustomize 管理

```yaml
# base/serviceaccount.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app-sa

---
# overlays/dev/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: dev
commonLabels:
  env: dev
resources:
- ../../base

---
# overlays/production/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: production
commonLabels:
  env: production
resources:
- ../../base
```

---

# Block 8：常见踩坑与解决方案

## 坑 1：忘了指定 SA，默认用了 default

**现象：**

```yaml
# ❌ 忘了写 serviceAccountName
apiVersion: v1
kind: Pod
metadata:
  name: my-app
spec:
  # serviceAccountName: my-app-sa  # 忘了指定
  containers:
  - name: app
    image: my-app
```

Pod 运行后报权限错误：
```text
Error: pods is forbidden: User "system:serviceaccount:default:default" cannot list pods at cluster scope
```

**原因：** 没有指定 serviceAccountName 时，Pod 自动使用 default SA

**排查方式：**

```bash
# 检查 Pod 使用的 SA
kubectl get pod <name> -o jsonpath='{.spec.serviceAccountName}'
default    # 如果是 default，检查是不是你忘了指定

# 检查 default SA 的权限
kubectl get rolebinding -o json | grep -A 10 "default"
```

**解决方案：**

```yaml
# ✅ 显式指定 SA
apiVersion: v1
kind: Pod
metadata:
  name: my-app
spec:
  serviceAccountName: my-app-sa   # 显式指定
  containers:
  - name: app
    image: my-app
```

**最佳实践：**
- 生产环境始终显式指定 serviceAccountName
- 不要依赖 default SA，即使它有足够权限
- 为每个应用创建专用 SA

## 坑 2：Bound Token 过期导致请求失败

**现象：**

应用运行一段时间后开始报错：
```text
Error: 401 Unauthorized
```

重启 Pod 后又正常了。

**原因：**

1.24+ 的 Bound Token 有过期时间。如果应用把 Token 缓存在内存里，就会用到过期的旧 Token。

**❌ 错误做法：**

```python
# Python：启动时读一次 Token 就缓存
import os

TOKEN = open('/var/run/secrets/kubernetes.io/serviceaccount/token').read()
# 这个 token 可能在 1 小时后过期

def make_request():
    headers = {'Authorization': f'Bearer {TOKEN}'}
    # 1 小时后 TOKEN 过期，请求失败
    requests.get('https://kubernetes.default.svc/api/v1/pods', headers=headers)
```

**✅ 正确做法：**

```python
# 每次请求时重新读取 Token 文件
def get_token():
    with open('/var/run/secrets/kubernetes.io/serviceaccount/token') as f:
        return f.read()

def make_request():
    token = get_token()  # 每次重新读取
    headers = {'Authorization': f'Bearer {token}'}
    requests.get('https://kubernetes.default.svc/api/v1/pods', headers=headers)
```

**或者使用标准客户端库（自动处理）：**

```python
from kubernetes import config, client

# 标准库会自动处理 Token 刷新
config.load_incluster_config()
v1 = client.CoreV1Api()

# 自动使用最新的 Token，无需手动管理
pods = v1.list_namespaced_pod(namespace="default")
```

**排查命令：**

```bash
# 检查 Token 是否过期
kubectl exec -it <pod> -- cat /var/run/secrets/kubernetes.io/serviceaccount/token | jwt decode
```

## 坑 3：跨 namespace 引用 ServiceAccount

**现象：**

```yaml
# ❌ 错误：在 prod namespace 的 Pod 引用 dev namespace 的 SA
apiVersion: v1
kind: Pod
metadata:
  namespace: prod
spec:
  serviceAccountName: dev-sa  # K8s 只会在 prod namespace 找 dev-sa
```

错误信息：
```text
Error: serviceaccounts "dev-sa" not found
```

**原因：** ServiceAccount 是 namespace 级别的资源，**不能跨 namespace 引用**

**❌ RoleBinding 里的跨 namespace 引用也不行：**

```yaml
# RoleBinding 在 demo namespace，subjects 不能引用其他 ns 的 SA
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: my-binding
  namespace: demo
subjects:
- kind: ServiceAccount
  name: my-sa
  namespace: other-ns   # ❌ 不会生效
roleRef:
  kind: Role
  name: my-role
  apiGroup: rbac.authorization.k8s.io
```

**✅ 正确做法：**

```yaml
# 每个 namespace 都创建所需的 SA
---
# dev namespace
apiVersion: v1
kind: ServiceAccount
metadata:
  name: my-sa
  namespace: dev
---
# prod namespace
apiVersion: v1
kind: ServiceAccount
metadata:
  name: my-sa
  namespace: prod
```

**例外：** ClusterRoleBinding 可以跨 namespace 引用 SA

```yaml
# ✅ ClusterRoleBinding 可以跨 namespace
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: my-binding
subjects:
- kind: ServiceAccount
  name: my-sa
  namespace: dev        # 可以引用任何 namespace 的 SA
roleRef:
  kind: ClusterRole
  name: my-role
  apiGroup: rbac.authorization.k8s.io
```

## 坑 4：删除 SA 但 Pod 还在跑

**现象：**

```bash
kubectl delete sa my-app-sa -n demo
# Pod 继续运行，但：
# - 已挂载的 Token 最终过期后无法刷新
# - 新的 API 请求会被拒绝（403）
# - Pod 不会重启，只是悄悄失败
```

**错误信息：**

```text
Error: User "system:serviceaccount:demo:my-app-sa" cannot get pods
```

**原因：** 删除 SA 后，使用该 SA 的 Pod 不会自动终止

**✅ 正确操作顺序：**

```bash
# 1. 先创建新 SA
kubectl apply -f new-sa.yaml

# 2. 更新 Pod 配置，切换到新 SA
kubectl patch deployment my-app -p '{"spec":{"template":{"spec":{"serviceAccountName":"new-sa"}}}}'

# 3. 滚动重启，确认新 SA 正常工作
kubectl rollout status deployment my-app

# 4. 确认没有其他资源使用旧 SA
kubectl get all,bindings -o json | grep my-app-sa

# 5. 最后删除旧 SA
kubectl delete sa my-app-sa
```

## 坑 5：ServiceAccount 与 ImagePullSecrets 混淆

**现象：**

```yaml
# ❌ 错误：把 imagePullSecrets 放到了 ServiceAccount 的位置
apiVersion: v1
kind: Pod
spec:
  imagePullSecrets:
  - name: registry-secret
  serviceAccountName: registry-secret  # 这不是 imagePullSecret
  containers:
  - name: app
    image: private-registry.com/my-app:v1
```

**原因：** ServiceAccount 和 imagePullSecrets 是两个不同的概念

**区别：**

| 概念 | 用途 | 位置 |
|------|------|------|
| **ServiceAccount** | Pod 访问 K8s API 的身份 | `spec.serviceAccountName` |
| **imagePullSecrets** | 拉取私有镜像的凭证 | `spec.imagePullSecrets` 或 `ServiceAccount.imagePullSecrets` |

**✅ 正确做法：**

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app-sa
imagePullSecrets:              # 在 SA 上设置 imagePullSecrets
- name: registry-secret
---
apiVersion: v1
kind: Pod
spec:
  serviceAccountName: app-sa    # 使用 SA（自动继承 imagePullSecrets）
  containers:
  - name: app
    image: private-registry.com/my-app:v1
```

## 坑 6：Token 权限过大

**现象：**

```yaml
# ❌ 给 SA 过大的权限
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: app-admin
subjects:
- kind: ServiceAccount
  name: app-sa
  namespace: default
roleRef:
  kind: ClusterRole
  name: cluster-admin     # ⚠️ 给了 cluster-admin 权限
  apiGroup: rbac.authorization.k8s.io
```

**风险：** 如果这个 Pod 被攻破，攻击者获得集群管理员权限

**✅ 正确做法：**

```yaml
# 只给应用需要的最小权限
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: app-role
  namespace: default
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list"]
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: app-binding
  namespace: default
subjects:
- kind: ServiceAccount
  name: app-sa
  namespace: default
roleRef:
  kind: Role
  name: app-role
  apiGroup: rbac.authorization.k8s.io
```

---

# 最佳实践清单

## 开发环境

| # | 实践 | 说明 |
|---|------|------|
| 1 | 可以使用 default SA | 简化开发流程 |
| 2 | 不需要访问 API 时禁用 Token | 降低安全风险 |
| 3 | 显式指定 SA（即使使用 default） | 便于迁移到生产 |
| 4 | 使用共享 SA 给同类应用 | 减少配置 |

## 生产环境

| # | 实践 | 说明 |
|---|------|------|
| 1 | **每个应用独立 SA** | 权限隔离、审计清晰 |
| 2 | **显式指定 serviceAccountName** | 不依赖 default |
| 3 | **遵循最小权限原则** | 只给必需的权限 |
| 4 | **禁用不需要的 Token 挂载** | `automountServiceAccountToken: false` |
| 5 | **使用 Bound Token（1.24+）** | 自动过期、更安全 |
| 6 | **不要在应用中缓存 Token** | 每次从文件读取 |
| 7 | **定期审查 SA 权限** | 移除不再需要的权限 |
| 8 | **为 SA 添加标签** | 便于管理和查询 |
| 9 | **使用 Kustomize/Helm 管理** | 多环境配置 |
| 10 | **监控 SA 使用情况** | 发现异常使用 |

## 安全加固

| # | 实践 | 说明 |
|---|------|------|
| 1 | **启用 RBAC** | 强制权限控制 |
| 2 | **禁止 ServiceAccount 使用 cluster-admin** | 最高权限保护 |
| 3 | **启用审计日志** | 记录所有操作 |
| 4 | **定期轮换密钥** | 降低泄露风险 |
| 5 | **使用 external-secret-operator** | 敏感信息外部管理 |
| 6 | **NetworkPolicy 限制 Pod 通信** | 网络层隔离 |

---

# 核心知识点回顾

## ServiceAccount 核心概念

| 知识点 | 说明 |
|--------|------|
| **定义** | Pod 在 K8s 集群中的身份标识 |
| **级别** | Namespace 级别资源 |
| **默认 SA** | 每个 ns 自动创建 default SA |
| **与 User Account 区别** | ServiceAccount 给 Pod 用，User Account 给人用 |

## Token 机制

| 知识点 | 1.24 之前 | 1.24+ |
|--------|-----------|-------|
| **存储方式** | Secret（静态） | TokenRequest API（动态） |
| **有效期** | 永久 | 短期（默认 1h） |
| **刷新机制** | 不支持 | 自动刷新 |
| **JWT 字段** | iss, sub, kubernetes.io | + aud, exp, jti |
| **受众限制** | 无 | 有 aud 字段 |

## 使用方式

| 场景 | 配置 |
|------|------|
| **创建 SA** | `kubectl create sa` 或 YAML |
| **Pod 指定 SA** | `spec.serviceAccountName` |
| **禁用 Token** | `automountServiceAccountToken: false` |
| **绑定权限** | RoleBinding/ClusterRoleBinding |
| **镜像凭证** | `ServiceAccount.imagePullSecrets` |

## 最佳实践

| 实践 | 说明 |
|------|------|
| **一个应用一个 SA** | 生产环境推荐 |
| **最小权限** | 只给必需权限 |
| **禁用不需要的 Token** | 降低攻击面 |
| **不要缓存 Token** | 每次从文件读取 |
| **审查权限** | 定期检查和清理 |

## 记忆口诀

> **ServiceAccount 是 Pod 身份，namespace 级别看分明。**
> **Token 自动挂载入容器，三个文件要记清。**
> **ca.crt 验证服务器，namespace 标明环境，token 访证是核心。**
> **1.24 之前静态存，Secret 里面永不过。**
> **1.24 之后动态生，Bound Token 更安全。**
> **短寿命、可刷新，audience 限制适用范围。**
> **生产环境独立 SA，最小权限记心间。**
> **不需要就禁用挂载，安全合规两不误。**
> **RBAC 绑定授予权力，审计日志看操作。**
> **Token 不要内存缓存，文件读取才新鲜。**
> **跨 namespace 引用不行，同名不同域是坑。**
> **删除 SA 先移引用，滚动重启再删除。**

---

# 下篇预告

身份和权限（RBAC + ServiceAccount）搞定了，但 Kubernetes 默认的网络模型是**全通的**——任何 Pod 可以访问任何 Pod，这安全吗？

想象一下，你的公司大楼里没有任何门禁：
- 任何员工可以进入任何办公室
- 外部访客可以随意走动
- 财务室的服务器谁都能连

这在生产环境是不可接受的。我们需要网络隔离：
- 前端应用只能访问后端应用，不能直接访问数据库
- 不同租户的 Pod 互相隔离
- 外部流量只能通过 Ingress 进入

这就引出了 Kubernetes 的网络安全策略——**NetworkPolicy**。

NetworkPolicy 是 K8s 的"网络防火墙"：
- 定义 Pod 之间的通信规则
- 控制 ingress（入站）和 egress（出站）流量
- 实现微服务的网络隔离

下一篇，我们深入聊聊 **NetworkPolicy**——让 Pod 之间的流量可控。

---

*📚 本系列所有文章代码示例均可在 GitHub 仓库找到：[k8s-learning](https://github.com/example/k8s-learning)*

*💬 有疑问？欢迎在评论区讨论！*


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

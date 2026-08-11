# 从零开始学 Kubernetes（十二）：ConfigMap 与 Secret——配置管理双剑客

> 前情回顾：上一篇我们聊了 **DaemonSet**——那个确保每个节点上都运行一个 Pod 副本的「物业巡逻员」。日志收集、监控 Agent、CNI 插件，这些节点级守护进程都靠它来管理。我们深入了解了它的调度机制、节点选择、更新策略以及生产实战中的最佳实践。

今天，我们要聊一个更贴近每个应用的话题——**配置管理**。

无论你的应用多简单，总有一些「不写在代码里，但在运行时需要」的信息：数据库连接串、API 密钥、超时时间、功能开关……这些东西怎么管理？写到代码里？太蠢了。写死在镜像里？更蠢。那该怎么办？

这就引出了 Kubernetes 配置管理的**双剑客**——**ConfigMap** 和 **Secret**。

---

## 为什么要学 ConfigMap 和 Secret？

想象一下，你开了一家连锁奶茶店。

每家分店的制作工艺完全一样——同样的配方、同样的流程、同样的设备。但是，每家分店的**运营参数**不同：这家在商场里，营业时间是 10:00-22:00；那家在写字楼旁边，营业时间是 07:00-20:00；还有一家在景区，价格区间都不一样。

如果把营业时间和价格写死在「制作工艺手册」（代码）里，每次调整就要重新印刷所有手册——这就是**硬编码的痛**。

聪明的做法是：制作工艺手册只写流程，至于营业时间、价格这些**可变参数**，单独写在一张**配置卡片**上，插到每家分店的公告栏里。要调整？换张卡片就行，手册一个字都不用改。

- **ConfigMap** 就是那张「公开的配置卡片」——存储非敏感的配置信息；
- **Secret** 就是那张「锁在保险柜里的配置卡片」——存储密码、密钥等敏感信息。

这就是 K8s 配置管理的核心哲学：**配置与代码分离，敏感与非敏感分离**。

---

# Block 1：为什么需要配置管理？

## 1.1 12-Factor App 的第三条法则

Heroku 提出的 [Twelve-Factor App](https://12factor.net/) 方法论，第三条是：

> **III. 配置（Config）：将配置存储在环境变量中。**

12-Factor App 认为，配置应该**严格分离于代码**。代码在各种环境中保持完全一致，唯一的区别就是配置不同。

什么算「配置」？以下这些都算：

- 数据库连接地址和端口
- 第三方服务的 API Key（如 Stripe、SendGrid）
- 日志级别（DEBUG / INFO / WARN / ERROR）
- 功能开关（Feature Flag）
- 超时时间、重试次数
- 外部服务的 URL
- 环境名称（dev / staging / prod）

注意一个关键区分：**应用是否在开源**。如果你的代码会公开（比如开源项目），那配置中一定包含不能暴露的密钥，这就更需要分离了。

## 1.2 硬编码配置的痛点

如果你还不太理解「配置与代码分离」有多重要，让我们看看硬编码会带来什么灾难：

**痛点一：环境不可移植**

```python
# 硬编码的噩梦
DB_HOST = "192.168.1.100"
DB_PASSWORD = "P@ssw0rd123!"
REDIS_URL = "redis://10.0.0.5:6379"
```

这段代码在开发环境能用，到测试环境呢？数据库地址不一样。到生产环境呢？密码不一样。每次切环境都要改代码、重新编译、重新打镜像？

**痛点二：密钥泄露风险**

密码写死在代码里，一旦代码仓库被泄露（比如不小心把私有仓库设成了 public），所有密钥瞬间暴露。旋转密钥意味着改代码、重新部署，成本极高。

**痛点三：无法动态调整**

想临时开个 DEBUG 日志排查问题？改代码、打镜像、推仓库、重启 Pod……等搞完半天过去了，问题早就没了。

**痛点四：多环境不一致**

开发改了代码，忘了同步修改测试环境的配置，结果测试环境和生产环境的行为不一致。Bug 在测试环境无法复现，到生产环境就爆雷。

## 1.3 Kubernetes 的配置管理哲学

K8s 对配置管理的思路可以总结为**三层分离**：

```text
┌──────────────────────────────────────────────────┐
│                    容器镜像                        │
│         （代码 + 运行时，不可变）                    │
│                                                    │
│  同一个镜像跑遍 dev / staging / prod                │
└────────────────────┬─────────────────────────────┘
                     │
          ┌──────────┴──────────┐
          │                     │
          ▼                     ▼
┌──────────────────┐   ┌──────────────────┐
│     ConfigMap     │   │      Secret       │
│  （非敏感配置）     │   │   （敏感配置）      │
│                    │   │                    │
│  日志级别           │   │  数据库密码         │
│  超时时间           │   │  API Key           │
│  功能开关           │   │  TLS 证书          │
│  Nginx 配置文件     │   │  Docker Registry   │
│                    │   │  登录凭证           │
└────────┬───────────┘   └────────┬───────────┘
         │                        │
         └───────────┬────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────────┐
│                     Pod                           │
│        通过环境变量 / Volume 挂载获取配置           │
└──────────────────────────────────────────────────┘
```

核心理念：
1. **镜像不可变**——同一个镜像跑遍所有环境
2. **配置外置**——配置不打进镜像，运行时注入
3. **敏感隔离**——非敏感配置放 ConfigMap，敏感配置放 Secret

这样做的最大好处是：**开发、测试、生产用完全相同的镜像，唯一不同的是启动时注入的配置**。这大大降低了环境差异导致的 Bug。

---

# Block 2：ConfigMap 详解

## 2.1 ConfigMap 是什么？

ConfigMap 是 Kubernetes 中用于**存储非敏感配置数据**的 API 对象。

它的核心特征：

| 特征 | 说明 |
|------|------|
| **键值对存储** | 以 key-value 形式存储配置 |
| **命名空间级别** | 只能在同一 namespace 内被 Pod 引用 |
| **大小限制 1MB** | （etcd 的默认限制） |
| **明文存储** | 数据不加密，任何有读权限的人都能看到 |
| **可热更新** | 通过 Volume 挂载时可以自动更新 |
| **多种数据格式** | 支持单行字符串、多行文本、完整文件内容 |

> 💡 **记住一句话**：ConfigMap 是 K8s 的「配置抽屉」——你的应用需要什么配置，往这个抽屉里放就行。

## 2.2 创建 ConfigMap 的三种方式

### 方式一：kubectl create from-literal（命令行字面量）

最快速的方式，适合简单的键值对：

```bash
# 创建单个键值对
kubectl create configmap app-config \
  --from-literal=LOG_LEVEL=debug

# 创建多个键值对
kubectl create configmap app-config \
  --from-literal=LOG_LEVEL=debug \
  --from-literal=MAX_CONNECTIONS=100 \
  --from-literal=TIMEOUT=30
```

验证：

```bash
kubectl get configmap app-config -o yaml
```

输出：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: default
data:
  LOG_LEVEL: debug
  MAX_CONNECTIONS: "100"
  TIMEOUT: "30"
```

> ⚠️ 注意：`--from-literal` 创建的值会被自动转为字符串。数字 `100` 会变成 `"100"`。

### 方式二：kubectl create from-file（从文件创建）

适合从现有配置文件创建 ConfigMap：

```bash
# 假设你有一个 nginx 配置文件
cat > nginx.conf << 'EOF'
server {
    listen 80;
    server_name localhost;
    
    location / {
        root /usr/share/nginx/html;
        index index.html;
    }
}
EOF

# 从文件创建 ConfigMap
kubectl create configmap nginx-config --from-file=nginx.conf

# 也可以指定 key 名
kubectl create configmap nginx-config --from-file=custom-nginx.conf=nginx.conf

# 从整个目录创建（每个文件都会成为一个 key）
kubectl create configmap app-config --from-file=./config/
```

从文件创建时，ConfigMap 的结构是这样的：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: nginx-config
data:
  nginx.conf: |          # key 是文件名
    server {             # value 是文件内容
        listen 80;
        server_name localhost;
        
        location / {
            root /usr/share/nginx/html;
            index index.html;
        }
    }
```

### 方式三：YAML 声明式创建（推荐用于生产）

最可控、可版本管理的方式：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: default
  labels:
    app: my-app
data:
  # 简单键值对
  LOG_LEVEL: "info"
  MAX_CONNECTIONS: "100"
  TIMEOUT: "30"
  
  # 多行文本
  application.properties: |
    server.port=8080
    spring.datasource.url=jdbc:mysql://mysql:3306/mydb
    spring.datasource.driver-class-name=com.mysql.cj.jdbc.Driver
    management.endpoints.web.exposure.include=health,info,metrics
  
  # JSON 格式配置
  feature-flags.json: |
    {
      "new_dashboard": true,
      "dark_mode": false,
      "max_upload_size": "10MB"
    }
```

> 💡 **最佳实践**：生产环境强烈推荐用 YAML 声明式创建，配合 Git 版本管理。`kubectl create` 适合临时测试，YAML 才是 Infrastructure as Code 的正确姿势。

## 2.3 ConfigMap 的数据类型

ConfigMap 支持两种数据字段：`data` 和 `binaryData`。

### `data`：文本数据

```yaml
data:
  # 单行字符串
  DATABASE_HOST: "mysql.default.svc.cluster.local"
  
  # 多行字符串（使用 | 保留换行）
  nginx.conf: |
    server {
        listen 80;
        location / {
            proxy_pass http://backend:8080;
        }
    }
  
  # 多行字符串（使用 > 折叠换行为空格）
  message: >
    Hello
    World
    Kubernetes
  # 结果：Hello World Kubernetes
```

### `binaryData`：二进制数据

```yaml
binaryData:
  # 值是 base64 编码的二进制数据
  certificate.pfx: "MIIFGgIBAzCCB..."
```

`binaryData` 使用 base64 编码存储二进制内容。不过实际上，大部分二进制配置场景更适合用 Secret。

## 2.4 在 Pod 中使用 ConfigMap 的 4 种方式

这是本篇最核心的部分——ConfigMap 创建好了，怎么让 Pod 用上它？

### 方式一：环境变量（单个值注入 valueFrom）

把 ConfigMap 的某个 key 作为环境变量注入 Pod：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app-pod
spec:
  containers:
  - name: app
    image: my-app:v1
    env:
    - name: LOG_LEVEL              # 环境变量名
      valueFrom:
        configMapKeyRef:
          name: app-config          # ConfigMap 名称
          key: LOG_LEVEL            # ConfigMap 中的 key
    - name: MAX_CONNECTIONS
      valueFrom:
        configMapKeyRef:
          name: app-config
          key: MAX_CONNECTIONS
          optional: true            # 可选：如果 key 不存在，不报错
```

这种方式适合**少量、明确的配置项**。如果你有 50 个环境变量要注入，一个一个写就太痛苦了。

### 方式二：环境变量（批量注入 envFrom）

一次性把 ConfigMap 的所有 key 注入为环境变量：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app-pod
spec:
  containers:
  - name: app
    image: my-app:v1
    envFrom:
    - configMapRef:
        name: app-config            # 把所有 key 注入为环境变量
        prefix: APP_                # 可选：给所有环境变量加前缀
```

如果 ConfigMap 中有 `LOG_LEVEL=debug`，那么容器中的环境变量就是 `APP_LOG_LEVEL=debug`。

> ⚠️ **注意**：`envFrom` 会把 ConfigMap 中**所有**的 key 都注入。如果 ConfigMap 里有个多行文本的 nginx.conf，它也会被当作一个环境变量注入，这通常不是你想要的。所以 `envFrom` 更适合纯键值对的 ConfigMap。

### 方式三：Volume 挂载（整个目录）

把 ConfigMap 作为 Volume 挂载到容器中，**每个 key 变成一个文件**：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: nginx-pod
spec:
  containers:
  - name: nginx
    image: nginx:1.25
    volumeMounts:
    - name: config-volume
      mountPath: /etc/nginx/conf.d    # 挂载目录
      readOnly: true
  volumes:
  - name: config-volume
    configMap:
      name: nginx-config              # 引用 ConfigMap
```

如果 ConfigMap 有两个 key：`nginx.conf` 和 `default.conf`，那么挂载后容器中的文件结构是：

```text
/etc/nginx/conf.d/
├── nginx.conf       # 来自 ConfigMap 的 nginx.conf key
└── default.conf     # 来自 ConfigMap 的 default.conf key
```

> ⚠️ **重大注意**：Volume 挂载会**覆盖挂载点原有的所有内容**！上例中 `/etc/nginx/conf.d/` 原有的文件会被全部清空，只剩下 ConfigMap 中的文件。如果你只想覆盖其中一个文件，保留其他文件，请用下面的 SubPath 方式。

### 方式四：SubPath 挂载（覆盖特定文件）

只把 ConfigMap 中的某个 key 挂载为单个文件，**不影响目录中的其他文件**：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: nginx-pod
spec:
  containers:
  - name: nginx
    image: nginx:1.25
    volumeMounts:
    - name: config-volume
      mountPath: /etc/nginx/nginx.conf    # 挂载为单个文件
      subPath: nginx.conf                  # 只取 ConfigMap 中的 nginx.conf
      readOnly: true
  volumes:
  - name: config-volume
    configMap:
      name: nginx-config
```

SubPath 的妙处在于：容器镜像中 `/etc/nginx/nginx.conf` 原本的内容会被 ConfigMap 的值替换，但 `/etc/nginx/` 目录下的其他文件（如 `mime.types`、`fastcgi_params` 等）**不受影响**。

这在很多场景下极其重要——比如你只想覆盖 Nginx 的主配置文件，但保留镜像中自带的其它配置文件。

四种方式对比：

| 方式 | 适用场景 | 热更新 | 复杂度 |
|------|---------|--------|--------|
| **env（valueFrom）** | 少量明确配置项 | ❌ 不支持 | 低 |
| **envFrom** | 大量键值对 | ❌ 不支持 | 低 |
| **Volume 挂载** | 配置文件（多行文本/完整文件） | ✅ 支持 | 中 |
| **SubPath 挂载** | 覆盖特定文件 | ❌ 不支持 | 中 |

## 2.5 ConfigMap 的热更新机制

这是 ConfigMap 最让人兴奋的特性之一——**通过 Volume 挂载的 ConfigMap 可以自动更新**！

### 热更新流程

```text
你更新了 ConfigMap             Kubelet 下一次同步周期
      │                              │
      ▼                              ▼
kubectl apply -f configmap.yaml   检测到 ConfigMap 变化
      │                              │
      └──────────────┬───────────────┘
                     │
                     ▼
              更新节点上的 Volume 文件
              （/etc/kubernetes/.../..volume/）
                     │
                     ▼
              容器内挂载的文件随之更新
                     │
                     ▼
              应用读取到新配置
```

Kubelet 会定期（默认每 60-90 秒）检查挂载的 ConfigMap 是否有更新。如果有，它会更新节点上对应的 Volume 文件，容器中的文件也会随之变化。

> 💡 注意：这是 Kubelet 的同步周期决定的延迟，不是即时的。如果你想确认更新是否生效，可以进容器 `cat` 对应文件查看。

### 一个热更新实验

创建 ConfigMap：

```bash
kubectl create configmap hot-update-test \
  --from-literal=MESSAGE=Hello-v1
```

创建 Pod 挂载这个 ConfigMap：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hot-update-pod
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "while true; do cat /config/MESSAGE; sleep 5; done"]
    volumeMounts:
    - name: config
      mountPath: /config
      readOnly: true
  volumes:
  - name: config
    configMap:
      name: hot-update-test
```

查看初始输出：

```bash
kubectl logs hot-update-pod
# 输出：Hello-v1
```

更新 ConfigMap：

```bash
kubectl patch configmap hot-update-test \
  -p '{"data":{"MESSAGE":"Hello-v2"}}'
```

等待约 60-90 秒后再次查看日志：

```bash
kubectl logs hot-update-pod
# 输出：Hello-v2
```

### 热更新的注意事项

**注意一：环境变量不会热更新**

通过 `env` 或 `envFrom` 注入的环境变量是**在 Pod 启动时一次性写入**的，ConfigMap 更新后，已经运行的 Pod 的环境变量**不会改变**。

```text
ConfigMap 更新方式 vs 热更新支持：

┌──────────────┬──────────────┬─────────────────┐
│   注入方式    │   热更新？    │     原因         │
├──────────────┼──────────────┼─────────────────┤
│ env          │     ❌        │ 进程启动时写入   │
│ envFrom      │     ❌        │ 进程启动时写入   │
│ Volume 挂载   │     ✅        │ Kubelet 定期同步 │
│ SubPath 挂载  │     ❌        │ SubPath 是快照   │
└──────────────┴──────────────┴─────────────────┘
```

**注意二：应用层需要感知文件变化**

ConfigMap 热更新只是更新了文件内容，你的应用还需要**重新读取文件**才能生效。

- **Nginx**：需要 `nginx -s reload` 重新加载配置。可以配合 [Reloader](https://github.com/stakater/Reloader) 等工具自动重启。
- **Spring Boot**：默认不会重新读取配置。需要配合 Spring Cloud Kubernetes 等方案。
- **Go 应用**：可以用 `fsnotify` 库监听文件变化。

**注意三：Deployment 不会自动重启 Pod**

ConfigMap 更新后，Deployment 管理的 Pod **不会自动重启**。要让配置生效，通常需要：

```bash
# 方式一：手动重启 Pod（删除让 ReplicaSet 重建）
kubectl rollout restart deployment my-app

# 方式二：使用 Reloader 等 Operator 自动重启
# https://github.com/stakater/Reloader
```

---

# Block 3：Secret 详解

## 3.1 Secret 是什么？

Secret 是 Kubernetes 中用于**存储敏感信息**的 API 对象。它和 ConfigMap 的结构非常相似，但在安全性上有本质区别。

核心特征：

| 特征 | 说明 |
|------|------|
| **Base64 编码** | 数据以 base64 编码存储（⚠️ 不是加密！） |
| **大小限制 1MB** | 和 ConfigMap 一样 |
| **可加密存储** | 配合 etcd 加密，实现 at-rest encryption |
| **分发更安全** | Secret 只被发送到运行使用该 Secret 的 Pod 的节点 |
| **内存存储（可选）** | 可通过 `tmpfs` 存储在内存中，不写磁盘 |
| **命名空间级别** | 和 ConfigMap 一样，只能在同一 namespace 内使用 |

> 💡 **一句话理解**：Secret 就是「加了安全措施的 ConfigMap」——功能类似，但多了一层保护。

## 3.2 Secret 的数据类型

Secret 支持多种 `type`，每种类型对应不同的用途：

| 类型 | 说明 | 典型用途 |
|------|------|---------|
| **Opaque** | 通用类型，任意键值对 | 数据库密码、API Key |
| `kubernetes.io/dockerconfigjson` | Docker Registry 认证 | 拉取私有镜像 |
| `kubernetes.io/tls` | TLS 证书和私钥 | Ingress HTTPS |
| `kubernetes.io/basic-auth` | 基本认证 | 用户名+密码 |
| `kubernetes.io/ssh-auth` | SSH 认证 | Git 仓库认证 |
| `kubernetes.io/service-account-token` | SA Token | Pod 访问 K8s API |

### Opaque（最常用）

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db-secret
type: Opaque
data:
  username: YWRtaW4=           # base64("admin")
  password: UEBzc3cwcmQxMjM=  # base64("P@ssw0rd123!")
```

### kubernetes.io/dockerconfigjson（镜像拉取凭证）

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: registry-secret
type: kubernetes.io/dockerconfigjson
data:
  .dockerconfigjson: eyJhdXRocyI6eyJyZWcuY3MuY24taGFuZ3pob3Uu...  # base64 编码的 JSON
```

更方便的创建方式：

```bash
kubectl create secret docker-registry registry-secret \
  --docker-server=reg.cn-hangzhou.aliyuncs.com \
  --docker-username=myuser \
  --docker-password=mypassword \
  --docker-email=myemail@example.com
```

### kubernetes.io/tls（TLS 证书）

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: tls-secret
type: kubernetes.io/tls
data:
  tls.crt: LS0tLS1CRUdJTi...   # base64 编码的证书
  tls.key: LS0tLS1CRUdJTi...   # base64 编码的私钥
```

创建方式：

```bash
kubectl create secret tls tls-secret \
  --cert=path/to/cert.pem \
  --key=path/to/key.pem
```

## 3.3 创建 Secret 的方式

### 方式一：kubectl create secret（命令行）

```bash
# 创建 generic（Opaque）Secret
kubectl create secret generic db-secret \
  --from-literal=username=admin \
  --from-literal=password='P@ssw0rd123!'

# 从文件创建
kubectl create secret generic app-secret \
  --from-file=./secrets/api-key.txt \
  --from-file=./secrets/oauth-token.txt
```

> ⚠️ 注意：使用 `--from-literal` 时，kubectl 会自动帮你做 base64 编码。你传入的是**原始明文**。

### 方式二：YAML 声明式（需手动 base64）

```bash
# 先获取 base64 编码
echo -n 'admin' | base64
# 输出：YWRtaW4=

echo -n 'P@ssw0rd123!' | base64
# 输出: UEBzc3cwcmQxMjM=
```

然后写入 YAML：

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db-secret
type: Opaque
data:
  username: YWRtaW4=
  password: UEBzc3cwcmQxMjM=
```

> 💡 **注意 `echo -n`**：`-n` 参数去掉末尾的换行符。如果忘了 `-n`，base64 编码中会包含换行符，导致解码后多一个 `\n`，这会让很多应用行为异常。这是一个**超级常见的坑**！

### 方式三：stringData（推荐！不用手动 base64）

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db-secret
type: Opaque
stringData:            # 使用 stringData，直接写明文！
  username: admin
  password: "P@ssw0rd123!"
```

`stringData` 是一个**只写**字段。创建后，K8s 会自动将 `stringData` 的值 base64 编码并转为 `data` 字段。读取时只会看到 `data` 中的 base64 编码值。

> 💡 **强烈推荐用 `stringData`**：YAML 可读性好，不用手动算 base64，也不容易出错。Git 仓库中的 Secret YAML 虽然最终还是 base64，但至少编写时不用反复转换。

## 3.4 在 Pod 中使用 Secret

Secret 的使用方式和 ConfigMap 几乎一样，只是 API 字段名不同：

### 方式一：环境变量

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app-pod
spec:
  containers:
  - name: app
    image: my-app:v1
    env:
    - name: DB_USERNAME
      valueFrom:
        secretKeyRef:
          name: db-secret
          key: username
    - name: DB_PASSWORD
      valueFrom:
        secretKeyRef:
          name: db-secret
          key: password
          optional: true        # 如果 Secret 或 key 不存在，不阻塞 Pod 启动
```

### 方式二：Volume 挂载

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app-pod
spec:
  containers:
  - name: app
    image: my-app:v1
    volumeMounts:
    - name: secret-volume
      mountPath: /etc/secrets
      readOnly: true
  volumes:
  - name: secret-volume
    secret:
      secretName: db-secret
      defaultMode: 0400       # 文件权限：仅 owner 可读
      items:
      - key: username
        path: db_username     # 文件名映射
      - key: password
        path: db_password
```

挂载后容器中的文件结构：

```text
/etc/secrets/
├── db_username    # 内容是 admin（自动解码）
└── db_password    # 内容是 P@ssw0rd123!（自动解码）
```

> 💡 **重要**：通过 Volume 挂载 Secret 时，K8s 会**自动解码** base64，容器看到的是原始明文。而通过环境变量注入时，同样是原始明文。Base64 编码只发生在 etcd 存储层。

### 方式三：imagePullSecrets（镜像拉取凭证）

这是 Secret 的一个特殊用途——用于从私有 Docker Registry 拉取镜像时认证：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: private-app
spec:
  imagePullSecrets:               # 在这里引用 docker registry Secret
  - name: registry-secret
  containers:
  - name: app
    image: reg.cn-hangzhou.aliyuncs.com/mycompany/my-app:v1.0
```

也可以在 ServiceAccount 上设置 imagePullSecrets，这样使用该 SA 的所有 Pod 都会自动获得拉取凭证：

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app-sa
imagePullSecrets:
- name: registry-secret
```

## 3.5 Secret 的编码 vs 加密

这是关于 Secret **最大的误解**，必须单独说清楚。

### Base64 不是加密！

```text
明文：P@ssw0rd123!
  ↓ base64 编码
UEBzc3cwcmQxMjM=
  ↓ base64 解码
P@ssw0rd123!
```

Base64 是一种**编码方式**，不是加密算法。任何人拿到 base64 字符串都能瞬间解码，不需要任何密钥：

```bash
echo 'UEBzc3cwcmQxMjM=' | base64 -d
# 输出：P@ssw0rd123!
```

那为什么 K8s 要用 base64？因为 K8s API 是基于 JSON/HTTP 的，JSON 不支持直接存储二进制数据。Base64 只是把任意数据编码成 ASCII 字符串，方便通过 API 传输。

### 真正的加密：Encryption at Rest

K8s 提供了 **etcd 数据加密（Encryption at Rest）** 功能，这才是真正的加密保护。

默认情况下，Secret 在 etcd 中是**明文 + base64** 存储的。任何能访问 etcd 的人都能看到所有 Secret 的明文。启用加密后，Secret 数据会用 AES-256、RSA 或 KMS（Key Management Service）等算法加密存储。

```text
未启用加密：
你 → kubectl → API Server → etcd（base64 明文存储）

启用加密：
你 → kubectl → API Server → 加密 → etcd（密文存储）
你 → kubectl ← API Server ← 解密 ← etcd（密文存储）
```

如何启用：

1. 创建 EncryptionConfiguration 文件：

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
- resources:
  - secrets
  providers:
  - aescbc:
      keys:
      - name: key1
        secret: <base64 编码的 32 字节随机密钥>
  - identity: {}   # 兜底：允许读取未加密的数据
```

2. 修改 API Server 启动参数：

```bash
--encryption-provider-config=/etc/kubernetes/enc/encryption-config.yaml
```

> ⚠️ 启用加密后，**已有的旧 Secret 仍然是明文**。你需要重新创建所有 Secret，或者使用 `kubectl get secrets --all-namespaces -o yaml | kubectl replace -f -` 来重新加密。

## 3.6 Secret 的安全最佳实践

### 实践一：启用 Encryption at Rest

生产环境**必须**启用。这是保护 Secret 的最基础措施。

### 实践二：RBAC 权限控制

严格限制谁可以读取 Secret：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: secret-reader
  namespace: production
rules:
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get"]           # 只允许 get，不允许 list
```

> 💡 只给 `get` 权限而不给 `list` 权限——这样用户只能按名称获取特定 Secret，不能遍历所有 Secret。

### 实践三：使用外部 Secret 管理器

对于大规模生产环境，原生的 Secret 管理能力偏弱。推荐使用外部 Secret 管理工具：

| 工具 | 特点 |
|------|------|
| **External Secrets Operator** | 从 AWS Secrets Manager / GCP / Vault 同步 Secret 到 K8s |
| **HashiCorp Vault** | 专业密钥管理，动态密钥生成，租约自动过期 |
| **Sealed Secrets** | 加密 Secret，可安全存储在 Git 中 |
| **SOPS** | Mozilla 的加密文件编辑器，支持 KMS |

### 实践四：避免 Secret 泄露到日志

```yaml
# 不要这样做
command: ["sh", "-c", "echo $DB_PASSWORD && ./app"]
# 日志中会直接打印密码！

# 应该这样做
command: ["./app"]
# 让应用从环境变量读取，不要在命令行中引用
```

---

# Block 4：ConfigMap vs Secret 对比

## 4.1 全面对比表

| 维度 | ConfigMap | Secret |
|------|-----------|--------|
| **用途** | 非敏感配置 | 敏感信息 |
| **数据编码** | 明文 | Base64 编码 |
| **大小限制** | 1MB | 1MB |
| **数据类型** | `data`（字符串）+ `binaryData`（二进制） | `data`（base64）+ `stringData`（明文写入） |
| **加密存储** | ❌ 默认不支持 | ✅ 可启用 Encryption at Rest |
| **节点分发** | 通过 API Server 分发，可被缓存 | 同左，但默认不写入磁盘（tmpfs） |
| **热更新** | Volume 挂载支持 | Volume 挂载支持 |
| **环境变量** | 支持（env / envFrom） | 支持（secretKeyRef / envFrom） |
| **类型** | 无子类型 | Opaque / tls / dockerconfigjson 等 |
| **RBAC 风险** | 低（非敏感数据） | 高（需要严格权限控制） |

## 4.2 什么时候用 ConfigMap，什么时候用 Secret？

**用 ConfigMap 的场景：**
- 应用配置文件（nginx.conf、application.properties）
- 非敏感的环境变量（日志级别、超时时间）
- 功能开关（Feature Flags）
- 初始化脚本

**用 Secret 的场景：**
- 数据库密码
- API Key / Token
- TLS 证书和私钥
- Docker Registry 登录凭证
- SSH 私钥
- OAuth Client Secret

### 混合使用场景

在实际生产中，一个应用通常**同时需要 ConfigMap 和 Secret**：

```yaml
# ConfigMap 存非敏感配置
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
data:
  DB_HOST: "mysql.production.svc.cluster.local"
  DB_PORT: "3306"
  DB_NAME: "production"
  LOG_LEVEL: "info"
  MAX_CONNECTIONS: "200"
---
# Secret 存敏感配置
apiVersion: v1
kind: Secret
metadata:
  name: app-secret
type: Opaque
stringData:
  DB_USERNAME: "appuser"
  DB_PASSWORD: "SuperSecret123!"
```

Pod 中同时引用两者：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
spec:
  containers:
  - name: app
    image: my-app:v1
    envFrom:
    - configMapRef:
        name: app-config         # 非敏感配置
    - secretRef:
        name: app-secret          # 敏感配置
```

这样，容器内的环境变量是：

```text
DB_HOST=mysql.production.svc.cluster.local    # 来自 ConfigMap
DB_PORT=3306                                  # 来自 ConfigMap
DB_NAME=production                            # 来自 ConfigMap
LOG_LEVEL=info                                # 来自 ConfigMap
MAX_CONNECTIONS=200                           # 来自 ConfigMap
DB_USERNAME=appuser                           # 来自 Secret
DB_PASSWORD=SuperSecret123!                   # 来自 Secret
```

> 💡 **设计原则**：把数据库连接拆成「地址/端口/库名」放 ConfigMap，「用户名/密码」放 Secret。这样非运维人员也能查看 ConfigMap 了解连接信息，而不需要看到密码。

---

# Block 5：生产实战

## 5.1 实战一：Nginx 配置管理

Nginx 是 ConfigMap 的最佳搭档——整个配置文件都通过 ConfigMap 挂载。

```yaml
# 1. 创建 Nginx 配置的 ConfigMap
apiVersion: v1
kind: ConfigMap
metadata:
  name: nginx-config
data:
  nginx.conf: |
    worker_processes auto;
    events {
        worker_connections 1024;
    }
    http {
        upstream backend {
            server backend-svc:8080;
        }
        server {
            listen 80;
            server_name _;
            
            location / {
                proxy_pass http://backend;
                proxy_set_header Host $host;
                proxy_set_header X-Real-IP $remote_addr;
            }
            
            location /health {
                return 200 'OK';
                add_header Content-Type text/plain;
            }
        }
    }
---
# 2. 创建 Nginx Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx
spec:
  replicas: 3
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
        volumeMounts:
        - name: nginx-config
          mountPath: /etc/nginx/nginx.conf   # 挂载为单文件
          subPath: nginx.conf                 # 用 subPath 避免覆盖整个目录
          readOnly: true
        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 256Mi
        livenessProbe:
          httpGet:
            path: /health
            port: 80
          initialDelaySeconds: 10
          periodSeconds: 10
      volumes:
      - name: nginx-config
        configMap:
          name: nginx-config
```

**要点说明：**
1. 使用 `subPath` 挂载，避免覆盖 Nginx 镜像中 `/etc/nginx/` 下的其他文件
2. ConfigMap 修改后，需要 `kubectl rollout restart deployment nginx` 让 Pod 重新加载
3. 或者配合 [nginx-reloader](https://github.com/nginxinc/nginx-ingress-controller) 实现自动重载

## 5.2 实战二：MySQL 配置（ConfigMap + Secret 协同）

```yaml
# 1. ConfigMap 存 MySQL 配置
apiVersion: v1
kind: ConfigMap
metadata:
  name: mysql-config
data:
  my.cnf: |
    [mysqld]
    port = 3306
    max_connections = 500
    innodb_buffer_pool_size = 1G
    character-set-server = utf8mb4
    collation-server = utf8mb4_unicode_ci
    slow_query_log = 1
    long_query_time = 2
    log_bin = mysql-bin
    binlog_format = ROW
    server-id = 1
---
# 2. Secret 存 MySQL 密码
apiVersion: v1
kind: Secret
metadata:
  name: mysql-secret
type: Opaque
stringData:
  MYSQL_ROOT_PASSWORD: "RootPass123!"
  MYSQL_USER: "appuser"
  MYSQL_PASSWORD: "AppPass456!"
---
# 3. StatefulSet 部署 MySQL
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: mysql
spec:
  serviceName: mysql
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
        env:
        - name: MYSQL_ROOT_PASSWORD
          valueFrom:
            secretKeyRef:
              name: mysql-secret
              key: MYSQL_ROOT_PASSWORD
        - name: MYSQL_USER
          valueFrom:
            secretKeyRef:
              name: mysql-secret
              key: MYSQL_USER
        - name: MYSQL_PASSWORD
          valueFrom:
            secretKeyRef:
              name: mysql-secret
              key: MYSQL_PASSWORD
        volumeMounts:
        - name: mysql-config
          mountPath: /etc/mysql/conf.d/my.cnf
          subPath: my.cnf
        - name: mysql-data
          mountPath: /var/lib/mysql
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 2000m
            memory: 4Gi
      volumes:
      - name: mysql-config
        configMap:
          name: mysql-config
      - name: mysql-data
        persistentVolumeClaim:
          claimName: mysql-pvc
```

## 5.3 实战三：多环境配置管理（dev / staging / prod）

多环境配置管理是生产中的高频需求。核心思路是：**同一个 Deployment 模板，配合不同的 ConfigMap 和 Secret**。

### 方案一：命名空间隔离

每个环境使用独立的命名空间，配置对象同名：

```text
namespace: dev
├── ConfigMap: app-config (LOG_LEVEL=debug, DB_HOST=mysql-dev)
├── Secret: app-secret (DB_PASSWORD=dev-pass)
└── Deployment: my-app

namespace: staging
├── ConfigMap: app-config (LOG_LEVEL=info, DB_HOST=mysql-staging)
├── Secret: app-secret (DB_PASSWORD=staging-pass)
└── Deployment: my-app

namespace: production
├── ConfigMap: app-config (LOG_LEVEL=warn, DB_HOST=mysql-prod)
├── Secret: app-secret (DB_PASSWORD=prod-pass)
└── Deployment: my-app
```

同一个 Deployment YAML 模板（使用 Kustomize）：

```yaml
# base/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 1
  selector:
    matchLabels:
      app: my-app
  template:
    metadata:
      labels:
        app: my-app
    spec:
      containers:
      - name: app
        image: my-app:v1.0
        envFrom:
        - configMapRef:
            name: app-config
        - secretRef:
            name: app-secret
```

```yaml
# overlays/dev/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: dev
resources:
- ../../base
configMapGenerator:
- name: app-config
  literals:
  - LOG_LEVEL=debug
  - DB_HOST=mysql-dev.default.svc.cluster.local
secretGenerator:
- name: app-secret
  literals:
  - DB_PASSWORD=dev-pass-123
```

```yaml
# overlays/production/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: production
resources:
- ../../base
configMapGenerator:
- name: app-config
  literals:
  - LOG_LEVEL=warn
  - DB_HOST=mysql-prod.default.svc.cluster.local
secretGenerator:
- name: app-secret
  literals:
  - DB_PASSWORD=prod-secret-789
```

部署：

```bash
# 部署开发环境
kubectl apply -k overlays/dev

# 部署生产环境
kubectl apply -k overlays/production
```

### 方案二：Helm Values

如果使用 Helm，可以在 values 文件中为不同环境定义不同配置：

```yaml
# values-dev.yaml
config:
  logLevel: debug
  dbHost: mysql-dev
secret:
  dbPassword: dev-pass-123

# values-prod.yaml
config:
  logLevel: warn
  dbHost: mysql-prod
secret:
  dbPassword: prod-secret-789
```

```bash
helm install my-app ./my-chart -f values-dev.yaml -n dev
helm install my-app ./my-chart -f values-prod.yaml -n production
```

---

# Block 6：踩坑指南与最佳实践

## 坑 1：ConfigMap 大小限制（1MB）

**现象**：创建一个包含大文件的 ConfigMap 时报错。

```text
The ConfigMap "big-config" is invalid: metadata.annotations: Too long: must have at most 262144 characters
```

**原因**：ConfigMap 存储在 etcd 中，etcd 对单个 value 有 **1MB** 的大小限制。虽然 1MB 看起来不小，但如果你要把一个巨大的 JSON 配置文件或嵌入式的证书链都塞进去，还是可能超限。

**解决方案**：
- 大文件拆分为多个 ConfigMap
- 或者使用持久化卷（PV/PVC）挂载大配置文件
- 或者使用对象存储（S3/OSS）+ initContainer 启动时下载

## 坑 2：环境变量不会热更新

**现象**：更新了 ConfigMap，但 Pod 中的环境变量没变。

**原因**：环境变量在容器启动时注入，之后不会改变。即使 ConfigMap 更新了，已运行的 Pod 的环境变量保持不变。

**解决方案**：
- 如果需要热更新，改用 **Volume 挂载**方式
- 或者在更新 ConfigMap 后**重启 Pod**：`kubectl rollout restart deployment my-app`
- 或者使用 [Reloader](https://github.com/stakater/Reloader) 自动监测 ConfigMap/Secret 变化并重启 Pod

```yaml
# Reloader 自动重启示例
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
  annotations:
    configmap.reloader.stakater.com/reload: "app-config"   # 监测 ConfigMap
    secret.reloader.stakater.com/reload: "app-secret"      # 监测 Secret
```

## 坑 3：Volume 挂载覆盖容器原有目录

**现象**：把 ConfigMap 挂载到 `/etc/nginx/conf.d/` 后，Nginx 启动报错，说找不到其他配置文件。

**原因**：Volume 挂载会**覆盖**挂载路径下的所有内容。镜像原本在 `/etc/nginx/conf.d/` 下的文件全部被替换为 ConfigMap 中的内容。

**解决方案**：
- 使用 **SubPath** 挂载单个文件
- 或者确保 ConfigMap 包含目录中需要的所有文件

```yaml
# ✅ 正确做法：用 subPath 只覆盖一个文件
volumeMounts:
- name: config
  mountPath: /etc/nginx/nginx.conf    # 精确到文件名
  subPath: nginx.conf
```

## 坑 4：base64 编码的误解

**现象**：用 YAML 创建 Secret 后，应用读取到的密码末尾多了一个换行符，导致认证失败。

**原因**：手动 base64 编码时忘了加 `-n` 参数：

```bash
# ❌ 错误：包含末尾换行符
echo 'password123' | base64
cGFzc3dvcmQxMjMK

# ✅ 正确：不包含换行符
echo -n 'password123' | base64
cGFzc3dvcmQxMjM=
```

**解决方案**：
- 始终用 `echo -n` 或 `printf`
- 或者直接使用 `stringData` 字段，让 K8s 帮你处理编码

## 坑 5：ConfigMap/Secret 不可变性的权衡

K8s 1.21 引入了 `ImmutableEphemeralVolumes` 特性（1.27 GA），可以为 ConfigMap 和 Secret 设置 `immutable: true`。

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
immutable: true             # 设置为不可变
data:
  LOG_LEVEL: info
```

**好处**：
- 提升 kube-apiserver 性能（不需要监听变化）
- 降低 etcd 写入压力
- 防止意外修改

**代价**：
- 修改内容前需要先删除 immutable 标记
- 或者删除重建

> 💡 对于不常变更的配置（如 TLS 证书、初始化配置），推荐设为 immutable。

## 最佳实践清单

| # | 实践 | 级别 |
|---|------|------|
| 1 | 配置与代码分离，绝不硬编码 | ⭐⭐⭐ |
| 2 | 敏感数据用 Secret，非敏感用 ConfigMap | ⭐⭐⭐ |
| 3 | 生产环境启用 Encryption at Rest | ⭐⭐⭐ |
| 4 | Secret 的 RBAC 权限最小化（只 get，不 list） | ⭐⭐⭐ |
| 5 | 优先用 `stringData` 创建 Secret | ⭐⭐ |
| 6 | 大型配置用 Kustomize/Helm 管理多环境 | ⭐⭐ |
| 7 | 需要热更新时用 Volume 挂载，不需要时用环境变量 | ⭐⭐ |
| 8 | Volume 挂载时注意目录覆盖问题，用 SubPath 解决 | ⭐⭐ |
| 9 | 配合 Reloader 自动重启 Pod | ⭐ |
| 10 | 不常变更的配置设为 immutable | ⭐ |

---

# 总结

## 核心知识点回顾

| 知识点 | ConfigMap | Secret |
|--------|-----------|--------|
| **定位** | 非敏感配置 | 敏感信息 |
| **存储方式** | 明文 | Base64 编码（可加密） |
| **创建方式** | kubectl create / YAML | kubectl create / YAML（stringData 推荐） |
| **注入方式** | env / envFrom / Volume / SubPath | env / envFrom / Volume / imagePullSecrets |
| **热更新** | Volume 挂载支持 | Volume 挂载支持 |
| **大小限制** | 1MB | 1MB |
| **安全措施** | 无特殊 | RBAC 严格控制 + Encryption at Rest |

## 记忆口诀

> **配置分离两兄弟，ConfigMap 和 Secret。**
> **非敏感的放 Config，密码密钥放 Secret。**
> **四种方式注 Pod，env、envFrom、Volume、SubPath。**
> **环境变量不热更，Volume 挂载自动刷。**
> **Base64 不是加密，加密还得 at Rest。**
> **多环境用 Kustomize，配置管理不再怕。**

## 下篇预告

配置管理搞定了，但还有一个关键问题没解决——**Pod 之间怎么互相通信？外部流量怎么进来？**

我们在前面的文章中多次出现了 `mysql.production.svc.cluster.local` 这样的地址，它到底是怎么来的？为什么同一个 Service 名字，在集群内任何地方都能解析到正确的 Pod？

这就引出了 Kubernetes 网络的核心组件——**Service**。

Service 是 Pod 的「前台接待」——无论后端 Pod 怎么生灭变化，Service 提供一个稳定的访问入口。ClusterIP、NodePort、LoadBalancer、Ingress……这些网络类型有什么区别？DNS 解析是怎么工作的？Headless Service 又是什么？

下一篇，我们深入聊聊 **Service**——Kubernetes 网络的基石。

---

*📚 本系列所有文章代码示例均可在 GitHub 仓库找到：[k8s-learning](https://github.com/example/k8s-learning)*

*💬 有疑问？欢迎在评论区讨论！*

---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

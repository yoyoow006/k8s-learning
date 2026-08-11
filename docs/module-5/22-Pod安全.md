# K8s Pod 安全加固：SecurityContext 与 PodSecurity Standards

> 本文是「从零开始学 Kubernetes」系列第 22 篇，面向有一定开发经验但还没深入接触 K8s 的同学。前面几篇我们聊了 RBAC 权限控制、ServiceAccount 身份认证和 NetworkPolicy 网络隔离，今天来聊安全体系的最后一块拼图：**Pod 级别的安全加固**。
>
> 本文约 12000 字，预计阅读 25 分钟。

---

## 一、为什么需要 Pod 安全？

### 默认的 Pod：权限大得吓人

前面几篇我们一步步收紧了 K8s 集群的安全边界：

- **RBAC**（第 19 篇）：控制谁能操作 K8s API
- **ServiceAccount**（第 20 篇）：给 Pod 一个身份
- **NetworkPolicy**（第 21 篇）：控制 Pod 之间的网络流量

但还有一个问题没解决：**Pod 自身的权限有多大？**

来看一个看似普通的 Pod：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: naive-pod
spec:
  containers:
  - name: app
    image: nginx:latest
    # 没有任何安全配置
```

这个 Pod 启动后：

- **以 root 用户运行**（大部分容器镜像的默认用户是 root）
- **可以修改自己的文件系统**（读写不受限制）
- **可以获取额外权限**（allowPrivilegeEscalation 默认为 true）
- **拥有几乎所有 Linux capabilities**（如 CAP_NET_ADMIN、CAP_SYS_ADMIN 等）

你可能在想：不就是一个容器嘛，能有多大事？

### 容器逃逸：从容器到宿主机

容器并不是虚拟机，它本质上只是 Linux 进程，靠 namespace 和 cgroups 做隔离。**这种隔离不是铁板一块的**——历史上出现过多次容器逃逸漏洞：

```
┌───────────────────────────────────────────────┐
│              宿主机 (Node)                      │
│                                                 │
│  ┌──────────────────────────────────────────┐  │
│  │           Container Runtime               │  │
│  │                                           │  │
│  │  ┌─────────────┐   ┌─────────────┐       │  │
│  │  │  Container A │   │  Container B │       │  │
│  │  │   (被攻破)   │   │   (无辜的)   │       │  │
│  │  └──────┬──────┘   └─────────────┘       │  │
│  │         │                                  │  │
│  │         │  利用漏洞逃逸                     │  │
│  │         ▼                                  │  │
│  │  ═══════════════════════════════════════   │  │
│  │  宿主机文件系统 / 宿主机内核                 │  │
│  │  其他容器 / Kubernetes 组件                 │  │
│  └──────────────────────────────────────────┘  │
└───────────────────────────────────────────────┘
```

几个著名的安全事件：

1. **runc CVE-2019-5736**：攻击者可以通过覆盖宿主机上的 runc 二进制文件实现容器逃逸
2. **CVE-2022-0185**：利用 `CAP_SYS_ADMIN` 和 user namespace 漏洞实现容器逃逸
3. **CVE-2024-21626**（runc "Leaky Vessels"）：通过文件描述符泄漏实现容器逃逸

这些漏洞的利用条件各不相同，但有一个共同点：**如果容器以非 root 用户运行、去掉了不必要的 capabilities、禁止了特权提升，攻击难度会大幅增加**。

### 最小权限原则

这就是 Pod 安全的核心思想——**最小权限原则（Principle of Least Privilege）**：

> 给 Pod 完成其任务所需的**最小权限**，不多给一分。

通俗来说：

- 你的应用只需要读文件？那就把文件系统设为只读
- 你的应用不需要绑定特权端口？那就以非 root 用户运行
- 你的应用不需要操作网络配置？那就删掉 `CAP_NET_ADMIN`

K8s 提供了两个层次的工具来实现这个原则：

| 工具 | 层次 | 作用 |
|------|------|------|
| **SecurityContext** | Pod/Container 级别 | 精细控制单个 Pod 或容器的安全参数 |
| **PodSecurity Standards (PSS)** | Namespace 级别 | 预定义的安全策略基准，批量约束整个 Namespace 下的 Pod |

下面我们逐一深入。

---

## 二、SecurityContext 详解

### 什么是 SecurityContext

SecurityContext 是 K8s 中定义 Pod 或容器安全特性的字段。它就像一份**安全清单**——你在清单上勾选什么，容器就拥有什么权限。

SecurityContext 有两个层级：

```
┌─────────────────────────────────────────────────┐
│                  Pod                            │
│                                                 │
│  spec.securityContext  ← Pod 级别的安全设置      │
│                                                 │
│  ┌───────────────────────────────────────────┐  │
│  │            Container A                     │  │
│  │  securityContext  ← 容器级别（覆盖 Pod 级别）│  │
│  └───────────────────────────────────────────┘  │
│                                                 │
│  ┌───────────────────────────────────────────┐  │
│  │            Container B                     │  │
│  │  securityContext  ← 可以与 A 不同           │  │
│  └───────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

**继承规则：**

- Pod 级别的设置对所有容器生效
- 容器级别的设置会**覆盖** Pod 级别的同名设置
- 如果两者都没设置，使用容器镜像的默认值（通常是 root）

### 核心字段详解

#### 1. runAsUser / runAsGroup / runAsNonRoot：控制运行用户

这是最基础也最重要的安全设置——**容器以什么用户身份运行**。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: user-demo
spec:
  securityContext:
    runAsUser: 1000      # 所有容器以 UID 1000 运行
    runAsGroup: 3000     # 主组 GID 3000
    runAsNonRoot: true   # 强制要求非 root 运行
  containers:
  - name: app
    image: nginx:latest
    securityContext:
      runAsUser: 2000    # 这个容器覆盖为 UID 2000
```

**字段说明：**

| 字段 | 作用 | 注意事项 |
|------|------|----------|
| `runAsUser` | 指定 UID | 必须存在于镜像中，否则可能出错 |
| `runAsGroup` | 指定主 GID | 不设则用镜像默认 |
| `runAsNonRoot` | 强制非 root | 设为 true 时，如果 UID=0，kubelet 会拒绝启动 |

**为什么这么重要？**

默认情况下，大部分容器镜像的入口进程以 UID=0（root）运行。虽然容器内的 root 和宿主机的 root 不是完全一样（受 namespace 隔离），但 root 用户拥有容器内的所有权限——**这是容器逃逸攻击的第一块跳板**。

**类比：** 你给员工发了一张门禁卡。runAsNonRoot 就好比规定"必须用普通员工卡，不能用管理员卡"。即使丢了卡，别人能进入的区域也有限。

#### 2. fsGroup / supplementalGroups：文件系统权限

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: fsgroup-demo
spec:
  securityContext:
    fsGroup: 2000              # 挂载的卷文件归属 GID 2000
    supplementalGroups: [4000, 5000]  # 额外加入的组
  containers:
  - name: app
    image: nginx:latest
    volumeMounts:
    - name: data
      mountPath: /data
  volumes:
  - name: data
    emptyDir: {}
```

**`fsGroup` 做了什么？**

当 Pod 挂载 volume 时，kubelet 会将 volume 中文件的**所属组**设为 `fsGroup` 指定的 GID。这样即使容器以 UID 1000 运行，也能读写属于 GID 2000 的文件。

**`supplementalGroups`** 类似于 Linux 中给用户添加附加组——进程除了主组之外还属于这些附加组，可以访问这些组的文件。

**实际场景：** 一个 Pod 多个容器（sidecar 模式），它们需要共享同一个 volume。通过 fsGroup 统一文件组权限，两个容器的进程都能读写。

#### 3. readOnlyRootFilesystem：只读根文件系统

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: readonly-demo
spec:
  containers:
  - name: app
    image: nginx:latest
    securityContext:
      readOnlyRootFilesystem: true  # 根文件系统只读
    volumeMounts:
    - name: tmp
      mountPath: /tmp               # 需要写入的目录挂载为 volume
    - name: cache
      mountPath: /var/cache/nginx   # nginx 缓存目录也需要挂载
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
```

**作用：** 容器的根文件系统（`/`）变为只读，进程不能修改任何文件。如果需要写入数据，必须显式挂载 volume。

**好处：**

- 防止攻击者在容器中植入恶意文件（如后门、挖矿程序）
- 防止意外修改配置文件
- 强制开发者将状态外部化（符合 12-factor App 原则）

**踩坑提醒：** 很多应用（如 Nginx）默认会在 `/var/run/`、`/var/cache/` 等目录写入文件。开启只读根文件系统后，这些路径都需要挂载为可写的 volume，否则应用会启动失败。

#### 4. allowPrivilegeEscalation / privileged：特权控制

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: privilege-demo
spec:
  containers:
  - name: safe-app
    image: myapp:latest
    securityContext:
      allowPrivilegeEscalation: false  # 禁止通过 setuid 提升权限
      privileged: false                # 非特权容器

  - name: dangerous-app
    image: myapp:latest
    securityContext:
      privileged: true                 # ⚠️ 特权容器，几乎等同宿主机
```

**`allowPrivilegeEscalation`：**

控制进程是否可以通过 `setuid`/`setgid` 机制提升自己的权限。设为 false 后，即使容器中有一个二进制文件设置了 setuid 位（比如 `/usr/bin/sudo`），执行它也不会获得 root 权限。

**实际场景：** 某些应用二进制文件带有 setuid 位，如果攻击者利用了漏洞，可以通过这些文件从普通用户升级为 root。关闭此选项可以堵住这个提权路径。

**`privileged`：**

这是**最危险的选项**。设为 true 后，容器几乎拥有宿主机的所有权限：

- 可以访问宿主机所有设备（`/dev` 下所有设备）
- 可以修改内核参数
- 可以加载内核模块
- 可以绕过 cgroup 限制

```
普通容器 vs 特权容器：

┌──────────────────┐     ┌──────────────────────┐
│   普通容器         │     │   特权容器             │
│                    │     │                        │
│  受限的 capabilities │     │  几乎所有 capabilities  │
│  独立的 namespace   │     │  可访问宿主机 namespace │
│  不能访问 /dev/sda  │     │  能访问 /dev/sda       │
│  不能加载内核模块    │     │  能加载内核模块        │
│  不能修改 iptables  │     │  能修改 iptables       │
│                    │     │                        │
│  安全 ✅            │     │  极度危险 ⚠️            │
└──────────────────┘     └──────────────────────┘
```

**什么时候需要 privileged？** 非常少见。常见的合理场景：

- 在容器中运行 Docker（Docker in Docker）
- 某些系统监控工具（如 Datadog Agent 需要读取宿主机信息）
- 需要操作网络设备的网络设备调试

**绝大多数应用都不应该使用 privileged: true。**

#### 5. capabilities：精细权限控制

Linux capabilities 是对 root 权限的**细粒度拆分**。传统 Unix 只有 root 和非 root 两个级别，而 capabilities 把 root 权限拆分成了几十个独立的权限单元。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: capabilities-demo
spec:
  containers:
  - name: app
    image: nginx:latest
    securityContext:
      capabilities:
        drop:           # 删除不需要的权限
          - ALL         # 先删掉所有权限
        add:            # 再按需添加
          - NET_BIND_SERVICE  # 绑定 1024 以下端口
```

**常用 capabilities 说明：**

| Capability | 作用 | 典型使用场景 |
|------------|------|-------------|
| `CAP_NET_BIND_SERVICE` | 绑定 1024 以下端口 | Web 服务器绑定 80/443 |
| `CAP_NET_RAW` | 使用 raw socket | 网络诊断工具（ping） |
| `CAP_SYS_ADMIN` | 系统管理（非常强大） | **应尽量避免** |
| `CAP_CHOWN` | 修改文件所有者 | 需要修改文件权限的应用 |
| `CAP_DAC_OVERRIDE` | 绕过文件读写权限检查 | 很少需要 |
| `CAP_KILL` | 发送信号给其他进程 | 进程管理 |
| `CAP_AUDIT_WRITE` | 写审计日志 | systemd 等系统服务 |

**最佳实践：先 `drop: [ALL]`，再按需 `add`。** 这比默认继承一大堆 capabilities 安全得多。

**类比：** capabilities 就好比手机的权限系统。你不需要给一个计算器应用授予通讯录、定位、摄像头的权限。最小化 capabilities 就是"只给应用它真正需要的权限"。

#### 6. seLinuxOptions / seccompProfile：高级安全加固

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: advanced-security-demo
spec:
  securityContext:
    seccompProfile:
      type: RuntimeDefault    # 使用容器运行时的默认 seccomp 配置
  containers:
  - name: app
    image: nginx:latest
    securityContext:
      seLinuxOptions:
        level: "s0:c123,c456"
        role: "system_r"
        type: "svirt_lxc_net_t"
        user: "system_u"
```

**SELinux（Security-Enhanced Linux）：**

一种强制访问控制（MAC）系统，通过给进程和文件打标签来控制访问。主要在启用了 SELinux 的节点上有效（如 RHEL/CentOS）。

**seccomp（Secure Computing Mode）：**

限制进程可以调用的**系统调用（syscalls）**。默认的 `RuntimeDefault` 配置会阻止那些危险的、正常应用基本不会用到的系统调用。

```
seccomp 工作原理：

进程 → 系统调用 → seccomp filter
                        │
            ┌───────────┴───────────┐
            │                       │
        允许列表中              不在允许列表中
            │                       │
        正常执行              被拒绝（EPERM）
```

**为什么重要？** 很多容器逃逸漏洞都需要通过特定的系统调用来触发（如 `unshare`、`mount`、`bpf`）。seccomp 可以在内核层面把这些攻击路径切断。

**建议：** 在所有 Pod 上至少设置 `seccompProfile.type: RuntimeDefault`，这是性价比最高的安全加固之一。

### 完整示例：一个加固后的 Nginx Pod

把上面所有知识点综合起来，写一个**生产级别的安全加固 Pod**：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hardened-nginx
  labels:
    app: nginx
spec:
  # ── Pod 级别安全设置 ──
  securityContext:
    runAsNonRoot: true        # 强制非 root
    runAsUser: 101            # nginx 官方镜像的 nginx 用户 UID
    runAsGroup: 101           # nginx 组 GID
    fsGroup: 101              # volume 文件归属 nginx 组
    seccompProfile:
      type: RuntimeDefault    # 启用 seccomp 默认配置

  containers:
  - name: nginx
    image: nginxinc/nginx-unprivileged:alpine  # 使用非特权版本镜像
    ports:
    - containerPort: 8080     # 非特权版本默认用 8080 端口

    # ── 容器级别安全设置 ──
    securityContext:
      runAsNonRoot: true
      runAsUser: 101
      runAsGroup: 101
      allowPrivilegeEscalation: false  # 禁止提权
      readOnlyRootFilesystem: true      # 只读根文件系统
      capabilities:
        drop:
          - ALL                          # 删除所有 capabilities
        add:
          - NET_BIND_SERVICE             # 只保留绑定端口的能力
          - CHOWN                        # nginx 启动时需要修改文件权限
          - SETUID                       # nginx master/worker 进程切换
          - SETGID
          - DAC_OVERRIDE                 # 绕过文件权限检查

    # ── 需要写入的目录挂载为 volume ──
    volumeMounts:
    - name: nginx-cache
      mountPath: /var/cache/nginx       # nginx 缓存
    - name: nginx-run
      mountPath: /var/run               # nginx PID 文件
    - name: nginx-tmp
      mountPath: /tmp                   # 临时文件

    # ── 资源限制（安全的另一面） ──
    resources:
      requests:
        cpu: 100m
        memory: 128Mi
      limits:
        cpu: 500m
        memory: 256Mi

    # ── 健康检查 ──
    readinessProbe:
      httpGet:
        path: /
        port: 8080
      initialDelaySeconds: 5
      periodSeconds: 10

    livenessProbe:
      httpGet:
        path: /
        port: 8080
      initialDelaySeconds: 15
      periodSeconds: 20

  volumes:
  - name: nginx-cache
    emptyDir: {}
  - name: nginx-run
    emptyDir: {}
  - name: nginx-tmp
    emptyDir: {}
```

**每一行安全配置的作用：**

| 配置 | 防御目标 |
|------|----------|
| `runAsNonRoot: true` | 防止以 root 运行，堵住最常见的提权路径 |
| `runAsUser: 101` | 明确指定非 root UID |
| `allowPrivilegeEscalation: false` | 阻止 setuid 提权 |
| `readOnlyRootFilesystem: true` | 阻止攻击者写入恶意文件 |
| `capabilities.drop: [ALL]` | 移除所有 Linux capabilities |
| `capabilities.add: [...]` | 只添加 nginx 必需的 5 个 |
| `seccompProfile: RuntimeDefault` | 限制可用的系统调用 |

这个配置已经非常安全了。但它有一个前提——你需要手动为每个 Pod 写这些配置。如果有人忘记写了呢？这就需要 **PodSecurity Standards** 出场了。

---

## 三、Pod Security Standards (PSS)

### 背景：PSP 的废弃

如果你翻看 K8s 的历史文档，会发现一个叫 **PodSecurityPolicy (PSP)** 的东西。它是早期 K8s 管理安全策略的机制，但有几个大问题：

1. **配置极其复杂**——一个典型的 PSP 有几十个字段
2. **容易配错**——默认允许太多东西，或者不小心拒绝了所有 Pod
3. **权限模型混乱**——谁能创建 PSP、谁能使用 PSP 经常搞混
4. **属于集群级别**——不支持按 Namespace 灵活配置

K8s 社区在 **v1.21** 开始废弃 PSP，在 **v1.25** 彻底移除了它。取而代之的就是 **PodSecurity Standards (PSS)** 和 **PodSecurity Admission (PSA)**。

```
Pod 安全策略演进时间线：

v1.21 ──── PSP 标记为废弃
           PSS/PSA 作为 beta 引入
v1.23 ──── PSS/PSA 达到 beta
v1.25 ──── PSP 彻底移除 ✅
           PSS/PSA 达到 GA（正式可用）
```

### 三个安全级别

PSS 定义了三个标准的安全级别，从宽松到严格：

#### Privileged（特权）—— 最宽松

**不施加任何限制。** 等于没有安全策略。

适用场景：

- 系统级组件（如 kube-system 下的 Pod）
- 需要访问宿主机硬件的特殊应用
- CI/CD 流水线中需要 Docker-in-Docker 的场景

#### Baseline（基线）—— 中等安全

**防止已知的最危险的提权方式**，同时保持与大多数应用的兼容性。

被 Baseline 禁止的行为：

| 禁止项 | 说明 | 原因 |
|--------|------|------|
| `privileged: true` | 特权容器 | 几乎等同宿主机权限 |
| 宿主机 namespace | `hostPID`, `hostIPC`, `hostNetwork` | 可访问宿主机进程/网络 |
| 宿主机路径卷 | `hostPath` | 可读写宿主机文件系统 |
| 不安全的 procMount | `Unmasked` | 暴露 `/proc` 敏感信息 |
| 特权字节的 capabilities | 如 `CAP_SYS_ADMIN` 等 | 允许系统级操作 |
| 未隔离的 user namespace | `hostUsers: false` 未设置 | 进程 UID 与宿主机重合 |

**大多数正常应用都能通过 Baseline 级别。**

#### Restricted（受限）—— 最严格

在 Baseline 的基础上**进一步收紧**，要求遵守安全最佳实践。

Restricted 额外要求的规则：

| 规则 | 说明 |
|------|------|
| **必须设置 `runAsNonRoot: true`** | 强制非 root |
| **不能添加危险 capabilities** | 只允许 `NET_BIND_SERVICE`，必须 drop ALL |
| **seccomp 必须设置** | `RuntimeDefault` 或 `Localhost` |
| **必须设置 `readOnlyRootFilesystem`** | 某些严格场景（新版本中讨论） |
| **volume 类型受限** | 不能用 hostPath 等不安全类型 |

**Restricted 级别要求所有 Pod 都像我们前面写的 hardened-nginx 那样配置。**

### 三级对比表

| 控制项 | Privileged | Baseline | Restricted |
|--------|-----------|----------|------------|
| 特权容器 | ✅ 允许 | ❌ 禁止 | ❌ 禁止 |
| 以 root 运行 | ✅ 允许 | ✅ 允许 | ❌ 必须非 root |
| hostPID/hostIPC | ✅ 允许 | ❌ 禁止 | ❌ 禁止 |
| hostNetwork | ✅ 允许 | ❌ 禁止 | ❌ 禁止 |
| hostPath 卷 | ✅ 允许 | ❌ 禁止 | ❌ 禁止 |
| 危险 capabilities | ✅ 允许 | ❌ 禁止 | ❌ 禁止 |
| CAP_NET_BIND_SERVICE | ✅ 允许 | ✅ 允许 | ✅ 允许（唯一的 add） |
| capabilities drop | 无要求 | 部分 | 必须 drop ALL |
| seccompProfile | 无要求 | 无要求 | 必须 |
| allowPrivilegeEscalation | ✅ 允许 | ✅ 允许 | ❌ 禁止 |
| 容器端口 < 1024 | ✅ 允许 | ✅ 允许 | ✅ 允许（需配合 CAP_NET_BIND_SERVICE） |
| procMount | 无限制 | Default | Default |
| SELinux | 无限制 | 受限 | 受限 |

**类比理解三个级别：**

- **Privileged**：裸奔。什么都不管，随便来。
- **Baseline**：穿衣服了。基本的关键部位遮住了，但没穿防弹衣。
- **Restricted**：全副武装。头盔、防弹衣、护膝，安全防护做到极致。

---

## 四、Pod Security Admission (PSA) 实战

### PSA 工作原理

有了 PSS 标准定义，还需要一个**执行机制**——这就是 Pod Security Admission（PSA）。

PSA 是 K8s 内置的**准入控制器（Admission Controller）**，工作在 API Server 中。当你尝试创建 Pod 时，PSA 会检查 Pod 的配置是否满足所在 Namespace 的安全策略。

```
Pod 创建流程中的 PSA：

用户/Controller 提交 Pod 创建请求
            │
            ▼
    ┌───────────────┐
    │  API Server    │
    │   接收请求      │
    └───────┬───────┘
            │
            ▼
    ┌───────────────┐
    │  认证 & 授权    │  ← RBAC 在这里检查
    └───────┬───────┘
            │
            ▼
    ┌───────────────┐
    │  Admission     │  ← PSA 在这里工作！
    │  Controllers   │
    └───────┬───────┘
            │
     ┌──────┴──────┐
     │             │
     ▼             ▼
  ✅ 通过        ❌ 拒绝
  写入 etcd    返回错误
```

### 三种模式：enforce / audit / warn

PSA 支持三种模式，可以组合使用：

| 模式 | 标签前缀 | 行为 | 适用阶段 |
|------|----------|------|----------|
| **enforce** | `pod-security.kubernetes.io/enforce` | **拒绝**不合规的 Pod | 生产环境必须开启 |
| **audit** | `pod-security.kubernetes.io/audit` | 记录审计日志，但**允许**创建 | 过渡期观察影响 |
| **warn** | `pod-security.kubernetes.io/warn` | 返回警告信息，但**允许**创建 | 开发者提示 |

**三者区别：**

```
场景：一个特权 Pod 被提交到不同模式的 Namespace

enforce=restricted:
  → ❌ 直接拒绝：Error from server (Forbidden): pod rejected
  → Pod 根本不会被创建

audit=restricted:
  → ✅ Pod 正常创建
  → 📝 在审计日志中记录一条 audit annotation
  → 管理员可以事后查看哪些 Pod 不合规

warn=restricted:
  → ✅ Pod 正常创建
  → ⚠️ 返回警告信息：Warning: pod would violate PodSecurity
  → 开发者运行 kubectl 时能看到警告
```

**实际使用建议：**

- **生产环境**：`enforce=baseline`（最低），逐步过渡到 `enforce=restricted`
- **过渡阶段**：`audit=restricted,warn=restricted` 先观察影响，再开启 enforce
- **开发环境**：`warn=restricted` 即可，不让警告阻碍开发

### 给 Namespace 打标签启用 PSS

启用 PSS 非常简单——只需要给 Namespace 打标签：

```yaml
# 示例：一个严格执行 Restricted 策略的 Namespace
apiVersion: v1
kind: Namespace
metadata:
  name: production
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/audit-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/warn-version: latest
```

```yaml
# 示例：一个宽松的开发 Namespace
apiVersion: v1
kind: Namespace
metadata:
  name: dev
  labels:
    pod-security.kubernetes.io/enforce: baseline
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/warn-version: latest
```

**标签说明：**

- `pod-security.kubernetes.io/<mode>`：设置模式值为 `privileged`、`baseline` 或 `restricted`
- `pod-security.kubernetes.io/<mode>-version`：设置使用的 PSS 版本，`latest` 表示使用当前 K8s 版本的最新定义

**版本锁定：** 生产环境建议指定具体版本（如 `v1.29`），避免升级 K8s 后策略定义变化导致 Pod 被拒绝。

```yaml
# 版本锁定示例
apiVersion: v1
kind: Namespace
metadata:
  name: production
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: v1.29
```

### 实战演练：验证策略效果

#### 步骤 1：创建 Namespace 并启用 PSA

```bash
# 创建一个严格执行 Restricted 的 Namespace
kubectl create namespace psa-demo

kubectl label namespace psa-demo \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/enforce-version=latest \
  pod-security.kubernetes.io/audit=restricted \
  pod-security.kubernetes.io/warn=restricted
```

#### 步骤 2：尝试创建一个不安全的 Pod（应该被拒绝）

```yaml
# bad-pod.yaml — 一个不安全的 Pod
apiVersion: v1
kind: Pod
metadata:
  name: bad-pod
  namespace: psa-demo
spec:
  containers:
  - name: app
    image: nginx:latest
    # 没有任何安全配置，以 root 运行
    # 还使用了特权
    securityContext:
      privileged: true
```

```bash
kubectl apply -f bad-pod.yaml
```

**预期结果：**

```text
Error from server (Forbidden): error when creating "bad-pod.yaml":
pods "bad-pod" is forbidden: violates PodSecurity "restricted:latest":
- ( Forbidden ) privileged containers are not allowed (...)
- ( Forbidden ) container "app" must set securityContext.allowPrivilegeEscalation=false (...)
- ( Forbidden ) container "app" must set securityContext.runAsNonRoot=true (...)
- ( Forbidden ) container must set seccompProfile (...)
```

可以看到，PSA 给出了**非常清晰的错误信息**，告诉你具体违反了哪些规则。

#### 步骤 3：尝试创建一个符合 Restricted 标准的 Pod（应该成功）

```yaml
# good-pod.yaml — 一个安全的 Pod
apiVersion: v1
kind: Pod
metadata:
  name: good-pod
  namespace: psa-demo
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: nginxinc/nginx-unprivileged:alpine
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        drop:
          - ALL
```

```bash
kubectl apply -f good-pod.yaml
# pod/good-pod created ✅

kubectl get pod -n psa-demo
# NAME       READY   STATUS    RESTARTS   AGE
# good-pod   1/1     Running   0          10s
```

#### 步骤 4：观察 warn 模式的效果

```bash
# 创建一个只有 warn 的 Namespace
kubectl create namespace warn-demo

kubectl label namespace warn-demo \
  pod-security.kubernetes.io/warn=restricted \
  pod-security.kubernetes.io/warn-version=latest

# 尝试创建不安全的 Pod
kubectl apply -f bad-pod.yaml -n warn-demo
```

**预期结果：**

```text
Warning: pod would violate PodSecurity "restricted:latest":
- privileged containers are not allowed
- allowPrivilegeEscalation should be set to false
- runAsNonRoot should be set to true
pod/bad-pod created
```

注意：**Pod 被创建了**，但 kubectl 输出了警告。这在过渡期非常有用——开发者能看到警告，但不会被阻塞。

#### 步骤 5：查看审计日志

```bash
# 在 audit 模式下，不合规的 Pod 会被创建，但在审计日志中有记录
kubectl create namespace audit-demo

kubectl label namespace audit-demo \
  pod-security.kubernetes.io/audit=restricted \
  pod-security.kubernetes.io/audit-version=latest

kubectl apply -f bad-pod.yaml -n audit-demo
# pod/bad-pod created（没有拒绝）

# 查看 Pod 的 annotation（审计标记）
kubectl get pod bad-pod -n audit-demo -o jsonpath='{.metadata.annotations}' | jq
```

**预期结果：**

```json
{
  "pod-security.kubernetes.io/audit": "restricted:latest",
  "pod-security.kubernetes.io/audit-violations": "privileged containers are not allowed; allowPrivilegeEscalation should be set to false; runAsNonRoot should be set to true; seccompProfile should be set"
}
```

这些 annotation 记录了违反的具体规则，方便安全管理员事后审计和追踪。

### PSA 的豁免机制

有些情况下，你确实需要创建一些不合规的 Pod（比如系统监控组件）。PSA 提供了**豁免（exemptions）**机制：

豁免不是通过标签配置的，而是通过 **Admission Configuration** 在集群级别配置：
```yaml
# /etc/kubernetes/admission-control.yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: PodSecurity
  configuration:
    apiVersion: pod-security.admission.config.k8s.io/v1
    kind: PodSecurityConfiguration
    defaults:
      enforce: "privileged"
      enforce-version: "latest"
      audit: "privileged"
      audit-version: "latest"
      warn: "privileged"
      warn-version: "latest"
    exemptions:
      usernames: []           # 豁免特定用户
      runtimeClasses: []      # 豁免特定 RuntimeClass
      namespaces: ["kube-system", "kube-public"]  # 豁免特定 Namespace
```

**常见的豁免场景：**

- `kube-system` Namespace：K8s 核心组件需要特权运行
- 监控 Agent（如 Datadog、node-exporter）：需要访问宿主机信息
- 网络插件（如 Calico、Cilium）：需要操作网络栈
- 存储插件（如 CSI driver）：需要访问块设备

> ⚠️ **注意：** 豁免要谨慎使用。每加一个豁免 Namespace，就多一个安全盲区。

### 跨 Namespace 的策略管理

在真实的集群中，你可能有很多 Namespace，每个有不同的安全需求。下面是一个典型的策略布局：

```text
集群 Namespace 安全策略布局：

┌─────────────────────────────────────────────────────────┐
│                    K8s Cluster                           │
│                                                          │
│  ┌─────────────────┐  enforce: privileged (豁免)         │
│  │  kube-system    │  系统组件，需要特权                  │
│  └─────────────────┘                                     │
│                                                          │
│  ┌─────────────────┐  enforce: restricted                │
│  │  production     │  audit: restricted                  │
│  │                 │  warn: restricted                   │
│  └─────────────────┘  ← 最严格，生产环境                  │
│                                                          │
│  ┌─────────────────┐  enforce: baseline                  │
│  │  staging        │  warn: restricted                   │
│  └─────────────────┘  ← 中等，预发环境                    │
│                                                          │
│  ┌─────────────────┐  enforce: baseline                  │
│  │  dev            │  warn: restricted                   │
│  └─────────────────┘  ← 较宽松，开发环境                  │
│                                                          │
│  ┌─────────────────┐  (无策略)                           │
│  │  experimental  │  ← 实验环境，不限制                   │
│  └─────────────────┘                                     │
└─────────────────────────────────────────────────────────┘
```

你可以用脚本批量给 Namespace 打标签：

```bash
#!/bin/bash
# set-psa-labels.sh — 批量设置 PSA 标签

# 生产环境 Namespace
for ns in production payment user-service; do
  kubectl label namespace "$ns" \
    pod-security.kubernetes.io/enforce=restricted \
    pod-security.kubernetes.io/audit=restricted \
    pod-security.kubernetes.io/warn=restricted --overwrite
  echo "✅ Namespace $ns → restricted"
done

# 预发/开发环境 Namespace
for ns in staging dev testing; do
  kubectl label namespace "$ns" \
    pod-security.kubernetes.io/enforce=baseline \
    pod-security.kubernetes.io/warn=restricted --overwrite
  echo "✅ Namespace $ns → baseline (warn restricted)"
done

# 系统命名空间 —— 豁免
for ns in kube-system kube-public kube-node-lease; do
  kubectl label namespace "$ns" \
    pod-security.kubernetes.io/enforce=privileged --overwrite
  echo "✅ Namespace $ns → privileged (系统豁免)"
done

echo ""
echo "🎉 PSA 标签设置完成！"
echo ""
echo "当前各 Namespace 安全策略："
kubectl get namespaces --show-labels | \
  grep -E 'pod-security.kubernetes.io/enforce' | \
  awk '{print $1, $NF}' | sort
```

**运行效果：**

```text
✅ Namespace production → restricted
✅ Namespace payment → restricted
✅ Namespace user-service → restricted
✅ Namespace staging → baseline (warn restricted)
✅ Namespace dev → baseline (warn restricted)
✅ Namespace testing → baseline (warn restricted)
✅ Namespace kube-system → privileged (系统豁免)
✅ Namespace kube-public → privileged (系统豁免)
✅ Namespace kube-node-lease → privileged (系统豁免)

🎉 PSA 标签设置完成！
```

> **💡 小贴士：** 把这个脚本纳入集群初始化的 CI/CD 流水线，确保每次新建集群都自动配置好安全策略。也可以配合 Kyverno 或 OPA Gatekeeper 等策略引擎，实现更灵活的合规检查（比如「新创建的 Namespace 必须设置 enforce 标签」）。

### 豁免机制：给系统组件开后门

有些场景下你确实需要绕过 PSA 限制——比如 kube-system 里的网络插件、存储插件都需要特权容器。PSA 提供了**豁免（exemptions）** 机制，但不是通过标签，而是通过 **AdmissionController 配置**：

```yaml
# /etc/kubernetes/admission-control.yaml（需要在 API Server 配置中引用）
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: PodSecurity
  configuration:
    apiVersion: pod-security.admission.config.k8s.io/v1
    kind: PodSecurityConfiguration
    defaults:     # 全局默认策略
      enforce: "baseline"
      enforce-version: "latest"
      audit: "restricted"
      audit-version: "latest"
      warn: "restricted"
      warn-version: "latest"
    exemptions:   # 豁免规则
      usernames: []         # 豁免特定用户（如 CI/CD 服务账号）
      runtimeClasses: []    # 豁免特定 RuntimeClass（如 kata-containers）
      namespaces: ["kube-system"]  # 豁免整个 Namespace
```

> **⚠️ 豁免要克制！** 每增加一个豁免就多一个安全盲区。能用 Privileged 级别的 Namespace 解决的，就不要走全局豁免。

---

## 五、生产环境 Pod 安全最佳实践清单

### 安全加固 Checklist

把下面这张表当成你的 Pod 安全「考试大纲」——**上生产之前逐项检查**：

| # | 检查项 | 最低要求（Baseline） | 推荐要求（Restricted） | 说明 |
|---|--------|---------------------|----------------------|------|
| 1 | 运行用户 | 不以 root 运行（或可接受） | `runAsNonRoot: true` + `runAsUser: 非0` | root 是容器逃逸的第一步 |
| 2 | 特权容器 | `privileged: false` | 同左 | 特权容器≈宿主机权限，绝不使用 |
| 3 | 特权提升 | 无要求 | `allowPrivilegeEscalation: false` | 堵住 setuid 提权路径 |
| 4 | capabilities | drop 危险 caps | `drop: [ALL]` + 按需 add | 先全删再加，最小化权限 |
| 5 | 根文件系统 | 无要求 | `readOnlyRootFilesystem: true` | 防止写入恶意文件 |
| 6 | seccomp | 无要求 | `seccompProfile.type: RuntimeDefault` | 内核层面限制系统调用 |
| 7 | hostNetwork/PID/IPC | 禁止 | 禁止 | 不要与宿主机共享 namespace |
| 8 | hostPath 卷 | 禁止 | 禁止 | 不要直接挂载宿主机目录 |
| 9 | 资源限制 | 建议设置 | 必须设置 requests + limits | 防止资源耗尽攻击 |
| 10 | 镜像来源 | 使用可信镜像源 | 同左 + 镜像签名验证 | 防止供应链攻击 |

### 按安全级别的推荐配置

#### 🟢 Baseline 级别（适合大多数应用）

```yaml
# baseline-pod-template.yaml
spec:
  securityContext:
    runAsNonRoot: true       # 建议非 root
    seccompProfile:
      type: RuntimeDefault    # 建议开启 seccomp
  containers:
  - name: app
    securityContext:
      allowPrivilegeEscalation: false  # 禁止提权
      capabilities:
        drop:
          - ALL                # 删除危险 capabilities
```

**适用场景：** 内部工具、非敏感数据的微服务、开发/测试环境。配置简单，大多数应用无需改动即可通过。

#### 🟡 Restricted 级别（适合生产环境）

```yaml
# restricted-pod-template.yaml
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000           # 明确指定非 root UID
    runAsGroup: 3000
    fsGroup: 2000
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    securityContext:
      runAsNonRoot: true
      runAsUser: 1000
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true   # 只读根文件系统
      capabilities:
        drop:
          - ALL
        add:
          - NET_BIND_SERVICE          # 按需添加
    volumeMounts:                     # 需要写入的目录挂载出来
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/app
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
```

**适用场景：** 对外暴露的服务、处理敏感数据的系统、金融/医疗等合规要求高的场景。

#### 🔴 Privileged 级别（仅限系统组件）

```yaml
# privileged-pod-template.yaml（仅用于特殊场景！）
spec:
  containers:
  - name: system-agent
    securityContext:
      privileged: true    # ⚠️ 仅在必要时使用
      # 必须配合 Namespace enforce=privileged
```

**适用场景（极其有限）：**
- 网络插件（Calico、Cilium）
- 存储插件（CSI driver）
- 节点监控 Agent（Datadog、Node Exporter）
- CI/CD 流水线中的 Docker-in-Docker

> **切记：** 业务应用永远不应该使用 Privileged 级别。如果你的应用声称需要特权容器，先搞清楚到底需要什么权限——99% 的情况都能通过添加特定 capabilities 解决。

### 常见踩坑与解决方案

#### 坑 1：`runAsUser: 1000` 启动失败——UID 不存在

**症状：** Pod 启动报错 `exec: process not found` 或应用崩溃。

**原因：** 镜像中不存在 UID 1000 对应的用户，某些应用（特别是会调用 `getuid()` 的程序）会报错。

**解决：**

```dockerfile
# 在 Dockerfile 中创建用户
RUN groupadd -r appuser && useradd -r -g appuser -u 1000 appuser
USER 1000
```

或者使用distroless镜像（默认非 root）：

```yaml
image: gcr.io/distroless/static-debian12:nonroot
# distroless nonroot 镜像内置 UID 65532
```

#### 坑 2：`runAsNonRoot: true` 但镜像默认用户是 root

**症状：** Pod 创建失败，报错：`container has runAsNonRoot and image will run as root`。

**原因：** `runAsNonRoot: true` 会检查镜像的默认用户。如果镜像 Dockerfile 中没有 `USER` 指令（默认 root），且 SecurityContext 也没有指定 `runAsUser`，kubelet 就会拒绝。

**解决：** 明确指定 `runAsUser`：

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 1000    # ← 必须指定非 0 的 UID
```

#### 坑 3：开启 `readOnlyRootFilesystem` 后应用启动失败

**症状：** 应用尝试写文件时报 `Read-only file system`。

**原因：** 很多应用默认会在 `/tmp`、`/var/run`、`/var/cache`、`/var/log` 等目录写入临时文件。

**解决：** 把需要写入的路径挂载为 emptyDir：

```yaml
volumeMounts:
- name: tmp
  mountPath: /tmp
- name: run
  mountPath: /var/run
- name: cache
  mountPath: /var/cache/nginx
volumes:
- name: tmp
  emptyDir: {}
- name: run
  emptyDir: {}
- name: cache
  emptyDir: {}
```

> **💡 技巧：** 不确定应用往哪里写文件？先用 `readOnlyRootFilesystem: false` 跑起来，然后 `kubectl exec` 进去用 `find / -mmin -5 -type f` 找出最近 5 分钟被修改的文件，这些就是需要挂载的路径。

#### 坑 4：SELinux 导致 Pod 被拒绝

**症状：** 在启用了 SELinux enforcing 模式的节点上，Pod 启动失败，日志中有 `permission denied` 或 AVC denied 信息。

**原因：** SELinux 的类型标签不匹配，容器进程的 SELinux 上下文没有权限访问某些文件。

**解决：**

```bash
# 1. 查看节点上的 AVC 拒绝日志
ausearch -m avc -ts recent | grep denied

# 2. 如果确认是误报，可以用 audit2allow 生成策略模块
ausearch -m avc -ts recent | audit2allow -M my-app-policy
semodule -i my-app-policy.pp

# 3. 或者在 Pod 中设置正确的 SELinux 标签（需要特定权限）
```

```yaml
# Pod 中指定 SELinux 上下文
securityContext:
  seLinuxOptions:
    type: "container_t"    # 使用标准容器类型
```

> **注意：** 不要简单粗暴地把 SELinux 设为 permissive 或 disabled 来「解决」问题——那等于放弃了 SELinux 提供的安全保护。

#### 坑 5：`capabilities drop: [ALL]` 后应用功能异常

**症状：** 应用某些功能突然不工作了——比如不能绑定端口、不能发送信号、不能修改文件权限。

**原因：** 应用依赖的 capabilities 被全删了。

**解决：** 逐个排查并按需添加。常见的需要保留的 capabilities：

| 应用类型 | 通常需要的 capabilities |
|---------|----------------------|
| Web 服务器（80/443） | `NET_BIND_SERVICE` |
| 需要切换进程用户 | `SETUID`, `SETGID` |
| 需要修改文件权限 | `CHOWN`, `DAC_OVERRIDE` |
| 网络诊断工具 | `NET_RAW` |
| 绑定低于 1024 的端口 | `NET_BIND_SERVICE` |

> **排查方法：** 先只 `drop: [ALL]`，启动应用看报什么错，然后根据错误信息逐一添加。或者用 `capsh --print`（容器内运行）查看当前进程拥有的 capabilities。

#### 坑 6：PSA enforce=restricted 升级后老 Pod 全挂了

**症状：** 把 Namespace 从 baseline 切到 restricted 后，新的 Pod 创建失败，甚至 Deployment 滚动更新也卡住了。

**原因：** 已运行的 Pod 不受影响（PSA 只检查创建/更新时），但新的 Pod 必须满足 restricted 要求。

**解决（渐进式迁移策略）：**

```bash
# 第 1 步：先开 warn，看看有多少不合规
kubectl label namespace production \
  pod-security.kubernetes.io/warn=restricted --overwrite
# 观察几天 kubectl apply 的输出有没有 Warning

# 第 2 步：开 audit，在日志中确认不合规的 Pod
kubectl label namespace production \
  pod-security.kubernetes.io/audit=restricted --overwrite
# 检查审计日志中的 PodSecurity 相关记录

# 第 3 步：修复所有不合规的 Pod 配置
# 主要是加 runAsNonRoot、drop capabilities、加 seccompProfile

# 第 4 步：开 enforce
kubectl label namespace production \
  pod-security.kubernetes.io/enforce=restricted --overwrite
```

> **🎯 核心原则：** 安全策略的升级应该是**渐进的**——先 warn → 再 audit → 最后 enforce。不要一上来就 enforce，否则你会接到一堆告警电话 😅

---

## 六、总结：K8s 安全是分层的

走到这里，我们已经聊完了 K8s 安全体系的所有核心模块。让我们把视角拉高，看看整个安全架构：

```
┌──────────────────────────────────────────────────────────┐
│                  K8s 安全防护体系                          │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐ │
│  │  第 1 层：网络安全（NetworkPolicy）                    │ │
│  │  控制谁能和谁通信（第 21 篇）                           │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐ │
│  │  第 2 层：身份与权限（RBAC + ServiceAccount）          │ │
│  │  控制 API 访问权限（第 19-20 篇）                      │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐ │
│  │  第 3 层：容器运行时安全（SecurityContext + PSS/PSA）  │ │
│  │  控制容器自身的权限（本篇）                             │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐ │
│  │  基础：镜像安全 + 节点安全 + 密钥管理                   │ │
│  │  （这些是另外的大话题，后续系列再聊）                   │ │
│  └──────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

三层安全防护各司其职：

- **网络安全（NetworkPolicy）：** 控制 Pod 之间的**通信路径**——谁能连谁、能连什么端口。好比大楼里的门禁系统，控制谁可以进入哪些楼层。
- **身份与权限（RBAC/ServiceAccount）：** 控制**谁能操作 K8s API**——谁能创建 Pod、谁能修改 Deployment。好比员工工牌的权限等级，不同级别能做不同的事。
- **容器安全（SecurityContext/PSS）：** 控制**容器自身的能力**——以什么用户运行、能执行什么系统调用、能访问什么内核功能。好比每个房间里的保险柜锁，即使进了房间，也不能随便打开。

**任何一层缺失，整个安全体系都有漏洞。** 攻击者只需要找到一个突破口——可能是一个没有网络隔离的数据库 Pod，可能是一个拥有 cluster-admin 权限的 ServiceAccount，也可能是一个以 root 运行的特权容器。

### 实施路线图：从零到安全

如果你的集群目前还没有任何安全配置（说实话，很多人的集群都是这样），这里有一个**分阶段实施路线**：

**第 1 阶段（第 1 周）：摸底**
- 审计集群中所有 Pod 的安全配置
- 找出以 root 运行的、使用特权的、挂载 hostPath 的
- 用 `kubectl get pods -A -o jsonpath=...` 导出安全相关字段

**第 2 阶段（第 2-3 周）：Baseline**
- 所有 Namespace 设置 `enforce=baseline`
- 修复不合规的系统组件（或给 kube-system 豁免）
- 这一步影响最小，大多数应用天然满足 Baseline

**第 3 阶段（第 4-6 周）：逐步 Restricted**
- 先在 dev/staging 设置 `warn=restricted`
- 开发者修复警告，给 Pod 加上安全配置
- 确认无问题后切换到 `enforce=restricted`
- 最后在生产环境重复这个过程

**第 4 阶段（持续）：深度加固**
- 引入 Kyverno 或 OPA Gatekeeper 做更细粒度的策略控制
- 镜像签名验证（Cosign）
- 运行时安全监控（Falco）
- 定期安全审计

> **安全不是一蹴而就的，而是持续的过程。** 从 Baseline 开始，每一步都让集群更安全一点。就像锻炼身体——不需要第一天就跑马拉松，先从每天走一万步开始 🏃

### 本篇要点回顾

| 知识点 | 一句话总结 |
|-------|----------|
| SecurityContext | Pod/容器级别的安全配置清单 |
| runAsNonRoot + runAsUser | **最重要**的安全设置，不用 root 运行 |
| readOnlyRootFilesystem | 只读根文件系统，防止写入恶意文件 |
| capabilities drop: [ALL] | 先删全部权限，再按需添加 |
| seccompProfile: RuntimeDefault | 限制系统调用，内核层面的防护 |
| PSS 三个级别 | Privileged（裸奔）→ Baseline（穿衣）→ Restricted（全副武装） |
| PSA 三种模式 | enforce（拒绝）→ audit（记录）→ warn（警告） |
| 安全策略升级路径 | warn → audit → enforce，渐进式迁移 |

> **下一篇预告：** 我们将进入 **Helm 包管理** 的世界——告别手写几百行 YAML，用 Helm Chart 一键部署复杂应用。如果你觉得管理 K8s 资源像在拼乐青，那 Helm 就是给你一个完整的拼装说明书 📦
>
> **系列导航：** [从零开始学 Kubernetes - 目录](../index.md)

---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

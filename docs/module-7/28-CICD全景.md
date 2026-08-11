# K8s CI/CD 全景：从 Jenkins 到 GitOps，应用交付的终极形态

> 从零开始学 Kubernetes · 第 28 篇

你写完一段代码，`git push`。然后呢？

在传统世界里，接下来的故事可能是这样的：

1. 找运维提工单："帮我部署一下新版本"
2. 运维登录服务器，`scp` 上传 jar 包
3. 停服务、替换文件、启动服务
4. 发现报错，回滚——发现没有备份
5. 凌晨三点在群里道歉

而在 K8s 世界里，理想的故事应该是这样的：

1. `git push` 到仓库
2. CI 管道自动触发：单元测试 → 代码扫描 → 构建镜像 → 推送到镜像仓库
3. CD 管道自动接管：更新 K8s 中的镜像版本 → 滚动更新 → 健康检查通过 → 完成
4. 出问题？一键回滚，Git 里改一行配置，30 秒恢复

从"人工搬运"到"全自动交付"，这就是 **CI/CD** 在 K8s 场景下要解决的核心问题。这篇文章从基础概念讲到 GitOps 完整实践，覆盖工具选型、流水线搭建、多环境管理、安全加固和踩坑经验。

---

## 目录

- [一、CI/CD 到底是什么？拆开看](#一cicd-到底是什么拆开看)
- [二、演进路线：从手动到 GitOps](#二演进路线从手动到-gitops)
- [三、主流工具矩阵](#三主流工具矩阵)
- [四、CI 实战：构建流水线从零搭建](#四ci-实战构建流水线从零搭建)
- [五、CD 实战：Argo CD 搭建 GitOps 流水线](#五cd-实战argo-cd-搭建-gitops-流水线)
- [六、一条完整的 CI/CD 流水线实例](#六一条完整的-cicd-流水线实例)
- [七、环境管理：多环境怎么搞](#七环境管理多环境怎么搞)
- [八、Tekton：K8s 原生 CI/CD](#八tektonk8s-原生-cicd)
- [九、安全防线：CI/CD 中的关键实践](#九安全防线cicd-中的关键实践)
- [十、生产环境踩坑指南](#十生产环境踩坑指南)
- [十一、监控与可观测性](#十一监控与可观测性)
- [总结](#总结)

---

## 一、CI/CD 到底是什么？拆开看

### CI（Continuous Integration）= 持续集成

**核心思想：频繁地把代码合并到主干，每次合并都跑一遍自动化检查。**

过去：一个月合并一次代码，上线前集中测试。10 个开发挤在一个会议室里搞到凌晨四点做代码合并。冲突满天飞，bug 堆成山。

CI 的做法是把痛苦分摊到每一天：

```
开发者 push 代码
    ↓
自动触发 CI Pipeline
    ↓
    ├── 编译/构建
    ├── 单元测试
    ├── 代码质量扫描（SonarQube / golangci-lint）
    ├── 依赖漏洞检查（Trivy）
    └── 构建 Docker 镜像
    ↓
推送镜像到 Registry（Harbor / ACR / ECR）
```

CI Pipeline 的每一步都应该是**自动化的**、**可重复的**。任何一步失败，整个流水线停止，开发者立刻收到通知（邮件/钉钉/飞书/Slack），修复后重新提交。

**关键指标：构建一次要多久？**

| 构建时间 | 开发者体验 | 建议 |
|----------|-----------|------|
| < 5 分钟 | 😍 完美，频繁提交无压力 | 目标 |
| 5-10 分钟 | 😐 可以接受，偶尔偷懒 | 优化缓存 |
| 10-20 分钟 | 😡 影响效率，减少提交频率 | 必须优化 |
| > 20 分钟 | 🤮 彻底摆烂，CI 形同虚设 | 推倒重来 |

超过 10 分钟，开发者就不愿意频繁提交了。而不频繁提交，CI 的意义就大打折扣。

### CD（Continuous Delivery / Deployment）= 持续交付/部署

这里有一个容易混淆的分支：

| | Continuous Delivery（持续交付） | Continuous Deployment（持续部署） |
|---|---|---|
| **区别** | 自动到**准生产**，上生产需**手动审批** | 从代码到生产**全程自动** |
| **适用** | 金融/医疗等需要审批的行业 | 互联网/内部系统，追求速度 |
| **风险** | 中等（有人工把关） | 高（需要完善的自动化测试覆盖） |
| **审批** | 有（按钮/Slack 命令） | 无 |
| **代表公司** | 银行、保险、医疗 SaaS | Netflix、Etsy、Facebook |

一个类比：**Delivery** 像自助餐厅——菜做好了放台面上，你决定什么时候端上去；**Deployment** 像自动售货机——投币（push 代码）后商品自动掉出来。

CD 在 K8s 场景下的典型流程：

```
新镜像推送到 Registry
    ↓
    ├── 更新 Deployment 的镜像版本
    ├── 滚动更新（RollingUpdate）
    ├── 健康检查验证（Readiness/Liveness）
    ├── 自动化测试（Smoke Test / E2E Test）
    └── 失败自动回滚
    ↓
发布完成 / 通知（钉钉/飞书/Slack）
```

**一句话总结：CI 负责把代码变成可部署的镜像，CD 负责把镜像安全地放到生产环境。**

### CI/CD 与 K8s 的天作之合

K8s 的核心 API 是**声明式**的——你告诉 K8s "我要 3 个 Pod 跑 v1.2.3 镜像"，CD 只需改 YAML 里的镜像版本，K8s 自动处理滚动更新、健康检查、流量切换。比传统虚拟机部署简单了几个数量级。

---

## 二、演进路线：从手动到 GitOps

### 第一代：脚本驱动（Shell + Cron）

```bash
#!/bin/bash
# deploy.sh — 早期部署脚本
docker build -t registry.example.com/myapp:v1.2 .
docker push registry.example.com/myapp:v1.2
kubectl set image deployment/myapp \
  myapp=registry.example.com/myapp:v1.2 \
  --namespace=production
```

用 Jenkins 定时或手动触发。简单直接，但问题很多：

| 问题 | 真实后果 |
|------|----------|
| 状态不可追踪 | 回滚时不知道上一个版本号 |
| 回滚困难 | 运维半夜搞错版本，旧 bug 复现 |
| 权限混乱 | 实习生误删生产 namespace |
| 环境漂移 | "我这本地好好的"经典场景 |
| 无审计 | 出了事故无法追责 |
| 单点故障 | Jenkins Master 磁盘满，全公司停止部署 |

### 第二代：模板驱动（Helm）

```bash
helm upgrade --install myapp ./charts/myapp \
  --set image.tag=v1.2 \
  --namespace production
```

Helm 让配置版本化，回滚方便（`helm rollback`）。进步很大，但仍有结构性问题：

- **配置漂移**：有人 `kubectl edit` 改了线上资源，Git 中的配置和集群不一致。紧急修改后忘了同步回 Git，下次部署覆盖了修改
- **权限风险**：流水线需要集群 admin 权限。Token 泄露 = 集群沦陷
- **审计困难**：流水线日志可能被清理，合规审计拿不出记录
- **回滚不精确**：Registry tag 被覆盖，回滚拉到错误镜像

### 第三代：GitOps（Git + Declarative + Agents）

GitOps 不是某个具体工具，而是一套理念。核心原则：**Git 是唯一的事实来源（Single Source of Truth）。**

三个支柱：
1. **所有配置都在 Git 里** —— K8s 资源 YAML、Helm values、Kustomize overlays，全部版本化管理
2. **任何变更都通过 Git 操作** —— 改配置 = 提 PR，Review 通过后 Merge，自动部署
3. **集群状态自动同步 Git** —— Agent 持续比较 Git "期望状态"和集群 "实际状态"，发现差异自动修复

```
开发者改代码 + 改 K8s 配置 → push 到 Git（提 PR）
    ↓
PR Review 通过，Merge
    ↓
GitOps Agent（Argo CD / Flux）检测变更
    ↓
比较 Git 期望状态 vs 集群实际状态
    ↓
发现差异 → 自动同步（或告警后审批）
    ↓
集群状态 = Git 中的声明
```

和传统 CI/CD 的根本区别：

| 维度 | 传统 CI/CD | GitOps |
|------|-----------|--------|
| **推送 vs 拉取** | CI **推**配置到集群 | Agent **拉**配置到集群 |
| **权限模型** | 流水线需要集群写权限 | Agent 在集群内运行，CI 不需要集群权限 |
| **网络方向** | CI → 集群（需打通网络） | Agent → Git（只需出站） |
| **状态一致性** | 可能漂移 | 自动收敛 |
| **回滚** | 重跑流水线 | `git revert`，Agent 自动回滚 |
| **审计** | 流水线日志（可能丢失） | Git History（永久保存） |
| **灾难恢复** | 从备份恢复 | 新集群接入 GitOps = 自动重建 |

#### GitOps 收敛机制

Agent 的核心是**控制循环（Reconciliation Loop）**，和 K8s Controller 模式一致：

```
┌──────────────────────────────────────────────┐
│         GitOps Agent 控制循环                  │
├──────────────────────────────────────────────┤
│   ┌──────────┐   diff   ┌──────────────┐     │
│   │ Git Repo  │◄───────►│ K8s Cluster  │     │
│   │ (Desired) │         │ (Actual)     │     │
│   └────┬─────┘         └──────┬───────┘     │
│        │   ┌────────────┐     │              │
│        └──►│ Sync Engine │◄────┘              │
│            │ if diff:    │                   │
│            │  apply /    │                   │
│            │  alert      │                   │
│            └────────────┘                   │
│   每 3 分钟（可配置）循环一次                   │
└──────────────────────────────────────────────┘
```

即使有人偷偷 `kubectl edit` 了生产 Deployment，Agent 也会在下一个循环检测到差异并自动恢复——**自动收敛**。

---

## 三、主流工具矩阵

### CI 工具（构建镜像）

| 工具 | 类型 | 优点 | 缺点 | 推荐场景 |
|------|------|------|------|----------|
| **GitHub Actions** | SaaS | GitHub 深度集成，插件丰富，YAML 简洁 | 依赖 GitHub，国内访问慢 | GitHub 项目 |
| **GitLab CI** | 自托管/SaaS | DevOps 全流程一体，DAG Pipeline | 资源消耗大 | 企业级项目 |
| **Jenkins** | 自托管 | 插件宇宙（1800+），极度灵活 | 配置复杂，维护成本高 | 遗留系统 |
| **Tekton** | K8s 原生 | Step 即 CRD，K8s 无缝集成 | 学习曲线陡 | K8s 深度用户 |
| **Drone** | 自托管 | 配置简单，Docker-first | 功能简单 | 中小团队 |

#### GitHub Actions vs GitLab CI 对比

| 维度 | GitHub Actions | GitLab CI |
|------|---------------|-----------|
| 配置文件 | `.github/workflows/*.yml` | `.gitlab-ci.yml` |
| 并行 | `strategy.matrix` 矩阵构建 | `parallel:` + `needs:` DAG |
| 缓存 | `actions/cache` | 内置 cache/artifact |
| Secret 管理 | Repo / Org / Environment | Project / Group / Instance |
| 免费额度 | 2000 分钟/月 | 400 分钟/月（私有） |
| 国内速度 | 慢（需代理或 Self-hosted） | 自托管速度正常 |

### CD 工具（部署到集群）

| 工具 | 类型 | 优点 | 缺点 | 推荐场景 |
|------|------|------|------|----------|
| **Argo CD** | GitOps | UI 强大，多集群，CNCF 毕业 | 需部署 Operator | GitOps 首选 |
| **Flux** | GitOps | 轻量，CNCF 毕业 | UI 弱 | 资源敏感场景 |
| **Helm** | 包管理 | Chart 共享生态 | 不是 GitOps | 模板化部署 |
| **Spinnaker** | 企业级 | 多云，审批流，金丝雀 | 过于复杂 | 大型企业 |

#### Argo CD vs Flux 对比

| 维度 | Argo CD | Flux |
|------|---------|------|
| UI | ✅ 强大 Web UI + CLI | ❌ 基本无 UI |
| 多集群 | 原生支持 | 需额外配置 |
| 资源消耗 | ~500MB RAM | ~100MB RAM |
| 学习曲线 | 中等（UI 帮助大） | 偏高（纯声明式） |
| 通知 | 内置 + 插件 | 内置 Provider（钉钉/飞书/Slack） |

**选型建议：喜欢可视化选 Argo CD，喜欢纯 CLI 选 Flux。两者都是 CNCF 毕业项目。**

### 镜像仓库

| 工具 | 特点 | 推荐场景 |
|------|------|----------|
| **Harbor** | 开源企业级，Trivy 扫描 + Cosign 签名 + RBAC | 私有部署 |
| **ACR（阿里云）** | 国内快，免维护 | 国内项目 |
| **ECR（AWS）** | AWS 无缝集成 | AWS 用户 |
| **Docker Hub** | 个人够用（有速率限制） | 个人项目 |

### 流程编排全景

```
GitHub / GitLab
    ↓ push
GitHub Actions / GitLab CI     ← CI 阶段
    ├── 代码检查（ESLint / golangci-lint）
    ├── 单元测试
    ├── SAST 静态安全扫描
    ├── Trivy 镜像漏洞扫描
    └── Build → Push to Harbor
    ↓
Argo CD / Flux                 ← CD 阶段（GitOps）
    ├── 监控 Git 仓库变更
    ├── 自动同步到 K8s 集群
    └── 健康检查 + 自动回滚
    ↓
Grafana / Prometheus           ← 可观测性
```

---

## 四、CI 实战：构建流水线从零搭建

### 4.1 GitHub Actions 版

创建 `.github/workflows/ci.yaml`：

```yaml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  REGISTRY: registry.example.com
  IMAGE_NAME: myapp

jobs:
  # Stage 1: 代码检查 + 单元测试
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Setup Go
        uses: actions/setup-go@v5
        with:
          go-version: '1.22'
          cache: true
      - name: Run linter
        uses: golangci/golangci-lint-action@v6
        with:
          version: latest
      - name: Run unit tests
        run: |
          go test -v -race -coverprofile=coverage.out ./...
          go tool cover -func=coverage.out

  # Stage 2: 构建镜像 + 安全扫描
  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build Docker image
        run: |
          docker build \
            -t $REGISTRY/$IMAGE_NAME:${{ github.sha }} \
            -t $REGISTRY/$IMAGE_NAME:latest .
      - name: Run Trivy vulnerability scan
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: $REGISTRY/$IMAGE_NAME:${{ github.sha }}
          severity: 'CRITICAL,HIGH'
          exit-code: '1'
      - name: Login to Registry
        if: github.ref == 'refs/heads/main'
        run: echo ${{ secrets.REGISTRY_PASSWORD }} | \
          docker login $REGISTRY \
          -u ${{ secrets.REGISTRY_USER }} --password-stdin
      - name: Push image
        if: github.ref == 'refs/heads/main'
        run: docker push $REGISTRY/$IMAGE_NAME:${{ github.sha }}

  # Stage 3: 更新 GitOps 仓库镜像 Tag
  update-manifest:
    needs: build
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          repository: myorg/k8s-manifests
          token: ${{ secrets.GITOPS_TOKEN }}
      - name: Update image tag
        run: |
          cd production
          sed -i "s|image:.*|image: $REGISTRY/$IMAGE_NAME:${{ github.sha }}|" deployment.yaml
          git config user.name "github-actions[bot]"
          git config user.email "actions@github.com"
          git add deployment.yaml
          git commit -m "ci: update myapp to ${{ github.sha }}"
          git push
```

**关键设计决策：**

1. **镜像 tag 用 Git commit SHA**（`github.sha`），不用 `latest`。SHA 天然绑定代码版本，审计清晰，回滚精确
2. **CI 和 CD 仓库分离**。代码仓库管代码，GitOps 仓库管 K8s 配置，职责清晰
3. **安全扫描阻断发布**。`exit-code: '1'` 有高危漏洞时流水线失败
4. **只有 main 分支推送镜像**。PR 只跑测试不推送

### 4.2 GitLab CI 版

```yaml
# .gitlab-ci.yml
stages: [test, build, deploy]

variables:
  REGISTRY: registry.example.com
  IMAGE_NAME: myapp
  IMAGE_TAG: $CI_COMMIT_SHA

unit-test:
  stage: test
  image: golang:1.22-alpine
  cache:
    key: ${CI_COMMIT_REF_SLUG}
    paths: [.go-pkg-mod/]
  script:
    - go test -v -race -coverprofile=coverage.out ./...
  artifacts:
    paths: [coverage.out]
    expire_in: 1 week

build-image:
  stage: build
  image: docker:24
  services: [docker:24-dind]
  only: [main]
  before_script:
    - echo $CI_REGISTRY_PASSWORD | docker login -u $CI_REGISTRY_USER $REGISTRY --password-stdin
  script:
    - docker build -t $REGISTRY/$IMAGE_NAME:$IMAGE_TAG .
    - docker run --rm aquasec/trivy image --severity HIGH,CRITICAL --exit-code 1 $REGISTRY/$IMAGE_NAME:$IMAGE_TAG
    - docker push $REGISTRY/$IMAGE_NAME:$IMAGE_TAG

update-manifest:
  stage: deploy
  only: [main]
  script:
    - git clone https://oauth2:$GITOPS_TOKEN@gitlab.com/myorg/k8s-manifests.git
    - cd k8s-manifests/production
    - sed -i "s|image:.*|image: $REGISTRY/$IMAGE_NAME:$IMAGE_TAG|" deployment.yaml
    - git config user.name "gitlab-ci"
    - git commit -am "ci: update myapp to $IMAGE_TAG"
    - git push
```

### 4.3 Dockerfile 最佳实践

CI 构建速度很大程度上取决于 Dockerfile 质量：

```dockerfile
# 多阶段构建 + 层缓存优化
FROM node:18-alpine AS builder
WORKDIR /app
# 先复制依赖文件，利用层缓存
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
# 再复制源码（频繁变化）
COPY . .
RUN pnpm build

# 最终镜像：只含运行时文件
FROM node:18-alpine
RUN addgroup -S app && adduser -S app -G app
WORKDIR /app
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/node_modules ./node_modules
USER app
EXPOSE 8080
CMD ["node", "dist/server.js"]
```

**关键优化点：** 先 COPY 依赖文件再 COPY 源码 → 依赖变化少，缓存命中率高。多阶段构建 → 最终镜像不含编译工具，体积小。

---

## 五、CD 实战：Argo CD 搭建 GitOps 流水线

### 5.1 安装 Argo CD

```bash
kubectl create namespace argocd
kubectl apply -n argocd \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# 获取初始密码
kubectl -n argocd get secret argocd-initial-admin-secret \
  -o jsonpath="{.data.password}" | base64 -d

# 端口转发访问 UI
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

### 5.2 创建 Application

```yaml
# argocd-app.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp-production
  namespace: argocd
spec:
  source:
    repoURL: https://github.com/myorg/k8s-manifests
    targetRevision: main
    path: production
  destination:
    server: https://kubernetes.default.svc
    namespace: production
  syncPolicy:
    automated:                        # 自动同步
      prune: true                     # 删除 Git 中已删除的资源
      selfHeal: true                  # 自动修复手动修改
    syncOptions:
      - CreateNamespace=true
```

### 5.3 同步模式

| 模式 | 行为 | 适用环境 |
|------|------|----------|
| **Auto Sync** | Git 变更自动部署 | 开发、测试 |
| **Manual Sync** | 需人工点击 Sync | 生产环境 |

生产推荐 Manual Sync——Git 变更不自动部署，需在 UI 或 CLI 手动触发：

```bash
argocd app sync myapp-production
argocd app get myapp-production     # 查看同步状态
```

### 5.4 App-of-Apps 模式

管理几十个微服务时，用"父 Application"管理多个"子 Application"：

```text
k8s-manifests/
└── argocd/
    └── apps/
        ├── myapp.yaml
        ├── user-service.yaml
        ├── order-service.yaml
        └── nginx-ingress.yaml
```

父 Application 指向 `argocd/apps/` 目录，Argo CD 自动发现并部署所有子 Application。

---

## 六、一条完整的 CI/CD 流水线实例

### 6.1 K8s 部署配置（Git 管理）

```yaml
# production/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
  namespace: production
spec:
  replicas: 3
  strategy:
    rollingUpdate:
      maxSurge: 1           # 滚动更新最多多出 1 个 Pod
      maxUnavailable: 0      # 不允许有 Pod 不可用 → 零停机
  selector:
    matchLabels:
      app: myapp
  template:
    metadata:
      labels:
        app: myapp
    spec:
      containers:
        - name: myapp
          image: registry.example.com/myapp:PLACEHOLDER_IMAGE_TAG
          ports:
            - containerPort: 8080
          livenessProbe:
            httpGet: { path: /health, port: 8080 }
            initialDelaySeconds: 10
            periodSeconds: 15
          readinessProbe:
            httpGet: { path: /ready, port: 8080 }
            initialDelaySeconds: 5
            periodSeconds: 10
          resources:
            requests: { cpu: 100m, memory: 128Mi }
            limits: { cpu: 500m, memory: 512Mi }
          securityContext:
            runAsNonRoot: true
            runAsUser: 1000
            readOnlyRootFilesystem: true
            allowPrivilegeEscalation: false
```

**配置要点：** `maxSurge: 1, maxUnavailable: 0` 实现零停机滚动更新；双探针保证流量只打到就绪的 Pod；securityContext 安全加固。

### 6.2 完整流程图

```
开发者 ── push ──► CI (GitHub Actions)
                    ├── test/lint
                    ├── build image
                    ├── trivy scan
                    └── push to Registry
                         │
                    update GitOps repo
                    (sed + git push)
                         │
                    GitOps 仓库
                    deployment.yaml
                    image: abc123
                         │
                    Argo CD 检测变更
                    diff → sync
                    kubectl apply
                         │
                    K8s 集群
                    RollingUpdate
                    Health Check ✅
                         │
                    飞书/钉钉通知
                    "部署成功 🎉"
```

---

## 七、环境管理：多环境怎么搞

真实项目至少 3 个环境：开发、测试、生产。怎么用一套配置管理多个环境？

### 方案一：多分支

```
main    → 生产环境
staging → 测试环境
dev     → 开发环境
```

简单直接，但分支多维护成本高，容易合并冲突。小项目可以用。

### 方案二：Kustomize overlays（⭐ 推荐）

```text
k8s/
├── base/                  ← 公共配置
│   ├── deployment.yaml
│   ├── service.yaml
│   └── kustomization.yaml
├── overlays/
│   ├── dev/               ← 开发环境覆盖
│   │   ├── kustomization.yaml
│   │   └── patches.yaml   # replicas: 1
│   ├── staging/           ← 测试环境覆盖
│   │   ├── kustomization.yaml
│   │   └── patches.yaml   # replicas: 2
│   └── production/        ← 生产环境覆盖
│       ├── kustomization.yaml
│       ├── patches.yaml   # replicas: 5
│       └── hpa.yaml       # HPA 配置
```

base `kustomization.yaml`：

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - deployment.yaml
  - service.yaml
```

production `overlays/production/kustomization.yaml`：

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../../base
  - hpa.yaml               # 生产环境加 HPA

# 修改副本数和资源限制
patches:
  - target:
      kind: Deployment
      name: myapp
    patch: |-
      - op: replace
        path: /spec/replicas
        value: 5
      - op: replace
        path: /spec/template/spec/containers/0/resources/requests/cpu
        value: 200m

# 替换镜像
images:
  - name: myapp
    newName: registry.example.com/myapp
    newTag: v1.2.3

# 添加生产环境标签
commonLabels:
  env: production
```

每个 overlay 只写**差异部分**，Kustomize 运行时自动合并：

```bash
# 渲染不同环境的最终配置
kustomize build k8s/overlays/dev
kustomize build k8s/overlays/staging
kustomize build k8s/overlays/production

# Argo CD 中只需指定不同路径
# dev:      path: k8s/overlays/dev
# staging:  path: k8s/overlays/staging
# prod:     path: k8s/overlays/production
```

### 方案三：Helm values 文件

```text
charts/myapp/
├── Chart.yaml
├── templates/
│   ├── deployment.yaml
│   └── service.yaml
└── values/
    ├── dev.yaml           # replicas: 1, resources: 小
    ├── staging.yaml       # replicas: 2, resources: 中
    └── production.yaml    # replicas: 5, HPA: 开启
```

```bash
helm upgrade --install myapp ./charts/myapp \
  -f values/production.yaml \
  --namespace production
```

### Kustomize vs Helm 怎么选？

| 维度 | Kustomize | Helm |
|------|-----------|------|
| **学习成本** | 低（纯 YAML） | 中（Go template 语法） |
| **模板化** | 无模板，用 overlay + patch | 强大的 Go template |
| **多环境** | overlay 天然支持 | values 文件 |
| **生态** | K8s 内置（`kubectl apply -k`） | Chart 生态丰富 |
| **适用** | 内部应用配置管理 | 分发和复用（如开源项目） |

**建议：内部应用用 Kustomize，需要分发给外部用 Helm Chart。**

---

## 八、Tekton：K8s 原生 CI/CD

如果你想让 CI/CD 完全在 K8s 内运行，Tekton 是首选。它是 CNCF 项目，每个构建步骤都是 K8s CRD。

### 核心概念

| 概念 | 类比 | 说明 |
|------|------|------|
| **Task** | 函数 | 一组有序的 Step，每个 Step 是
 一个容器 |
| **Pipeline** | 程序 | 多个 Task 组成的 DAG |
| **PipelineRun** | 进程 | Pipeline 的一次实际执行 |
| **TaskRun** | 线程 | Task 的一次实际执行 |

### Tekton Task 示例

```yaml
apiVersion: tekton.dev/v1beta1
kind: Task
metadata:
  name: build-and-push
spec:
  params:
    - name: image-tag
      type: string
    - name: registry
      type: string
  workspaces:
    - name: source             # 代码挂载点
  steps:
    - name: build
      image: golang:1.22-alpine
      workingDir: $(workspaces.source.path)
      script: |
        go build -o myapp ./cmd/server
    - name: docker-build
      image: docker:24
      workingDir: $(workspaces.source.path)
      script: |
        docker build -t $(params.registry)/myapp:$(params.image-tag) .
        docker push $(params.registry)/myapp:$(params.image-tag)
```

### Tekton Pipeline 示例

```yaml
apiVersion: tekton.dev/v1beta1
kind: Pipeline
metadata:
  name: ci-pipeline
spec:
  params:
    - name: image-tag
      type: string
  workspaces:
    - name: shared-source
  tasks:
    - name: test
      taskRef:
        name: unit-test
      workspaces:
        - name: source
          workspace: shared-source
    - name: build
      runAfter: [test]           # test 通过后执行
      params:
        - name: image-tag
          value: $(params.image-tag)
      taskRef:
        name: build-and-push
      workspaces:
        - name: source
          workspace: shared-source
```

Tekton 的优势在于一切都是 K8s 原生资源，可以用 `kubectl get pipelineruns` 查看 CI 状态，和 K8s RBAC、网络策略无缝集成。但学习曲线陡，适合 K8s 重度用户。

### Flux CD 简明教程

说完 Tekton 和 Argo CD，来快速过一下 Flux CD 的基本用法。Flux 的哲学是"一切皆代码，代码即配置"。

#### 安装 Flux

```bash
# 安装 flux CLI
brew install fluxcd/tap/flux   # macOS
# 或
curl -s https://fluxcd.io/install.sh | sudo bash

# 检查集群是否满足要求
flux check --pre

# 安装 Flux 到集群
flux bootstrap github \
  --owner=myorg \
  --repository=k8s-manifests \
  --branch=main \
  --path=clusters/production
```

#### 创建 Flux Kustomization（同步配置）

```yaml
# Flux 的 Kustomization 不是 Kustomize，而是 Flux 的同步概念
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata:
  name: myapp
  namespace: flux-system
spec:
  sourceRef:
    kind: GitRepository
    name: k8s-manifests
  path: ./production
  interval: 3m           # 每 3 分钟检查一次 Git
  prune: true            # 删除 Git 中已删除的资源
  healthChecks:
    - apiVersion: apps/v1
      kind: Deployment
      name: myapp
      namespace: production
```

#### Flux vs Argo CD 场景选择

| 场景 | 推荐 | 原因 |
|------|------|------|
| 需要 Web UI 可视化 | Argo CD | Flux UI 弱 |
| 资源受限的集群 | Flux | 更轻量 |
| 多集群管理 | Argo CD | 原生多集群支持 |
| 纯 Git 驱动，偏好声明式 | Flux | 配置即代码 |
| 需要通知到钉钉/飞书 | Flux | 内置通知 Provider |
| 团队刚接触 GitOps | Argo CD | UI 降低学习曲线 |

---

## 九、安全防线：CI/CD 中的关键实践

CI/CD 把"改代码到上线"缩短到几分钟，既是优势也是风险。一条不安全的流水线 = 攻击者的后门。

### 9.1 镜像安全扫描

每次构建必须跑漏洞扫描，**高危漏洞阻断发布**：

```bash
# Trivy 扫描镜像
trivy image --severity HIGH,CRITICAL --exit-code 1 \
  registry/myapp:v1.2.3

# 扫描 K8s 配置（检测 YAML 中的安全风险）
trivy config k8s/

# 扫描文件系统（CI 中检查依赖）
trivy fs --severity HIGH,CRITICAL ./
```

推荐在 CI 中集成多层扫描：

| 扫描层 | 工具 | 作用 |
|--------|------|------|
| SAST | SonarQube / CodeQL | 静态代码分析 |
| 依赖扫描 | Trivy / Snyk | 第三方库漏洞 |
| 镜像扫描 | Trivy / Grype | 容器镜像漏洞 |
| IaC 扫描 | Trivy / Checkov | K8s 配置安全 |
| 密钥扫描 | Gitleaks / TruffleHog | 代码中泄露的密钥 |

### 9.2 最小权限原则

| 角色 | 应有的权限 | 不应有的权限 |
|------|-----------|-------------|
| 开发者 | push 代码到 Git | 直接访问集群 |
| CI Pipeline | push 镜像到 Registry | 访问 K8s 集群 |
| Argo CD Agent | 读 Git + 写集群 | 管理其他命名空间 |
| 紧急运维 | 临时集群权限 | 永久 admin |

**核心原则：CI 不应该直接 `kubectl apply` 到集群。CI 只负责构建产物，部署交给 CD（GitOps）。** 这是最重要的安全边界。

### 9.3 镜像签名与验证

生产环境镜像应做签名验证，防止供应链攻击（镜像被篡改）：

```bash
# 生成签名密钥
cosign generate-key-pair

# 签名镜像
cosign sign --key cosign.key \
  registry/myapp:sha256abc123

# K8s 中验证（需 admission controller）
cosign verify --key cosign.pub \
  registry/myapp:sha256abc123
```

K8s 中用 **Kyverno** 或 **OPA Gatekeeper** 强制只允许运行已签名镜像：

```yaml
# Kyverno 策略：拒绝未签名镜像
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-image-signatures
spec:
  rules:
    - name: verify-signature
      match:
        resources:
          kinds: [Pod]
      verifyImages:
        - imageReferences:
            - "registry.example.com/*"
          attestors:
            - entries:
                - keys:
                    publicKeys: |
                      -----BEGIN PUBLIC KEY-----
                      ...
                      -----END PUBLIC KEY-----
```

### 9.4 Secret 管理

CI/CD 中需要管理大量 Secret（Registry 密码、API Token、数据库密码）。最佳实践：

| 方案 | 说明 | 推荐度 |
|------|------|--------|
| **GitHub Actions Secrets** | GitHub 托管，简单 | ⭐⭐⭐ |
| **HashiCorp Vault** | 集中式密钥管理，动态密钥 | ⭐⭐⭐⭐⭐ |
| **Sealed Secrets** | 加密后存 Git，K8s 中解密 | ⭐⭐⭐⭐ |
| **External Secrets Operator** | 从 Vault/AWS SM 同步到 K8s Secret | ⭐⭐⭐⭐ |
| **SOPS + age** | 加密 YAML 文件存 Git | ⭐⭐⭐⭐ |

**永远不要把明文 Secret 写在 YAML 或代码中。**

---

## 十、生产环境踩坑指南

### 坑一：镜像 Tag 用 latest 🔴

**现象：** 生产跑的是哪个版本？不知道。回滚回哪个版本？也不知道。两个开发者同时构建，latest tag 互相覆盖。

**对策：** 全程用 Git commit SHA 或语义化版本（`v1.2.3`），**永远不要在生产用 `latest`。**

```bash
# ❌ 危险
docker build -t myapp:latest .
docker push myapp:latest

# ✅ 正确
docker build -t myapp:$(git rev-parse --short HEAD) .
docker push myapp:$(git rev-parse --short HEAD)
```

### 坑二：CI 构建太慢 🟡

**现象：** 每次构建 15 分钟，开发者 push 后去倒咖啡，CI 跑一半被下一个 push 打断。

**对策：**

1. **多阶段构建 + 层缓存**（Dockerfile 优化）
2. **并行跑测试**（矩阵构建）
3. **构建缓存**（GitHub Actions cache / Gradle Build Cache / pnpm store）
4. **只构建变更的模块**（Monorepo 中尤其重要）

```yaml
# GitHub Actions 矩阵并行测试
strategy:
  matrix:
    package: [auth, user, order, payment]
steps:
  - run: go test ./pkg/${{ matrix.package }}/...
```

### 坑三：回滚策略不完善 🔴

**现象：** 发布出问题，手忙脚乱改配置，越改越糟。回滚需要重新跑 CI 流水线，等 10 分钟。

**对策：** GitOps 天然解决回滚——`git revert` 那个 commit，Argo CD 自动同步回滚。比手动操作快 10 倍。

```bash
# GitOps 回滚只需两步
git revert HEAD
git push

# Argo CD 自动检测到变更，自动同步回滚
# 全程 < 1 分钟
```

对比传统回滚：

| 步骤 | 传统回滚 | GitOps 回滚 |
|------|---------|-------------|
| 1 | 找上次版本号 | `git revert HEAD` |
| 2 | 重跑 CI 流水线 | `git push` |
| 3 | 手动 kubectl apply | （自动同步） |
| 4 | 验证 | （自动验证） |
| 耗时 | 10-30 分钟 | < 1 分钟 |
| 出错概率 | 高（人为操作） | 极低（自动化） |

### 坑四：缺少发布审批 🟡

**现象：** 开发分支代码直接发布到生产了，因为 CD 是全自动的。

**对策：** 生产用 Continuous Delivery（非 Deployment），Argo CD 配置 **Manual Sync**：

```yaml
syncPolicy:
  # 不配置 automated = Manual Sync
  # 需要人工在 UI 点击 Sync 才部署
```

或者用 **Argo CD Applications of Applications + Sync Wave** 控制部署顺序。

### 坑五：数据库 Migration 和部署不同步 🔴

**现象：** 新版本代码需要新的数据库 Schema，但 Migration 先跑了（旧版本 Pod 还在处理请求），导致大量 500 错误。

**对策：** 采用**向后兼容的 Migration 策略**：

1. 先部署兼容新旧版本的代码（同时支持新旧 Schema）
2. 跑数据库 Migration
3. 部署使用新 Schema 的代码
4. 清理旧字段

```
Step 1: 部署 v1.1（兼容 v1.0 和 v1.2 的 Schema）
Step 2: 执行 DB Migration（v1.0 Schema → v1.2 Schema）
Step 3: 部署 v1.2（只兼容 v1.2 的 Schema）
Step 4: 下次 Migration 清理 v1.0 的兼容字段
```

### 坑六：Secret 硬编码在 YAML 中 🔴

**现象：** 开发者为了方便，把数据库密码直接写在 `deployment.yaml` 里，push 到 Git。密码泄露。

**对策：** 使用 Sealed Secrets 或 External Secrets Operator：

```bash
# Sealed Secrets：加密后存 Git
echo -n 'mypassword' | kubectl create secret generic db-password \
  --dry-run=client --from-file=password=/dev/stdin -o yaml | \
  kubeseal --controller-namespace=kube-system -o yaml > db-password-sealed.yaml

# 加密后的 YAML 可以安全存入 Git
# 只有目标集群中的 Sealed Secrets Controller 能解密
```

### 坑七：没有自动化测试就上 Continuous Deployment 🟠

**现象：** 团队听说 Continuous Deployment 很酷，直接跳过测试覆盖率，结果 bug 自动部署到生产。

**对策：** 在上 Continuous Deployment 之前，确保有：
- 单元测试覆盖率 > 70%
- 关键路径的集成测试
- Smoke Test（部署后自动验证核心功能）
- 生产环境的健康检查和告警

### 坑八：GitOps 仓库结构混乱 🟡

**现象：** 所有环境的配置堆在一个目录里，谁也分不清哪些文件属于哪个环境。

**对策：** 从一开始就规划好仓库结构：

```text
k8s-manifests/
├── infrastructure/        ← 基础设施（Ingress, Cert-Manager）
│   ├── base/
│   └── overlays/
│       ├── staging/
│       └── production/
├── apps/                  ← 应用
│   ├── myapp/
│   │   ├── base/
│   │   └── overlays/
│   │       ├── dev/
│   │       ├── staging/
│   │       └── production/
│   └── user-service/
│       └── ...
└── argocd/               ← Argo CD Applications
    ├── staging/
    └── production/
```

---

## 十一、监控与可观测性

部署不是终点，你需要知道部署后系统是否健康。

### 关键指标

| 指标 | 工具 | 告警阈值 |
|------|------|----------|
| **部署频率** | Argo CD / GitHub | 突然下降可能说明流水线有问题 |
| **部署耗时** | Argo CD Metrics | 从触发到 Sync 完成 > 10 分钟 |
| **部署失败率** | Argo CD | > 10% 需要关注 |
| **回滚次数** | Git History | 频繁回滚说明测试不足 |
| **MTTR** | Prometheus | 从告警到恢复 > 30 分钟 |

### Argo CD Notifications

Argo CD 支持部署成功/失败时发通知到钉钉/飞书/Slack：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-notifications-cm
  namespace: argocd
data:
  service.slack: |
    token: $slack-token
  trigger.on-deployed: |
    - when: app.status.operationState.phase in ['Succeeded']
      send: [slack-deployed]
  template.slack-deployed: |
    message: |
      ✅ {{.app.metadata.name}} 部署成功
      镜像: {{index .app.status.summary.images 0}}
```

### Prometheus + Grafana 监控部署

在 Grafana 中创建部署看板，关键 Panel：

- **当前运行的镜像版本**（Deployment Status）
- **Pod 滚动更新进度**（Desired vs Available Replicas）
- **HTTP 错误率**（部署后 5xx 是否激增）
- **响应延迟**（部署后 P99 是否恶化）

**金丝雀发布（Canary Release）** 配合监控，可以自动检测异常：

- 用 Argo Rollouts 替代 Deployment
- 流量按比例切换：10% → 50% → 100%
- 如果错误率超阈值，自动回滚

```yaml
# Argo Rollouts 金丝雀策略
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: myapp
spec:
  replicas: 10
  strategy:
    canary:
      steps:
        - setWeight: 10           # 先切 10% 流量
        - pause: { duration: 5m } # 观察 5 分钟
        - setWeight: 50           # 切 50%
        - pause: { duration: 5m }
        - setWeight: 100          # 全量
```

---

## 总结

K8s CI/CD 的演进路线很清晰：**脚本驱动 → 模板驱动 → GitOps 驱动**。

| 阶段 | 核心工具 | 核心特点 |
|------|----------|----------|
| 入门 | Jenkins + Shell | 简单但脆弱 |
| 进阶 | GitLab CI + Helm | 配置版本化，回滚方便 |
| 生产 | GitHub Actions + Argo CD + Kustomize | GitOps，声明式，审计友好 |

**如果你现在要选一套方案，推荐：GitHub Actions（CI）+ Argo CD（CD）+ Kustomize（多环境管理）。** 这套组合在 K8s 社区使用最广泛，文档最丰富，踩坑的人也最多——意味着问题都能搜到答案。

### 关键收获清单

1. **CI 和 CD 是两件事**：CI 负责构建镜像，CD 负责安全部署
2. **GitOps 是理念不是工具**：Git = Single Source of Truth，Agent 自动收敛
3. **镜像 tag 用 SHA**，永远不要在生产用 `latest`
4. **CI 不应直接访问集群**，部署交给 GitOps Agent
5. **多环境用 Kustomize overlays**，内部应用优于 Helm
6. **安全扫描是强制的**，Trivy 阻断高危漏洞
7. **Git revert 就是最强回滚**，1 分钟恢复
8. **生产用 Manual Sync**，审批后再部署
9. **Secret 用 Sealed Secrets / Vault**，不要明文存 Git
10. **监控部署后指标**，自动检测异常并回滚

### 进阶路线

- **入门**：GitHub Actions + kubectl apply（感受自动化）
- **进阶**：GitLab CI + Helm + 多环境（配置版本化）
- **高级**：Argo CD + Kustomize + GitOps（声明式，审计友好）
- **专家**：Argo Rollouts + 金丝雀发布 + Cosign 签名 + Vault（安全 + 自动化 + 渐进式发布）

下一篇文章，我们深入 **Helm**——K8s 的"应用商店"，学会用 Chart 一键部署任何应用。

有问题欢迎在评论区交流！👋


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

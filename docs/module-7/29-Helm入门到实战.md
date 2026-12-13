<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 29 篇</div>
  <h1>手写七个 YAML？<br>Helm 一键装机</h1>
  <p class="sub">部署一个微服务要 Deployment + Service +<br>Ingress + ConfigMap……不如装个"应用商店"</p>
  <svg viewBox="0 0 900 320">
    <!-- manual -->
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">😵 手动攒机：七个 YAML</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="17">复制 → 改名字 → 改镜像</text>
    <text x="225" y="157" text-anchor="middle" fill="#e8ecf3" font-size="17">每个环境再改一遍</text>
    <text x="225" y="189" text-anchor="middle" fill="#e8ecf3" font-size="17">改漏一个参数 → 线上炸 💥</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="20" font-weight="bold">自己装机，装到怀疑人生</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- helm -->
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">📦 Helm：一键装机</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="17">整套应用 = 一个软件包</text>
    <text x="675" y="157" text-anchor="middle" fill="#e8ecf3" font-size="17">一条命令装好全家桶</text>
    <text x="675" y="189" text-anchor="middle" fill="#e8ecf3" font-size="17">升级回滚都是一条命令</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">Helm = K8s 的应用商店 🛍️</text>
  </svg>
</div>
<!-- SECTION 2: 三大概念 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 三大概念</div>
  <h2>Chart = K8s 的软件包 📦</h2>
  <p class="sub">就像 apt 之于 Ubuntu，Helm 之于 K8s</p>
  <svg viewBox="0 0 900 300">
    <!-- chart -->
    <rect x="40" y="30" width="260" height="230" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="170" y="80" text-anchor="middle" font-size="34">📦</text>
    <text x="170" y="118" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">Chart 软件包</text>
    <text x="170" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">乐高套装 + 说明书</text>
    <text x="170" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">模板 + 默认配置</text>
    <text x="170" y="206" text-anchor="middle" fill="#9fb0c9" font-size="14">一个目录或 .tgz</text>
    <text x="170" y="238" text-anchor="middle" fill="#ffd54a" font-size="15" font-weight="bold">拿来就装 🧱</text>
    <!-- repo -->
    <rect x="320" y="30" width="260" height="230" rx="16" fill="#1a2334" stroke="#8b5cf6" stroke-width="2"/>
    <text x="450" y="80" text-anchor="middle" font-size="34">🏪</text>
    <text x="450" y="118" text-anchor="middle" fill="#8b5cf6" font-size="19" font-weight="bold">Repository 商店</text>
    <text x="450" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">放 Chart 的货架</text>
    <text x="450" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">像 Docker Hub</text>
    <text x="450" y="206" text-anchor="middle" fill="#9fb0c9" font-size="14">Bitnami 货超全</text>
    <text x="450" y="238" text-anchor="middle" fill="#8b5cf6" font-size="15" font-weight="bold">逛店挑货 🛒</text>
    <!-- release -->
    <rect x="600" y="30" width="260" height="230" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="730" y="80" text-anchor="middle" font-size="34">🖥️</text>
    <text x="730" y="118" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">Release 实例</text>
    <text x="730" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">装出来的那台机器</text>
    <text x="730" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">同一套装可装 N 台</text>
    <text x="730" y="206" text-anchor="middle" fill="#9fb0c9" font-size="14">靠 Release 名字区分</text>
    <text x="730" y="238" text-anchor="middle" fill="#5dd97c" font-size="15" font-weight="bold">装机完成 ✅</text>
  </svg>
  <p class="footer-note">关系一句话：<span class="em">从商店挑 Chart（套装），装到集群变成 Release（机器）</span></p>
</div>
<!-- SECTION 3: 模板渲染 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · Helm 的灵魂</div>
  <h2>填空题：values + 模板 = YAML ✏️</h2>
  <p class="sub">一套空白试卷，换答案就能换应用</p>
  <svg viewBox="0 0 900 280">
    <!-- values -->
    <rect x="40" y="60" width="240" height="150" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="160" y="100" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">📝 values.yaml</text>
    <text x="160" y="135" text-anchor="middle" fill="#e8ecf3" font-size="15">填好的答案</text>
    <text x="160" y="165" text-anchor="middle" fill="#9fb0c9" font-size="14">副本 3 · 镜像 1.25 · 端口 80</text>
    <!-- plus -->
    <text x="315" y="145" text-anchor="middle" fill="#e8ecf3" font-size="42" font-weight="bold">+</text>
    <!-- templates -->
    <rect x="355" y="60" width="240" height="150" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="475" y="100" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">📄 templates/</text>
    <text x="475" y="135" text-anchor="middle" fill="#e8ecf3" font-size="15">空白试卷</text>
    <text x="475" y="165" text-anchor="middle" fill="#9fb0c9" font-size="14">replicas: {{ .Values.replicaCount }}</text>
    <!-- equals -->
    <text x="630" y="145" text-anchor="middle" fill="#e8ecf3" font-size="42" font-weight="bold">=</text>
    <!-- result -->
    <rect x="665" y="60" width="195" height="150" rx="16" fill="#122b1e" stroke="#ffd54a" stroke-width="3"/>
    <text x="762" y="100" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">✨ 最终 YAML</text>
    <text x="762" y="135" text-anchor="middle" fill="#e8ecf3" font-size="15">Helm 帮你渲染</text>
    <text x="762" y="165" text-anchor="middle" fill="#9fb0c9" font-size="14">Deployment / Service /</text>
    <text x="762" y="188" text-anchor="middle" fill="#9fb0c9" font-size="14">Ingress 一次全生成</text>
    <text x="450" y="252" text-anchor="middle" fill="#9fb0c9" font-size="17">改配置 = 改答案，模板一行不用动 🎯</text>
  </svg>
</div>
<!-- SECTION 4: 生命周期 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 生命周期</div>
  <h2>装机四步，每步有存档 💾</h2>
  <p class="sub">每次改动都生成 Revision 版本号，随时读档</p>
  <svg viewBox="0 0 900 200">
    <!-- install -->
    <rect x="40" y="50" width="180" height="100" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="130" y="90" text-anchor="middle" font-size="26">🛒</text>
    <text x="130" y="125" text-anchor="middle" fill="#2f6fed" font-size="17" font-weight="bold">install 装机</text>
    <!-- upgrade -->
    <rect x="260" y="50" width="180" height="100" rx="14" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="350" y="90" text-anchor="middle" font-size="26">⬆️</text>
    <text x="350" y="125" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">upgrade 升级</text>
    <!-- rollback -->
    <rect x="480" y="50" width="180" height="100" rx="14" fill="#1a2334" stroke="#8b5cf6" stroke-width="2"/>
    <text x="570" y="90" text-anchor="middle" font-size="26">⏪</text>
    <text x="570" y="125" text-anchor="middle" fill="#8b5cf6" font-size="17" font-weight="bold">rollback 读档</text>
    <!-- uninstall -->
    <rect x="700" y="50" width="180" height="100" rx="14" fill="#1a2334" stroke="#ff6b6b" stroke-width="2"/>
    <text x="790" y="90" text-anchor="middle" font-size="26">🗑️</text>
    <text x="790" y="125" text-anchor="middle" fill="#ff6b6b" font-size="17" font-weight="bold">uninstall 卸载</text>
    <!-- arrows -->
    <path d="M 220 100 L 255 100" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 255 100 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 440 100 L 475 100" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 475 100 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 660 100 L 695 100" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 695 100 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="450" y="185" text-anchor="middle" fill="#9fb0c9" font-size="16">像游戏存档：Revision 1、2、3……出问题直接读旧档 🎮</text>
  </svg>
  <div class="cmd" style="margin-top:20px">helm install my-app ./chart            # 第一次装机
helm upgrade my-app ./chart --set replicaCount=5   # 升级
helm rollback my-app 1                 # 读档回 1 号存档</div>
</div>
<!-- SECTION 5: 多环境 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 多环境</div>
  <h2>一套模板，三种人生 🌗</h2>
  <p class="sub">dev / staging / prod 只换 values 文件</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🌱</div>
      <b style="font-size:18px;color:#5dd97c">values-dev.yaml</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">1 个副本<br>小资源 · 不开 Ingress<br>随便造，反正便宜</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🌿</div>
      <b style="font-size:18px;color:#ffd54a">values-staging.yaml</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">2 个副本<br>中等资源<br>上线前的彩排现场 🎭</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🌳</div>
      <b style="font-size:18px;color:#ff6b6b">values-prod.yaml</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">5 个副本<br>大资源 · Ingress 开启<br>全副武装上阵 🛡️</p>
    </div>
  </div>
  <p class="footer-note">配置优先级：<span class="em">--set 命令行 > -f 指定文件 > values.yaml 默认值</span>——临时改动用 --set 最方便 ✅</p>
</div>
<!-- SECTION 6: Hooks 与依赖 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">05 · Hooks 与依赖</div>
  <h2>装机前后脚本 + 整盒购入 🎣</h2>
  <p class="sub">Chart 不只是模板，还会办杂事、带配件</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🪝</div>
      <b style="font-size:19px;color:#ffd54a">Hooks = 开箱脚本</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">pre-install：先备料（建密钥）🔑<br>post-install：开机设置（初始化数据库）💾<br>pre-delete：删之前先备份 📼</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🧱</div>
      <b style="font-size:19px;color:#5dd97c">Dependencies = 整盒购入</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">我的应用要带 Redis + PostgreSQL？<br>声明依赖，一键拉齐子套装<br><span class="em">condition 开关决定装不装</span></p>
    </div>
  </div>
  <p class="footer-note">💡 Hook 本质就是普通 K8s 资源，加一个 <span class="em">helm.sh/hook</span> 注解，Helm 就知道什么时候执行它</p>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>三条铁律 🎯</h2>
  <p class="sub">Helm 很香，但别踩这些雷</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🏷️</div>
      <b style="font-size:18px;color:#ff6b6b">别用 latest</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">版本号写死<br>回滚才有着落</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🔐</div>
      <b style="font-size:18px;color:#ff6b6b">密码别进 values</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">用 Secret + --set 传参<br>Git 里不留明文</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🧪</div>
      <b style="font-size:18px;color:#ff6b6b">升级先彩排</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">--dry-run 先看渲染结果<br>helm lint 查规范</p>
    </div>
  </div>
  <div class="card" style="text-align:center;margin-top:22px">
    <p style="font-size:22px; line-height:1.7"><span style="color:#ffd54a;font-weight:700">Helm = K8s 的应用商店</span><br>
    复用 ✅ 一套模板 N 个环境 · 回滚 ✅ Revision 存档 · 生态 ✅ 千个现成 Chart</p>
  </div>
  <div class="cmd">下集预告：Kustomize——不写模板，用"图层叠加"管多环境 🎚️</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

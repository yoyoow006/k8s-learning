<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 33 篇</div>
  <h1>服务太乱？给每个服务<br>派个贴身秘书</h1>
  <p class="sub">Istio 服务网格：业务代码只管干活，<br>加密、重试、监控全外包给秘书</p>
  <svg viewBox="0 0 900 320">
    <!-- chaos -->
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">❌ 没有网格的世界</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">12 个服务 · 3 种语言</text>
    <text x="225" y="158" text-anchor="middle" fill="#e8ecf3" font-size="18">查个故障花两小时 🔍</text>
    <text x="225" y="191" text-anchor="middle" fill="#e8ecf3" font-size="18">重试熔断各写各的</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">30% 代码在干杂活 😱</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- mesh -->
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ 有网格的世界</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">每个服务配一个秘书</text>
    <text x="675" y="158" text-anchor="middle" fill="#e8ecf3" font-size="18">加密重试监控全包了</text>
    <text x="675" y="191" text-anchor="middle" fill="#e8ecf3" font-size="18">一行配置切流量</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">Istio = 服务网格 🕸️</text>
  </svg>
</div>
<!-- SECTION 2: Sidecar 秘书 -->
<div class="section">
  <div class="tag">01 · Sidecar</div>
  <h2>Sidecar：贴身秘书 👩‍💼</h2>
  <p class="sub">跟着明星的私人助理，进出流量全要过她的手</p>
  <svg viewBox="0 0 900 300">
    <!-- business -->
    <rect x="120" y="60" width="220" height="180" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="230" y="120" text-anchor="middle" font-size="44">🎤</text>
    <text x="230" y="165" text-anchor="middle" fill="#2f6fed" font-size="20" font-weight="bold">业务代码</text>
    <text x="230" y="195" text-anchor="middle" fill="#9fb0c9" font-size="14">只管唱歌（业务逻辑）</text>
    <!-- secretary -->
    <rect x="560" y="60" width="220" height="180" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="670" y="120" text-anchor="middle" font-size="44">💼</text>
    <text x="670" y="165" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">Envoy 秘书</text>
    <text x="670" y="195" text-anchor="middle" fill="#9fb0c9" font-size="14">同一个 Pod 的室友</text>
    <!-- arrows -->
    <path d="M 340 150 L 555 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 555 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 555 165 L 340 165" stroke="#ff6b6b" stroke-width="3" stroke-dasharray="8 6"/>
    <path d="M 340 165 l 12 -7 l 0 14 z" fill="#ff6b6b"/>
    <text x="450" y="140" text-anchor="middle" fill="#5dd97c" font-size="15" font-weight="bold">发出请求 →</text>
    <text x="450" y="192" text-anchor="middle" fill="#ff6b6b" font-size="15">← 回来响应</text>
    <text x="450" y="275" text-anchor="middle" fill="#9fb0c9" font-size="17">应用完全无感知 —— 秘书是 iptables 悄悄安排进来的</text>
  </svg>
  <div class="grid3" style="margin-top:22px">
    <div class="pill"><b>🔐 加密</b>mTLS 自动配</div>
    <div class="pill"><b>🔁 重试</b>失败自动再试</div>
    <div class="pill"><b>📊 监控</b>每个请求都记账</div>
  </div>
</div>
<!-- SECTION 3: 架构 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 架构</div>
  <h2>一个大脑 + 一群秘书 🧠</h2>
  <p class="sub">数据面干活，控制面发号施令</p>
  <svg viewBox="0 0 900 330">
    <!-- istiod -->
    <rect x="250" y="30" width="400" height="90" rx="16" fill="#2a1f3a" stroke="#8b5cf6" stroke-width="3"/>
    <text x="450" y="70" text-anchor="middle" fill="#8b5cf6" font-size="22" font-weight="bold">🧠 Istiod 控制面</text>
    <text x="450" y="100" text-anchor="middle" fill="#9fb0c9" font-size="15">总管秘书团：发规则 · 发证书 · 查配置</text>
    <!-- dashed lines -->
    <path d="M 330 120 L 200 190" stroke="#8b5cf6" stroke-width="2" stroke-dasharray="6 6"/>
    <path d="M 450 120 L 450 190" stroke="#8b5cf6" stroke-width="2" stroke-dasharray="6 6"/>
    <path d="M 570 120 L 700 190" stroke="#8b5cf6" stroke-width="2" stroke-dasharray="6 6"/>
    <text x="450" y="162" text-anchor="middle" fill="#8b5cf6" font-size="15" font-weight="bold">xDS 推送规则 ↓</text>
    <!-- pods -->
    <rect x="80" y="190" width="240" height="110" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="200" y="230" text-anchor="middle" font-size="22">🎤</text>
    <text x="200" y="262" text-anchor="middle" fill="#e8ecf3" font-size="15" font-weight="bold">服务 A</text>
    <text x="200" y="286" text-anchor="middle" fill="#ffd54a" font-size="13">+ 秘书 Envoy</text>
    <rect x="330" y="190" width="240" height="110" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="450" y="230" text-anchor="middle" font-size="22">🎸</text>
    <text x="450" y="262" text-anchor="middle" fill="#e8ecf3" font-size="15" font-weight="bold">服务 B</text>
    <text x="450" y="286" text-anchor="middle" fill="#ffd54a" font-size="13">+ 秘书 Envoy</text>
    <rect x="580" y="190" width="240" height="110" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="700" y="230" text-anchor="middle" font-size="22">🥁</text>
    <text x="700" y="262" text-anchor="middle" fill="#e8ecf3" font-size="15" font-weight="bold">服务 C</text>
    <text x="700" y="286" text-anchor="middle" fill="#ffd54a" font-size="13">+ 秘书 Envoy</text>
  </svg>
  <p class="footer-note">秘书之间的连线就是<span class="em">服务网格</span> —— 大脑下发规则，秘书照章办事，服务本身啥都不知道</p>
</div>
<!-- SECTION 4: 四个 CRD -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 四张指令单</div>
  <h2>四张指令单，管住所有流量 📋</h2>
  <p class="sub">Istio 的世界只靠四张单子运转</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🧭</div>
      <b style="font-size:20px;color:#2f6fed">VirtualService</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">流量怎么走？<br>90% 去老版本，10% 去新版本<br><span class="em">导航仪</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🎯</div>
      <b style="font-size:20px;color:#ffd54a">DestinationRule</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">到了之后怎么选？<br>负载均衡、熔断、连接池<br><span class="em">接待规范</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🚪</div>
      <b style="font-size:20px;color:#5dd97c">Gateway</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">外面的人怎么进来？<br>网格的正门 + HTTPS<br><span class="em">大门保安</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📞</div>
      <b style="font-size:20px;color:#8b5cf6">ServiceEntry</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">怎么联系网格外的人？<br>给外部服务发通行证<br><span class="em">外线电话</span></p>
    </div>
  </div>
  <p class="footer-note">都是 <span class="em">CRD</span>（自定义资源）—— 前一篇学的知识马上派上用场</p>
</div>
<!-- SECTION 5: 三步上手 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 上手三步</div>
  <h2>三步上线，代码零修改 ⚡</h2>
  <p class="sub">比装个微信还简单</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div class="big-num">1</div>
      <b style="font-size:19px;color:#2f6fed">装 Istio</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">一条命令装进集群<br><span class="em">demo 模式够学习用</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div class="big-num">2</div>
      <b style="font-size:19px;color:#ffd54a">贴个标签</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">namespace 打上注入标签<br><span class="em">新 Pod 自动配秘书</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div class="big-num">3</div>
      <b style="font-size:19px;color:#5dd97c">正常部署</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">Pod 从 1/1 变 2/2<br><span class="em">多出来的就是秘书</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px">kubectl label namespace my-apps istio-injection=enabled
kubectl get pods -n my-apps
# nginx-6d4cf56db4-abc12   2/2   Running   ← 业务 + 秘书 ✅</div>
</div>
<!-- SECTION 6: 金丝雀发布 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 金丝雀发布</div>
  <h2>新旧菜单灰度：90% 老菜，10% 新菜 🐤</h2>
  <p class="sub">新版本先端给少数人尝，难吃随时撤</p>
  <svg viewBox="0 0 900 300">
    <!-- user -->
    <rect x="40" y="110" width="180" height="90" rx="14" fill="#1a2334" stroke="#e8ecf3" stroke-width="2"/>
    <text x="130" y="150" text-anchor="middle" font-size="26">🧑‍🦱</text>
    <text x="130" y="185" text-anchor="middle" fill="#e8ecf3" font-size="16">用户请求</text>
    <!-- virtual service -->
    <rect x="300" y="100" width="200" height="110" rx="14" fill="#2a1f3a" stroke="#8b5cf6" stroke-width="2"/>
    <text x="400" y="145" text-anchor="middle" fill="#8b5cf6" font-size="17" font-weight="bold">VirtualService</text>
    <text x="400" y="175" text-anchor="middle" fill="#9fb0c9" font-size="14">按比例分单</text>
    <!-- v1 -->
    <rect x="620" y="40" width="240" height="80" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="740" y="72" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">v1 老版本 🍜</text>
    <text x="740" y="100" text-anchor="middle" fill="#e8ecf3" font-size="18" font-weight="bold">90% 流量</text>
    <!-- v2 -->
    <rect x="620" y="170" width="240" height="80" rx="14" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="740" y="202" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">v2 新版本 🌶️</text>
    <text x="740" y="230" text-anchor="middle" fill="#e8ecf3" font-size="18" font-weight="bold">10% 流量</text>
    <!-- arrows -->
    <path d="M 220 145 L 295 145" stroke="#5f7392" stroke-width="3"/>
    <path d="M 295 145 l -12 -7 l 0 14 z" fill="#5f7392"/>
    <path d="M 500 130 L 615 90" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 615 90 l -13 -4 l 4 13 z" fill="#5dd97c"/>
    <path d="M 500 180 L 615 205" stroke="#ffd54a" stroke-width="3"/>
    <path d="M 615 205 l -13 4 l 4 -13 z" fill="#ffd54a"/>
    <text x="560" y="95" text-anchor="middle" fill="#5dd97c" font-size="14" font-weight="bold">weight: 90</text>
    <text x="560" y="215" text-anchor="middle" fill="#ffd54a" font-size="14" font-weight="bold">weight: 10</text>
  </svg>
  <div class="cmd" style="margin-top:20px">route:
- destination: v1   weight: 90   # 老菜单
- destination: v2   weight: 10   # 新菜单先小批量试</div>
  <p class="footer-note">加分项：让<span class="em">测试人员</span>的请求 100% 走 v2 —— 按请求头分流，别人完全不受影响</p>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>一句话记住 Istio 🎯</h2>
  <p class="sub">秘书干杂活，明星只管唱歌</p>
  <div class="card" style="text-align:center">
    <p style="font-size:24px; line-height:1.6">
    <span style="color:#ffd54a;font-weight:700">Sidecar</span> = 贴身秘书 💼<br>
    <span style="color:#8b5cf6;font-weight:700">Istiod</span> = 秘书团的大脑 🧠<br>
    <span style="color:#2f6fed;font-weight:700">四张指令单</span> = 路由/策略/大门/外线 📋</p>
    <p class="footer-note" style="margin-top:16px">安全也是白送的：mTLS 加密 + 证书自动轮转，服务间通信全程加密 🔐</p>
  </div>
  <div class="grid2" style="margin-top:22px">
    <div class="card" style="text-align:center">
      <b style="color:#5dd97c;font-size:18px">✅ 什么时候用</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">微服务超过 10 个<br>多语言技术栈 · 要金丝雀</p>
    </div>
    <div class="card" style="text-align:center">
      <b style="color:#ff6b6b;font-size:18px">❌ 什么时候别用</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">服务没几个 · 资源紧张<br>每个 Pod 多吃 100-200MB</p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px">下集预告：Istio 实战 —— 大促保命五招 🥊</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

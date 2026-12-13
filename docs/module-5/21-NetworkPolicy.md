<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 21 篇</div>
  <h1>K8s 网络是全通的？<br>给集群装门禁</h1>
  <p class="sub">NetworkPolicy：谁能串门、能去哪儿串，<br>你说了算</p>
  <svg viewBox="0 0 900 320">
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">❌ 默认：门全敞开</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">前端能直连数据库</text>
    <text x="225" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">测试机能摸生产库</text>
    <text x="225" y="195" text-anchor="middle" fill="#e8ecf3" font-size="18">坏一个 Pod，全楼遭殃</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">网络全通 = 不设防 😱</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ 装上门禁之后</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">前端 → 后端：✅ 名单上有</text>
    <text x="675" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">前端 → 数据库：⛔ 拦下</text>
    <text x="675" y="195" text-anchor="middle" fill="#e8ecf3" font-size="18">每扇门只开一条缝</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">NetworkPolicy = 小区门禁 🚧</text>
  </svg>
</div>
<!-- SECTION 2: 两个方向 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 门禁的两个方向</div>
  <h2>进门要刷卡，出门要登记 🚪</h2>
  <p class="sub">ingress 管入站，egress 管出站，两本账分开记</p>
  <svg viewBox="0 0 900 300">
    <rect x="60" y="100" width="180" height="120" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="150" y="145" text-anchor="middle" font-size="26">⬅️</text>
    <text x="150" y="178" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">Ingress 入站</text>
    <text x="150" y="203" text-anchor="middle" fill="#9fb0c9" font-size="14">谁能访问我</text>
    <rect x="330" y="90" width="240" height="140" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="140" text-anchor="middle" font-size="34">🏠</text>
    <text x="450" y="175" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">Pod（房间）</text>
    <text x="450" y="203" text-anchor="middle" fill="#9fb0c9" font-size="14">用 label 标记受控房间</text>
    <rect x="660" y="100" width="180" height="120" rx="14" fill="#1a2e3a" stroke="#2f6fed" stroke-width="2"/>
    <text x="750" y="145" text-anchor="middle" font-size="26">➡️</text>
    <text x="750" y="178" text-anchor="middle" fill="#2f6fed" font-size="18" font-weight="bold">Egress 出站</text>
    <text x="750" y="203" text-anchor="middle" fill="#9fb0c9" font-size="14">我能访问谁</text>
    <path d="M 245 160 L 325 160" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 325 160 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 575 160 L 655 160" stroke="#2f6fed" stroke-width="3"/>
    <path d="M 655 160 l -12 -7 l 0 14 z" fill="#2f6fed"/>
  </svg>
  <p class="footer-note">⚠️ 前提：需要 CNI 插件支持 —— <span class="em">Calico / Cilium 支持</span>，Flannel 装了也不生效</p>
</div>
<!-- SECTION 3: ingress 进门规则 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 进门规则</div>
  <h2>只有访客名单上的人能进 📋</h2>
  <p class="sub">白名单机制：名单上放行，名单外全拦</p>
  <svg viewBox="0 0 900 280">
    <rect x="60" y="60" width="200" height="70" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="160" y="90" text-anchor="middle" font-size="19">🖥️ frontend</text>
    <text x="160" y="118" text-anchor="middle" fill="#5dd97c" font-size="15" font-weight="bold">✅ 名单上有，放行</text>
    <rect x="60" y="160" width="200" height="70" rx="14" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="160" y="190" text-anchor="middle" font-size="19">🧪 测试 Pod</text>
    <text x="160" y="218" text-anchor="middle" fill="#ff6b6b" font-size="15" font-weight="bold">⛔ 不在名单，拦下</text>
    <rect x="350" y="40" width="200" height="200" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="105" text-anchor="middle" font-size="34">🗄️</text>
    <text x="450" y="145" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">backend :8080</text>
    <text x="450" y="175" text-anchor="middle" fill="#9fb0c9" font-size="14">受控房间</text>
    <path d="M 265 95 L 345 95" stroke="#5dd97c" stroke-width="4"/>
    <path d="M 345 95 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 265 195 L 345 195" stroke="#ff6b6b" stroke-width="4"/>
    <path d="M 345 195 l -12 -7 l 0 14 z" fill="#ff6b6b"/>
    <text x="700" y="90" text-anchor="middle" fill="#9fb0c9" font-size="15">规则还能指定端口：</text>
    <text x="700" y="120" text-anchor="middle" fill="#e8ecf3" font-size="16">只开 8080 这条缝</text>
    <text x="700" y="158" text-anchor="middle" fill="#9fb0c9" font-size="15">连「从哪个部门来」</text>
    <text x="700" y="186" text-anchor="middle" fill="#9fb0c9" font-size="15">都能限定</text>
  </svg>
  <div class="cmd" style="margin-top:20px">podSelector: app: backend     # 门禁装在谁家
ingress: from: frontend       # 访客名单：只写 frontend
ports: [8080]                 # 只开一条门缝</div>
  <div class="grid2" style="margin-top:22px">
    <div class="pill"><b>ingress: []</b>空的 = 谁都别想进 ⛔</div>
    <div class="pill"><b>podSelector: {}</b>空的 = 全楼都装门禁 ⚠️</div>
  </div>
</div>
<!-- SECTION 4: egress 出门规则 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">03 · 出门规则</div>
  <h2>我能去哪，也得写清楚 🧭</h2>
  <p class="sub">backend 出门只允许去数据库 —— 但别忘了放行 DNS</p>
  <svg viewBox="0 0 900 280">
    <rect x="50" y="90" width="190" height="120" rx="14" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="145" y="140" text-anchor="middle" font-size="28">🗄️</text>
    <text x="145" y="175" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">backend</text>
    <rect x="350" y="60" width="220" height="70" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="460" y="90" text-anchor="middle" font-size="18">🐘 postgres :5432</text>
    <text x="460" y="117" text-anchor="middle" fill="#5dd97c" font-size="14" font-weight="bold">✅ 名单上的目的地</text>
    <rect x="350" y="170" width="220" height="70" rx="14" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="460" y="200" text-anchor="middle" font-size="18">🌐 其他任何地址</text>
    <text x="460" y="227" text-anchor="middle" fill="#ff6b6b" font-size="14" font-weight="bold">⛔ 没在名单上</text>
    <path d="M 245 95 L 340 95" stroke="#5dd97c" stroke-width="4"/>
    <path d="M 340 95 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 245 205 L 340 205" stroke="#ff6b6b" stroke-width="4"/>
    <path d="M 340 205 l -12 -7 l 0 14 z" fill="#ff6b6b"/>
    <rect x="620" y="75" width="220" height="130" rx="16" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="730" y="115" text-anchor="middle" font-size="26">📞</text>
    <text x="730" y="147" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">DNS 查号台</text>
    <text x="730" y="173" text-anchor="middle" fill="#e8ecf3" font-size="14">出门前要先查号</text>
    <text x="730" y="196" text-anchor="middle" fill="#ff6b6b" font-size="14" font-weight="bold">不放行 = 全部超时 ⚠️</text>
  </svg>
  <div class="cmd" style="margin-top:20px"># egress 策略永远配套 DNS 放行：
to: kube-dns    ports: [53/UDP, 53/TCP]    # 查号台永远开放</div>
  <p class="footer-note">症状：加了 egress 策略后所有请求超时 —— 九成是 DNS 被你顺手拦了 😅</p>
</div>
<!-- SECTION 5: 默认拒绝 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">04 · 生产姿势</div>
  <h2>先全关，再一扇一扇开 🔐</h2>
  <p class="sub">默认拒绝（deny all）是生产环境的标配</p>
  <svg viewBox="0 0 900 240">
    <rect x="50" y="40" width="230" height="150" rx="16" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="165" y="90" text-anchor="middle" font-size="30">🔒</text>
    <text x="165" y="125" text-anchor="middle" fill="#ff6b6b" font-size="18" font-weight="bold">第 1 步：全关</text>
    <text x="165" y="155" text-anchor="middle" fill="#9fb0c9" font-size="14">deny all：进出都锁死</text>
    <rect x="335" y="40" width="230" height="150" rx="16" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="90" text-anchor="middle" font-size="30">📞</text>
    <text x="450" y="125" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">第 2 步：放 DNS</text>
    <text x="450" y="155" text-anchor="middle" fill="#9fb0c9" font-size="14">查号台先恢复营业</text>
    <rect x="620" y="40" width="230" height="150" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="735" y="90" text-anchor="middle" font-size="30">✅</text>
    <text x="735" y="125" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">第 3 步：开业务</text>
    <text x="735" y="155" text-anchor="middle" fill="#9fb0c9" font-size="14">按调用链逐条放行</text>
    <path d="M 285 115 L 330 115" stroke="#5f7392" stroke-width="3"/>
    <path d="M 330 115 l -12 -7 l 0 14 z" fill="#5f7392"/>
    <path d="M 570 115 L 615 115" stroke="#5f7392" stroke-width="3"/>
    <path d="M 615 115 l -12 -7 l 0 14 z" fill="#5f7392"/>
  </svg>
  <p class="footer-note">规则是<span class="em">累加的（并集）</span>：多条门禁同时管一个房间，任何一条放行就通 —— 先紧后松，别反过来</p>
</div>
<!-- SECTION 6: 实战三层隔离 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">05 · 实战案例</div>
  <h2>三层楼，各自刷卡 🏢</h2>
  <p class="sub">frontend → backend → database，逐层放行</p>
  <svg viewBox="0 0 900 260">
    <rect x="50" y="60" width="200" height="120" rx="16" fill="#1a2e3a" stroke="#2f6fed" stroke-width="2"/>
    <text x="150" y="105" text-anchor="middle" font-size="26">🖥️</text>
    <text x="150" y="140" text-anchor="middle" fill="#2f6fed" font-size="18" font-weight="bold">frontend</text>
    <text x="150" y="165" text-anchor="middle" fill="#9fb0c9" font-size="13">1 层 · 门户</text>
    <rect x="350" y="60" width="200" height="120" rx="16" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="105" text-anchor="middle" font-size="26">⚙️</text>
    <text x="450" y="140" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">backend :8080</text>
    <text x="450" y="165" text-anchor="middle" fill="#9fb0c9" font-size="13">2 层 · 业务</text>
    <rect x="650" y="60" width="200" height="120" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="750" y="105" text-anchor="middle" font-size="26">🐘</text>
    <text x="750" y="140" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">database :5432</text>
    <text x="750" y="165" text-anchor="middle" fill="#9fb0c9" font-size="13">3 层 · 金库</text>
    <path d="M 255 115 L 340 115" stroke="#5dd97c" stroke-width="4"/>
    <path d="M 340 115 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="298" y="100" text-anchor="middle" fill="#5dd97c" font-size="14" font-weight="bold">✅ 8080</text>
    <path d="M 555 115 L 640 115" stroke="#5dd97c" stroke-width="4"/>
    <path d="M 640 115 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="598" y="100" text-anchor="middle" fill="#5dd97c" font-size="14" font-weight="bold">✅ 5432</text>
    <path d="M 160 215 L 740 215" stroke="#ff6b6b" stroke-width="3" stroke-dasharray="10 8"/>
    <text x="450" y="245" text-anchor="middle" fill="#ff6b6b" font-size="16" font-weight="bold">⛔ 1 层直闯 3 层金库？门禁直接拦下</text>
  </svg>
  <p class="footer-note">⚠️ 双向配置：两边都有门禁时，<span class="em">出门要登记 + 进门要刷卡</span>，缺一条流量都不通</p>
</div>
<!-- SECTION 7: 踩坑+总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">06 · 踩坑 &amp; 总结</div>
  <h2>门禁系统的五个坑 🕳️</h2>
  <p class="sub">每一个都让全网请求超时过</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🔌</div>
      <b style="font-size:17px;color:#ff6b6b">CNI 不支持</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">Flannel 装了白装<br>换 Calico / Cilium</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">📞</div>
      <b style="font-size:17px;color:#ff6b6b">忘了放 DNS</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">egress 一加全超时<br>DNS 必须永远放行</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🚫</div>
      <b style="font-size:17px;color:#ff6b6b">只有 allow</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">没有 deny 规则<br>想说「不许 A」只能<br>写「只许 B」</p>
    </div>
  </div>
  <div class="grid2" style="margin-top:22px">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🕳️</div>
      <b style="font-size:17px;color:#ff6b6b">空选择器 = 全选</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">podSelector: {} 是全楼受控<br>不是「没选」</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">💨</div>
      <b style="font-size:17px;color:#ff6b6b">删策略 = 全通</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">删除立即恢复全通<br>用 Git 管起来防误删</p>
    </div>
  </div>
  <div class="card" style="text-align:center;margin-top:22px">
    <p style="font-size:24px; line-height:1.6">
    <span style="color:#5dd97c;font-weight:700">Ingress</span> = 谁能进我的房 ⬅️<br>
    <span style="color:#2f6fed;font-weight:700">Egress</span> = 我能去谁的家 ➡️<br>
    <span style="color:#ffd54a;font-weight:700">白名单</span> = 名单上放行，其余全拦 📋</p>
    <p class="footer-note" style="margin-top:16px">生产环境先 deny all，再一扇一扇开 —— 别让集群在网络层裸奔</p>
  </div>
  <div class="cmd" style="margin-top:20px">下集预告：网络管好了，容器自己呢？Pod 安全（SecurityContext + PSA）🛡️</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

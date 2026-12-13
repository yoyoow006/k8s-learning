<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 13 篇</div>
  <h1>Pod 天天搬家，<br>前台永不变 📞</h1>
  <p class="sub">员工的工位号天天换，<br>但"找小王转前台"永远有效。</p>
  <svg viewBox="0 0 900 340">
    <!-- pods moving -->
    <rect x="30" y="30" width="330" height="280" rx="18" fill="#1a2334" stroke="#5f7392" stroke-width="2"/>
    <text x="195" y="70" text-anchor="middle" fill="#e8ecf3" font-size="19" font-weight="bold">Pod = 会搬家的员工 🏃</text>
    <circle cx="110" cy="130" r="26" fill="#2f6fed"/>
    <text x="110" y="137" text-anchor="middle" font-size="16" fill="#fff">0.1.5</text>
    <circle cx="280" cy="130" r="26" fill="#2f6fed" opacity="0.35"/>
    <text x="280" y="137" text-anchor="middle" font-size="16" fill="#9fb0c9">❌</text>
    <path d="M 136 130 C 190 130 220 130 250 130" stroke="#ffd54a" stroke-width="3" stroke-dasharray="6 6" fill="none"/>
    <circle cx="110" cy="230" r="26" fill="#233248"/>
    <circle cx="280" cy="230" r="26" fill="#233248"/>
    <text x="195" y="285" text-anchor="middle" fill="#ff6b6b" font-size="15">IP 说变就变，记不住也不能记</text>
    <!-- service -->
    <rect x="430" y="30" width="440" height="280" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="650" y="70" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">Service = 公司前台 ☎️</text>
    <rect x="520" y="100" width="260" height="60" rx="12" fill="#1e3d2c"/>
    <text x="650" y="138" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">固定号码：web-service</text>
    <text x="650" y="200" text-anchor="middle" fill="#e8ecf3" font-size="17">喊"找 web 服务"</text>
    <text x="650" y="235" text-anchor="middle" fill="#9fb0c9" font-size="16">前台自动转给当前活着的某个 Pod</text>
    <text x="650" y="280" text-anchor="middle" fill="#5dd97c" font-size="16" font-weight="bold">员工随便搬，号码永远不变</text>
  </svg>
</div>
<!-- SECTION 2: 怎么找到 Pod -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">01 · 认人方式</div>
  <h2>前台怎么认人？看工牌 🏷️</h2>
  <p class="sub">不记 IP，只认标签（label）</p>
  <svg viewBox="0 0 900 260">
    <rect x="80" y="30" width="200" height="80" rx="14" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="180" y="65" text-anchor="middle" fill="#e8ecf3" font-size="16" font-weight="bold">Service 说：</text>
    <text x="180" y="95" text-anchor="middle" fill="#5dd97c" font-size="16" font-family="monospace">app=web, v2</text>
    <path d="M 280 70 C 330 70 340 70 380 70" stroke="#5f7392" stroke-width="3" fill="none"/>
    <text x="360" y="55" text-anchor="middle" fill="#9fb0c9" font-size="14">扫全公司工牌</text>
    <g>
      <rect x="390" y="30" width="150" height="60" rx="12" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="465" y="66" text-anchor="middle" fill="#5dd97c" font-size="15">🏷️ app=web v2 ✅</text>
      <rect x="390" y="110" width="150" height="60" rx="12" fill="#233248" opacity="0.5"/>
      <text x="465" y="146" text-anchor="middle" fill="#8496b3" font-size="15">🏷️ app=web v1 ❌</text>
      <rect x="560" y="30" width="150" height="60" rx="12" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="635" y="66" text-anchor="middle" fill="#5dd97c" font-size="15">🏷️ app=web v2 ✅</text>
      <rect x="560" y="110" width="150" height="60" rx="12" fill="#233248" opacity="0.5"/>
      <text x="635" y="146" text-anchor="middle" fill="#8496b3" font-size="15">🏷️ app=db ❌</text>
    </g>
    <path d="M 710 60 C 760 60 770 190 800 190" stroke="#5dd97c" stroke-width="3" fill="none"/>
    <rect x="700" y="170" width="180" height="44" rx="10" fill="#1e3d2c"/>
    <text x="790" y="198" text-anchor="middle" fill="#5dd97c" font-size="14">名单 → Endpoints</text>
    <text x="450" y="230" text-anchor="middle" fill="#9fb0c9" font-size="16">标签匹配的 Pod 进名单，转发由 kube-proxy 在节点上实际执行</text>
  </svg>
</div>
<!-- SECTION 3: 四种类型 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">02 · 四兄弟</div>
  <h2>前台的四种电话 📱</h2>
  <p class="sub">从内部分机到对外专线，一个比一个开放</p>
  <svg viewBox="0 0 900 360">
    <rect x="30" y="30" width="410" height="145" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="235" y="65" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">ClusterIP · 内部分机 ☎️</text>
    <text x="235" y="100" text-anchor="middle" fill="#9fb0c9" font-size="15">只有公司内部能拨</text>
    <text x="235" y="130" text-anchor="middle" fill="#e8ecf3" font-size="15">微服务互调 → 首选</text>
    <text x="235" y="160" text-anchor="middle" fill="#5dd97c" font-size="14" font-weight="bold">默认类型 · 最安全最高效</text>
    <rect x="460" y="30" width="410" height="145" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="665" y="65" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">NodePort · 总机转接 📟</text>
    <text x="665" y="100" text-anchor="middle" fill="#9fb0c9" font-size="15">外面拨总机号 + 分机 30000~32767</text>
    <text x="665" y="130" text-anchor="middle" fill="#e8ecf3" font-size="15">开发测试凑合用</text>
    <text x="665" y="160" text-anchor="middle" fill="#ff6b6b" font-size="14" font-weight="bold">端口有限 · 暴露节点 IP · 不专业</text>
    <rect x="30" y="195" width="410" height="145" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="235" y="230" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">LoadBalancer · 独立专线 🌐</text>
    <text x="235" y="265" text-anchor="middle" fill="#9fb0c9" font-size="15">云厂商送你一个外部 IP</text>
    <text x="235" y="295" text-anchor="middle" fill="#e8ecf3" font-size="15">生产环境对外 → 标配</text>
    <text x="235" y="325" text-anchor="middle" fill="#ffd54a" font-size="14" font-weight="bold">自建集群要配 MetalLB 才有</text>
    <rect x="460" y="195" width="410" height="145" rx="16" fill="#1a2334" stroke="#8b5cf6" stroke-width="2"/>
    <text x="665" y="230" text-anchor="middle" fill="#8b5cf6" font-size="19" font-weight="bold">ExternalName · 外号簿 📖</text>
    <text x="665" y="265" text-anchor="middle" fill="#9fb0c9" font-size="15">给外部服务起个内部外号</text>
    <text x="665" y="295" text-anchor="middle" fill="#e8ecf3" font-size="15">连外部数据库像连自家服务</text>
    <text x="665" y="325" text-anchor="middle" fill="#9fb0c9" font-size="14">纯 DNS 别名，不转发流量</text>
  </svg>
</div>
<!-- SECTION 4: 流量分层实战 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 实战分层</div>
  <h2>一个真实网站的电话本 ☎️</h2>
  <p class="sub">外层专业，内层高效，各司其职</p>
  <svg viewBox="0 0 900 340">
    <rect x="250" y="20" width="400" height="64" rx="14" fill="#2b1a1e" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="47" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">🌍 用户（外部）</text>
    <text x="450" y="72" text-anchor="middle" fill="#9fb0c9" font-size="14">拨专线进来</text>
    <path d="M 450 84 L 450 108" stroke="#5f7392" stroke-width="3"/>
    <rect x="250" y="108" width="400" height="60" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="450" y="145" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">LoadBalancer → Ingress 入口</text>
    <path d="M 450 168 L 450 190" stroke="#5f7392" stroke-width="3"/>
    <rect x="250" y="190" width="400" height="60" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="450" y="227" text-anchor="middle" fill="#2f6fed" font-size="17" font-weight="bold">frontend / api → ClusterIP</text>
    <path d="M 450 250 L 450 272" stroke="#5f7392" stroke-width="3"/>
    <rect x="250" y="272" width="400" height="60" rx="14" fill="#1a2334" stroke="#8b5cf6" stroke-width="2"/>
    <text x="450" y="309" text-anchor="middle" fill="#8b5cf6" font-size="17" font-weight="bold">db → Headless（直连指定 Pod）</text>
  </svg>
  <p class="footer-note">规则：对外用 LoadBalancer，内部互调用 ClusterIP，要精确连某个 Pod 用 Headless</p>
</div>
<!-- SECTION 5: DNS -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">04 · 电话簿</div>
  <h2>CoreDNS：全集群共用一本通讯录 📒</h2>
  <p class="sub">建一个 Service，自动多一条记录</p>
  <svg viewBox="0 0 900 240">
    <g font-size="17" fill="#e8ecf3">
      <text x="120" y="60" text-anchor="middle" fill="#e8ecf3" font-size="30">📒</text>
      <text x="120" y="105" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">CoreDNS</text>
      <text x="120" y="140" text-anchor="middle" fill="#9fb0c9" font-size="14">每个 Service 自动登记</text>
      <text x="120" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">Pod 一睁眼就会查号</text>
    </g>
    <g font-size="16" fill="#e8ecf3">
      <rect x="290" y="30" width="580" height="170" rx="16" fill="#1a2334"/>
      <text x="330" y="70">同部门（同 Namespace）：</text>
      <text x="330" y="100" fill="#5dd97c" font-family="monospace" font-size="15">curl http://web-service</text>
      <text x="330" y="140">跨部门：</text>
      <text x="330" y="170" fill="#ffd54a" font-family="monospace" font-size="15">curl http://web-service.database</text>
    </g>
  </svg>
</div>
<!-- SECTION 6: 排障 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">05 · 打不通怎么办</div>
  <h2>前台转接失败的三大原因 🔧</h2>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:38px">🏷️</div>
      <b style="font-size:18px;color:#ffd54a">工牌不匹配</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">Endpoints 名单是空的<br>检查 selector 和 labels</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">🗺️</div>
      <b style="font-size:18px;color:#ffd54a">号码拨错了</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">跨 Namespace 要带全名<br>svc.namespace.svc.cluster.local</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">⏳</div>
      <b style="font-size:18px;color:#ffd54a">专线没批下来</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">EXTERNAL-IP 一直 &lt;pending&gt;<br>自建集群装 MetalLB</p>
    </div>
  </div>
  <div class="cmd">kubectl get endpoints &lt;svc&gt;   # 第一眼先看名单里有没有 Pod</div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">06 · 一图总结</div>
  <h2>Service = 永不变的前台 ☎️</h2>
  <div class="grid3">
    <div class="pill"><b>ClusterIP</b>内部互调 · 默认首选</div>
    <div class="pill"><b>NodePort / LB</b>测试凑合 / 生产标配</div>
    <div class="pill"><b>Headless</b>点名直连 · 配 StatefulSet</div>
  </div>
  <div class="card" style="margin-top:24px; text-align:center">
    <p style="font-size:24px; line-height:1.5">一句话总结：<br>
    Pod 是<span class="bad">"用完即毁的临时工位"</span>，<br>Service 是<span class="ok">"永远不变的转接前台"</span></p>
  </div>
  <div class="cmd">下集预告：NodePort 端口爆炸、LoadBalancer 太贵怎么办？一个域名管所有服务 —— Ingress 登场 🚪</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

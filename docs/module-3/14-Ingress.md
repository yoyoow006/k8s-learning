<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 14 篇</div>
  <h1>一个前台搞定全楼访客：<br>K8s 的 Ingress</h1>
  <p class="sub">不写命令，只讲一个故事：<br>100 个服务，为什么只用一个 80 端口？</p>
  <svg viewBox="0 0 900 340">
    <!-- chaos side -->
    <rect x="20" y="40" width="380" height="260" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="210" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">❌ 没有前台</text>
    <text x="210" y="130" text-anchor="middle" fill="#e8ecf3" font-size="18">访客要记：85.1:30001</text>
    <text x="210" y="168" text-anchor="middle" fill="#e8ecf3" font-size="18">85.1:30002</text>
    <text x="210" y="206" text-anchor="middle" fill="#e8ecf3" font-size="18">85.1:30003 ……</text>
    <text x="210" y="265" text-anchor="middle" fill="#ff6b6b" font-size="20" font-weight="bold">端口墙 = 记忆噩梦</text>
    <!-- arrow -->
    <text x="450" y="185" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- ingress side -->
    <rect x="500" y="40" width="380" height="260" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="690" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ 有前台（Ingress）</text>
    <text x="690" y="135" text-anchor="middle" fill="#e8ecf3" font-size="18">app.example.com/api → 服务A</text>
    <text x="690" y="173" text-anchor="middle" fill="#e8ecf3" font-size="18">app.example.com/admin → 服务B</text>
    <text x="690" y="211" text-anchor="middle" fill="#e8ecf3" font-size="18">blog.example.com/ → 服务C</text>
    <text x="690" y="265" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">只记一个域名 · 全搞定</text>
  </svg>
</div>
<!-- SECTION 2: 三种进门方式 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">01 · 痛在哪</div>
  <h2>开侧门 vs 拉专线 vs 设前台</h2>
  <p class="sub">暴露服务的三种方式，就是三种访客接待方案</p>
  <svg viewBox="0 0 900 360">
    <g>
      <rect x="30" y="30" width="270" height="140" rx="16" fill="#1a2334"/>
      <text x="165" y="70" text-anchor="middle" font-size="26">🚪</text>
      <text x="165" y="105" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">NodePort = 开侧门</text>
      <text x="165" y="140" text-anchor="middle" fill="#9fb0c9" font-size="15">每家一个门牌号 30001…</text>
      <rect x="30" y="190" width="270" height="140" rx="16" fill="#1a2334"/>
      <text x="165" y="230" text-anchor="middle" font-size="26">💸</text>
      <text x="165" y="265" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">LoadBalancer = 专线</text>
      <text x="165" y="300" text-anchor="middle" fill="#9fb0c9" font-size="15">每家一条专线，贵！</text>
    </g>
    <rect x="330" y="30" width="540" height="300" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="600" y="75" text-anchor="middle" font-size="28">🛎️</text>
    <text x="600" y="112" text-anchor="middle" fill="#5dd97c" font-size="22" font-weight="bold">Ingress = 大楼前台</text>
    <text x="600" y="150" text-anchor="middle" fill="#e8ecf3" font-size="16">访客只认一个地址（域名）</text>
    <text x="600" y="185" text-anchor="middle" fill="#e8ecf3" font-size="16">前台看你要找谁（路径），自动转接</text>
    <text x="470" y="250" font-size="17" fill="#7ee787">/api   ➜ API 服务</text>
    <text x="470" y="285" font-size="17" fill="#7ee787">/admin ➜ 管理后台</text>
    <text x="470" y="320" font-size="17" fill="#7ee787">/      ➜ 官网首页</text>
  </svg>
  <p class="footer-note">一个 Ingress ≈ 一个自动配置的 Nginx 反向代理 —— <span class="em">写 YAML 就加路由，不用手改配置文件</span></p>
</div>
<!-- SECTION 3: 路由效果 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">02 · 怎么转接</div>
  <h2>域名 + 路径 = 导航规则 🗺️</h2>
  <p class="sub">前台手里有两本规则册：看域名，再看路径</p>
  <svg viewBox="0 0 900 400">
    <rect x="330" y="20" width="240" height="70" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="450" y="50" text-anchor="middle" font-size="22">🧑‍💻</text>
    <text x="450" y="78" text-anchor="middle" fill="#e8ecf3" font-size="15">访客：app.example.com/api</text>
    <text x="450" y="130" text-anchor="middle" fill="#5f7392" font-size="36">⬇</text>
    <rect x="300" y="150" width="300" height="80" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="450" y="182" text-anchor="middle" font-size="24">🛎️ Ingress</text>
    <text x="450" y="214" text-anchor="middle" fill="#9fb0c9" font-size="15">查规则册 → 转给对应 Service</text>
    <!-- routes -->
    <path d="M 450 230 C 450 270 200 260 180 300" stroke="#5f7392" fill="none" stroke-width="2"/>
    <path d="M 450 230 L 450 300" stroke="#5dd97c" fill="none" stroke-width="3"/>
    <path d="M 450 230 C 450 270 700 260 720 300" stroke="#5f7392" fill="none" stroke-width="2"/>
    <g>
      <rect x="60"  y="300" width="240" height="80" rx="14" fill="#1a2334"/>
      <text x="180" y="333" text-anchor="middle" fill="#9fb0c9" font-size="16">blog.example.com/</text>
      <text x="180" y="362" text-anchor="middle" font-size="17" fill="#7ee787">➜ 博客服务</text>
      <rect x="330" y="300" width="240" height="80" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="450" y="333" text-anchor="middle" fill="#9fb0c9" font-size="16">app…/api</text>
      <text x="450" y="362" text-anchor="middle" font-size="17" fill="#7ee787" font-weight="bold">➜ API 服务 ✅</text>
      <rect x="600" y="300" width="240" height="80" rx="14" fill="#1a2334"/>
      <text x="720" y="333" text-anchor="middle" fill="#9fb0c9" font-size="16">app…/admin</text>
      <text x="720" y="362" text-anchor="middle" font-size="17" fill="#7ee787">➜ 管理后台</text>
    </g>
  </svg>
  <p class="footer-note">路径匹配：<span class="ok">Prefix</span> 前缀匹配（/api 也匹配 /api/v1）· <span class="em">Exact</span> 精确匹配 · 长路径优先</p>
</div>
<!-- SECTION 4: Ingress 不替代 Service -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">03 · 别误会</div>
  <h2>Ingress 是入口，不是替代品 🤝</h2>
  <p class="sub">前台只负责把人带到门口，屋里的引路还是 Service 干</p>
  <svg viewBox="0 0 900 260">
    <rect x="40" y="60" width="200" height="110" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="140" y="105" text-anchor="middle" font-size="30">🌐</text>
    <text x="140" y="145" text-anchor="middle" fill="#e8ecf3" font-size="17">外部流量</text>
    <text x="285" y="125" text-anchor="middle" fill="#5dd97c" font-size="30">➜</text>
    <rect x="330" y="60" width="200" height="110" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="430" y="105" text-anchor="middle" font-size="30">🛎️</text>
    <text x="430" y="145" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">Ingress 前台</text>
    <text x="575" y="125" text-anchor="middle" fill="#5dd97c" font-size="30">➜</text>
    <rect x="620" y="60" width="240" height="110" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="740" y="105" text-anchor="middle" font-size="30">🚦</text>
    <text x="740" y="145" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">Service 分发给 Pod</text>
    <text x="450" y="230" text-anchor="middle" fill="#9fb0c9" font-size="18">两者是 <tspan fill="#5dd97c" font-weight="bold">协作关系</tspan>，不是替代关系</text>
  </svg>
</div>
<!-- SECTION 5: HTTPS 一个证书 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 加个锁</div>
  <h2>HTTPS：一张证书全站通 🔒</h2>
  <p class="sub">证书挂在 Ingress 上，所有域名统一用，不用每个服务配一遍</p>
  <svg viewBox="0 0 900 280">
    <rect x="300" y="30" width="300" height="80" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="450" y="63" text-anchor="middle" font-size="24">🔐 tls-secret</text>
    <text x="450" y="95" text-anchor="middle" fill="#9fb0c9" font-size="15">证书存在 Secret 里 · Ingress 引用</text>
    <path d="M 450 110 L 200 180 M 450 110 L 450 180 M 450 110 L 700 180" stroke="#5dd97c" stroke-width="2" fill="none"/>
    <g>
      <rect x="90"  y="180" width="220" height="70" rx="14" fill="#1a2334"/>
      <text x="200" y="224" text-anchor="middle" fill="#7ee787" font-size="17">https://app.example.com</text>
      <rect x="340" y="180" width="220" height="70" rx="14" fill="#1a2334"/>
      <text x="450" y="224" text-anchor="middle" fill="#7ee787" font-size="17">https://blog.example.com</text>
      <rect x="590" y="180" width="220" height="70" rx="14" fill="#1a2334"/>
      <text x="700" y="224" text-anchor="middle" fill="#7ee787" font-size="17">https://api.example.com</text>
    </g>
  </svg>
  <p class="footer-note">生产环境标配：<span class="em">cert-manager</span> 自动找 Let's Encrypt 签证书 + 到期自动续期，再也不手动换证书</p>
</div>
<!-- SECTION 6: Annotation 开挂 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">05 · 加功能</div>
  <h2>注解 Annotation：不用写代码开挂 🧩</h2>
  <p class="sub">给 Ingress 加一行注解，就多一个功能</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🔀</div>
      <b style="font-size:18px;color:#ffd54a">路径重写</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">/api/user ➜ /user<br><span class="ok">rewrite-target</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🚦</div>
      <b style="font-size:18px;color:#ffd54a">限流</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">每秒最多 50 个请求<br><span class="ok">limit-rps</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🌍</div>
      <b style="font-size:18px;color:#ffd54a">跨域 CORS</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">放开跨域限制<br><span class="ok">enable-cors</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">HTTPS➜</div>
      <b style="font-size:18px;color:#ffd54a">自动跳转</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">HTTP 自动变 HTTPS<br><span class="ok">ssl-redirect</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">📦</div>
      <b style="font-size:18px;color:#ffd54a">上传限制</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">请求体最大 50m<br><span class="ok">proxy-body-size</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🍪</div>
      <b style="font-size:18px;color:#ffd54a">会话保持</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">同用户同一 Pod<br><span class="ok">affinity: cookie</span></p>
    </div>
  </div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">06 · 一句话</div>
  <h2>总结：前台管理全楼 🏢</h2>
  <p class="sub">Ingress 怎么选，一张表说清</p>
  <div class="grid3">
    <div class="pill"><b>本地测试</b>NodePort 就够 🧪</div>
    <div class="pill"><b>生产 HTTP</b>Ingress 标准方案 🏆</div>
    <div class="pill"><b>TCP/UDP</b>还是 LoadBalancer 🔌</div>
  </div>
  <div class="card" style="margin-top:24px; text-align:center">
    <p style="font-size:23px; line-height:1.6">Service 管内部通信，<span class="em">Ingress 管外部入口</span><br>
    域名+路径做路由，一个 <span class="ok">80/443</span> 全覆盖</p>
    <p class="footer-note" style="margin-top:14px">别忘了装 Ingress Controller（Nginx 版最通用，90% 场景够用）—— 规则是纸，Controller 是干活的前台本尊</p>
  </div>
  <div class="cmd">下集预告：Pod 一重启数据全没了？Volume、PV/PVC —— 给容器装上「硬盘」💾</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

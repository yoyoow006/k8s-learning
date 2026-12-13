<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 10 篇</div>
  <h1>临时工 vs 正式工：<br>StatefulSet 管谁</h1>
  <p class="sub">网关保安能随便换人，<br>但数据库掌柜的，换了名字就天下大乱。</p>
  <svg viewBox="0 0 900 320">
    <rect x="20" y="40" width="380" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="210" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ 临时工 · Deployment</text>
    <text x="210" y="130" text-anchor="middle" fill="#e8ecf3" font-size="18">网站 / 后端服务</text>
    <text x="210" y="168" text-anchor="middle" fill="#e8ecf3" font-size="18">挂了？换一个顶上，没人发现</text>
    <text x="210" y="206" text-anchor="middle" fill="#e8ecf3" font-size="18">名字随机：x2k4p、a9f3q…</text>
    <text x="210" y="252" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">死了就换，无所谓</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <rect x="500" y="40" width="380" height="240" rx="20" fill="#2b1a1e" stroke="#ffd54a" stroke-width="3"/>
    <text x="690" y="85" text-anchor="middle" fill="#ffd54a" font-size="26" font-weight="bold">⚠️ 正式工 · StatefulSet</text>
    <text x="690" y="130" text-anchor="middle" fill="#e8ecf3" font-size="18">数据库 / 消息队列 / 缓存集群</text>
    <text x="690" y="168" text-anchor="middle" fill="#e8ecf3" font-size="18">主库是老大，从库有编号</text>
    <text x="690" y="206" text-anchor="middle" fill="#e8ecf3" font-size="18">名字固定：mysql-0、mysql-1…</text>
    <text x="690" y="252" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">换了就必须还是"原来那个"</text>
  </svg>
</div>
<!-- SECTION 2: Deployment 为什么不行 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">01 · 痛在哪</div>
  <h2>Deployment 管数据库 = 灾难</h2>
  <p class="sub">重启一次，名字变了、数据丢了、主从乱了</p>
  <svg viewBox="0 0 900 300">
    <text x="450" y="40" text-anchor="middle" fill="#ff6b6b" font-size="22" font-weight="bold">Deployment 重启 MySQL 的一天：</text>
    <g font-size="18" fill="#e8ecf3">
      <rect x="40" y="70" width="260" height="80" rx="14" fill="#3a1e1e"/>
      <text x="170" y="100" text-anchor="middle">📛 名字变了</text>
      <text x="170" y="130" text-anchor="middle" fill="#9fb0c9" font-size="15">mysql-x2k4p → mysql-p8w1z</text>
      <rect x="320" y="70" width="260" height="80" rx="14" fill="#3a1e1e"/>
      <text x="450" y="100" text-anchor="middle">💾 数据丢了</text>
      <text x="450" y="130" text-anchor="middle" fill="#9fb0c9" font-size="15">挂载的磁盘对不上号</text>
      <rect x="600" y="70" width="260" height="80" rx="14" fill="#3a1e1e"/>
      <text x="730" y="100" text-anchor="middle">👑 主从乱了</text>
      <text x="730" y="130" text-anchor="middle" fill="#9fb0c9" font-size="15">谁都不知道谁是主库</text>
    </g>
    <g font-size="17" fill="#e8ecf3">
      <text x="110" y="200">需求① 名字固定</text>
      <text x="110" y="240">需求② 每人有自己的盘</text>
      <text x="520" y="200">需求③ 启动讲先来后到</text>
      <text x="520" y="240">需求④ 重启还是原来那个</text>
    </g>
    <text x="450" y="285" text-anchor="middle" fill="#ffd54a" font-size="21" font-weight="bold">这四件事，Deployment 一个都做不到 ❌</text>
  </svg>
</div>
<!-- SECTION 3: 三大保证 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">02 · 三大保证</div>
  <h2>StatefulSet 的三条铁律 📜</h2>
  <p class="sub">正式工的待遇：有名有姓、有专属工位、讲秩序</p>
  <svg viewBox="0 0 900 340">
    <rect x="20" y="30" width="270" height="280" rx="18" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="155" y="75" text-anchor="middle" font-size="34">📛</text>
    <text x="155" y="115" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">名字固定</text>
    <text x="155" y="155" text-anchor="middle" fill="#e8ecf3" font-size="16">mysql-0 / 1 / 2</text>
    <text x="155" y="190" text-anchor="middle" fill="#e8ecf3" font-size="16">重建也不变</text>
    <text x="155" y="240" text-anchor="middle" fill="#9fb0c9" font-size="15">配 Headless DNS</text>
    <text x="155" y="270" text-anchor="middle" fill="#9fb0c9" font-size="15">永远找得到对的那个</text>
    <rect x="315" y="30" width="270" height="280" rx="18" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="75" text-anchor="middle" font-size="34">💾</text>
    <text x="450" y="115" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">一人一块盘</text>
    <text x="450" y="155" text-anchor="middle" fill="#e8ecf3" font-size="16">mysql-0 ↔ 盘A</text>
    <text x="450" y="190" text-anchor="middle" fill="#e8ecf3" font-size="16">mysql-1 ↔ 盘B</text>
    <text x="450" y="240" text-anchor="middle" fill="#9fb0c9" font-size="15">Pod 删了重建</text>
    <text x="450" y="270" text-anchor="middle" fill="#9fb0c9" font-size="15">还挂原来的盘，数据不丢</text>
    <rect x="610" y="30" width="270" height="280" rx="18" fill="#1a2334" stroke="#8b5cf6" stroke-width="2"/>
    <text x="745" y="75" text-anchor="middle" font-size="34">🔢</text>
    <text x="745" y="115" text-anchor="middle" fill="#8b5cf6" font-size="20" font-weight="bold">讲先来后到</text>
    <text x="745" y="155" text-anchor="middle" fill="#e8ecf3" font-size="16">启动：0 → 1 → 2</text>
    <text x="745" y="190" text-anchor="middle" fill="#e8ecf3" font-size="16">删除：2 → 1 → 0</text>
    <text x="745" y="240" text-anchor="middle" fill="#9fb0c9" font-size="15">主库先起，从库跟上</text>
    <text x="745" y="270" text-anchor="middle" fill="#9fb0c9" font-size="15">秩序井然，不抢戏</text>
  </svg>
</div>
<!-- SECTION 4: Headless Service -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 灵魂搭档</div>
  <h2>Headless Service：点名神器 📣</h2>
  <p class="sub">普通前台随机分活，Headless 直接报到名字</p>
  <svg viewBox="0 0 900 300">
    <rect x="30" y="30" width="400" height="230" rx="18" fill="#1a2334" stroke="#5f7392" stroke-width="2"/>
    <text x="230" y="70" text-anchor="middle" fill="#e8ecf3" font-size="20" font-weight="bold">普通 Service = 前台转接 ☎️</text>
    <circle cx="120" cy="150" r="26" fill="#2f6fed"/>
    <text x="120" y="157" text-anchor="middle" font-size="20">🙋</text>
    <rect x="200" y="120" width="90" height="60" rx="10" fill="#233248"/>
    <text x="245" y="157" text-anchor="middle" fill="#ffd54a" font-size="15">入口IP</text>
    <g>
      <circle cx="370" cy="110" r="22" fill="#1e3d2c"/>
      <circle cx="370" cy="150" r="22" fill="#1e3d2c"/>
      <circle cx="370" cy="190" r="22" fill="#1e3d2c"/>
    </g>
    <path d="M 146 150 L 200 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 290 150 C 330 150 335 110 348 110 M 290 150 L 348 150 M 290 150 C 330 150 335 190 348 190" stroke="#5dd97c" stroke-width="3" fill="none"/>
    <text x="230" y="240" text-anchor="middle" fill="#9fb0c9" font-size="15">随便转给一个人，分不清主从</text>
    <rect x="470" y="30" width="400" height="230" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="670" y="70" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">Headless = 点名 🎯</text>
    <g font-size="16" fill="#e8ecf3">
      <text x="520" y="125">喊 mysql-0 →</text>
      <text x="520" y="165">喊 mysql-1 →</text>
      <text x="520" y="205">喊 mysql-2 →</text>
    </g>
    <g font-size="16" fill="#ffd54a">
      <text x="680" y="125">主库本人接电话 👑</text>
      <text x="680" y="165">从库1号接电话</text>
      <text x="680" y="205">从库2号接电话</text>
    </g>
    <text x="670" y="240" text-anchor="middle" fill="#9fb0c9" font-size="15">clusterIP: None，DNS 直接给你单个 Pod 的 IP</text>
  </svg>
</div>
<!-- SECTION 5: 有序启停 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">04 · 讲秩序</div>
  <h2>排队上岗，排队下班 🚶</h2>
  <p class="sub">主库（0号）不到位，后面不许开工</p>
  <svg viewBox="0 0 900 280">
    <text x="240" y="40" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">上班：0 → 1 → 2 ➡️</text>
    <g>
      <circle cx="120" cy="90" r="34" fill="#2f6fed"/>
      <text x="120" y="97" text-anchor="middle" fill="#fff" font-size="17" font-weight="bold">0号</text>
      <text x="120" y="155" text-anchor="middle" fill="#9fb0c9" font-size="15">👑 主库先起</text>
      <text x="300" y="97" text-anchor="middle" fill="#5f7392" font-size="30">→</text>
      <circle cx="380" cy="90" r="34" fill="#233248" opacity="0.55"/>
      <text x="380" y="97" text-anchor="middle" fill="#9fb0c9" font-size="17">1号</text>
      <text x="380" y="155" text-anchor="middle" fill="#9fb0c9" font-size="15">等0号就绪</text>
      <text x="560" y="97" text-anchor="middle" fill="#5f7392" font-size="30">→</text>
      <circle cx="640" cy="90" r="34" fill="#233248" opacity="0.4"/>
      <text x="640" y="97" text-anchor="middle" fill="#9fb0c9" font-size="17">2号</text>
      <text x="640" y="155" text-anchor="middle" fill="#9fb0c9" font-size="15">最后上岗</text>
    </g>
    <text x="660" y="40" text-anchor="middle" fill="#ffd54a" font-size="21" font-weight="bold">⬅️ 下班：2 → 1 → 0</text>
    <g font-size="17" fill="#e8ecf3">
      <text x="200" y="215">✂️ 缩容先删编号最大的</text>
      <text x="540" y="215">📦 删了 Pod 不删盘（保护数据）</text>
    </g>
    <text x="450" y="258" text-anchor="middle" fill="#8496b3" font-size="15">缩容删掉的盘先留着，哪天扩容回来，数据还在</text>
  </svg>
</div>
<!-- SECTION 6: 怎么选 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">05 · 怎么选</div>
  <h2>问自己一个问题就够了</h2>
  <p class="sub">这个 Pod 被替换后，"还是它"重要吗？</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🛴</div>
      <b style="font-size:19px;color:#5dd97c">不重要 → Deployment</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">网站、API、定时任务<br>随便换，随便扩，简单省心</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">👑</div>
      <b style="font-size:19px;color:#ffd54a">重要 → StatefulSet</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">MySQL、Redis 集群、Kafka<br>有名字、有专属盘、讲顺序</p>
    </div>
  </div>
  <div class="card" style="text-align:center">
    <p style="font-size:22px; line-height:1.6">实用原则：能用 Deployment 就用 Deployment。<br>
    <span class="em">生产数据库交给 Operator 打理</span>（MySQL / Redis / Kafka Operator）</p>
    <p class="footer-note">Operator = 会自己管集群的"专职管家"，备份、故障恢复全自动</p>
  </div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">06 · 一图总结</div>
  <h2>StatefulSet = 正式工编制 📋</h2>
  <div class="grid3">
    <div class="pill"><b>名字固定</b>mysql-0 永远是 mysql-0</div>
    <div class="pill"><b>专属存储</b>一人一块盘，删人不删盘</div>
    <div class="pill"><b>有序启停</b>正着上，逆着下</div>
  </div>
  <div class="card" style="margin-top:24px; text-align:center">
    <p style="font-size:24px; line-height:1.5">一句话总结：<br>
    Deployment 管<span class="ok">"随时可换的临时工"</span>，<br>StatefulSet 管<span class="em">"换了会出事的正式工"</span></p>
  </div>
  <div class="cmd">下集预告：有些岗位每层楼都得派一个人 —— 日志收集、监控 Agent，DaemonSet 登场 🛎️</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

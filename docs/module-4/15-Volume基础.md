<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 15 篇</div>
  <h1>容器重启数据就没了？<br>给它装块「硬盘」</h1>
  <p class="sub">不写命令，只讲一个故事：<br>Volume = 容器的外接硬盘</p>
  <svg viewBox="0 0 900 330">
    <!-- without volume -->
    <rect x="20" y="40" width="380" height="250" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="210" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">❌ 没有硬盘</text>
    <text x="210" y="130" text-anchor="middle" fill="#e8ecf3" font-size="18">容器像酒店客房 🏨</text>
    <text x="210" y="168" text-anchor="middle" fill="#e8ecf3" font-size="18">退房 = 保洁全清走</text>
    <text x="210" y="206" text-anchor="middle" fill="#e8ecf3" font-size="18">换房 = 东西找不到</text>
    <text x="210" y="262" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">重启一次 · 数据清零</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- with volume -->
    <rect x="500" y="40" width="380" height="250" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="690" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ 挂上 Volume</text>
    <text x="690" y="130" text-anchor="middle" fill="#e8ecf3" font-size="18">数据搬到房间外的仓库 📦</text>
    <text x="690" y="168" text-anchor="middle" fill="#e8ecf3" font-size="18">重启？数据还在</text>
    <text x="690" y="206" text-anchor="middle" fill="#e8ecf3" font-size="18">多个容器？可以共享</text>
    <text x="690" y="262" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">数据不再跟容器一起死</text>
  </svg>
</div>
<!-- SECTION 2: emptyDir -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 草稿纸</div>
  <h2>emptyDir = 办公室共享白板 📝</h2>
  <p class="sub">大家都能写，下班（Pod 删）自动擦干净</p>
  <svg viewBox="0 0 900 340">
    <rect x="150" y="40" width="600" height="120" rx="18" fill="#1e3d2c" stroke="#5dd97c" stroke-width="3"/>
    <text x="450" y="85" text-anchor="middle" font-size="24" fill="#5dd97c" font-weight="bold">📋 emptyDir 共享白板</text>
    <text x="450" y="125" text-anchor="middle" fill="#e8ecf3" font-size="17">Pod 创建时出现 · Pod 里所有容器都能读写</text>
    <!-- containers -->
    <rect x="230" y="220" width="170" height="80" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="315" y="255" text-anchor="middle" font-size="22">📦 主容器</text>
    <text x="315" y="285" text-anchor="middle" fill="#9fb0c9" font-size="15">写日志 ✍️</text>
    <rect x="500" y="220" width="170" height="80" rx="14" fill="#1a2334" stroke="#8b5cf6" stroke-width="2"/>
    <text x="585" y="255" text-anchor="middle" font-size="22">📦 Sidecar</text>
    <text x="585" y="285" text-anchor="middle" fill="#9fb0c9" font-size="15">读日志上报 📤</text>
    <path d="M 330 220 L 400 160 M 560 220 L 500 160" stroke="#5dd97c" stroke-width="2" fill="none"/>
    <text x="450" y="330" text-anchor="middle" fill="#9fb0c9" font-size="16">⚠️ Pod 一删 —— 白板连字一起消失 ❌</text>
  </svg>
  <p class="footer-note">还有隐藏模式：<span class="em">medium: Memory</span> —— 用内存当白板，速度起飞，但也吃内存（记得 sizeLimit）</p>
</div>
<!-- SECTION 3: hostPath -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 本地保险柜</div>
  <h2>hostPath = 挂在楼下储物间 🔐</h2>
  <p class="sub">东西在楼里（Node 上）确实丢不了，但只在这栋楼找得到</p>
  <svg viewBox="0 0 900 340">
    <!-- node1 -->
    <rect x="40" y="40" width="380" height="250" rx="18" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="230" y="80" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">Node-1 号楼</text>
    <rect x="90" y="110" width="130" height="90" rx="12" fill="#233248"/>
    <text x="155" y="150" text-anchor="middle" font-size="22">📦 Pod</text>
    <text x="155" y="182" text-anchor="middle" fill="#9fb0c9" font-size="14">挂载目录</text>
    <rect x="270" y="110" width="130" height="90" rx="12" fill="#4a3a1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="335" y="150" text-anchor="middle" font-size="22">🔐 /data</text>
    <text x="335" y="182" text-anchor="middle" fill="#ffd54a" font-size="14">宿主机目录</text>
    <text x="230" y="250" text-anchor="middle" fill="#9fb0c9" font-size="15">Pod 删了，数据还在 Node 上 ✅</text>
    <!-- node2 -->
    <rect x="480" y="40" width="380" height="250" rx="18" fill="#1a2334" stroke="#5f7392" stroke-width="2"/>
    <text x="670" y="80" text-anchor="middle" fill="#9fb0c9" font-size="20" font-weight="bold">Node-2 号楼</text>
    <rect x="530" y="110" width="130" height="90" rx="12" fill="#233248"/>
    <text x="595" y="150" text-anchor="middle" font-size="22">📦 Pod</text>
    <text x="595" y="182" text-anchor="middle" fill="#9fb0c9" font-size="14">被调度过来</text>
    <rect x="710" y="110" width="130" height="90" rx="12" fill="#3a1e1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="775" y="150" text-anchor="middle" font-size="22">🕳️ /data</text>
    <text x="775" y="182" text-anchor="middle" fill="#ff6b6b" font-size="14">空的！</text>
    <text x="670" y="250" text-anchor="middle" fill="#ff6b6b" font-size="16" font-weight="bold">换楼 = 数据找不到 ❌</text>
  </svg>
  <p class="footer-note">三大陷阱：绑定 Node · 安全风险（别挂 /etc、docker.sock）· 多 Pod 互踩。<span class="ok">只用于调试和节点日志收集</span></p>
</div>
<!-- SECTION 4: NFS -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 共享网盘</div>
  <h2>NFS = 公司共享网盘 ☁️</h2>
  <p class="sub">数据放在楼外的机房，从哪栋楼登录看到的都是同一份</p>
  <svg viewBox="0 0 900 360">
    <!-- nfs server -->
    <rect x="300" y="30" width="300" height="90" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="450" y="66" text-anchor="middle" font-size="24">🗄️ NFS 服务器</text>
    <text x="450" y="100" text-anchor="middle" fill="#9fb0c9" font-size="15">楼外独立仓库 · 谁都能连</text>
    <path d="M 450 120 L 200 210 M 450 120 L 450 210 M 450 120 L 700 210" stroke="#5dd97c" stroke-width="2" fill="none"/>
    <g>
      <rect x="80"  y="210" width="240" height="90" rx="14" fill="#1a2334"/>
      <text x="200" y="245" text-anchor="middle" font-size="18">📦 Pod @ Node-1</text>
      <text x="200" y="278" text-anchor="middle" fill="#5dd97c" font-size="15">读写同一份数据</text>
      <rect x="330" y="210" width="240" height="90" rx="14" fill="#1a2334"/>
      <text x="450" y="245" text-anchor="middle" font-size="18">📦 Pod @ Node-2</text>
      <text x="450" y="278" text-anchor="middle" fill="#5dd97c" font-size="15">读写同一份数据</text>
      <rect x="580" y="210" width="240" height="90" rx="14" fill="#1a2334"/>
      <text x="700" y="245" text-anchor="middle" font-size="18">📦 Pod @ Node-3</text>
      <text x="700" y="278" text-anchor="middle" fill="#5dd97c" font-size="15">读写同一份数据</text>
    </g>
    <text x="450" y="340" text-anchor="middle" fill="#9fb0c9" font-size="16">Pod 随便迁移 —— 数据始终跟着 NFS 走 ✅ 真正的持久化</text>
  </svg>
</div>
<!-- SECTION 5: 三兄弟对比 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 怎么选</div>
  <h2>三种硬盘，一秒选对 🧭</h2>
  <p class="sub">草稿纸 / 储物间 / 网盘，各管一件事</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📝</div>
      <b style="font-size:19px;color:#ffd54a">emptyDir</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">临时缓存<br>Sidecar 共享<br><span class="bad">Pod 删 = 数据删</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🔐</div>
      <b style="font-size:19px;color:#ffd54a">hostPath</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">单机调试<br>节点日志收集<br><span class="bad">换 Node = 找不到</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">☁️</div>
      <b style="font-size:19px;color:#ffd54a">NFS</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">多 Pod 共享<br>跨节点持久化<br><span class="ok">数据真正安全</span></p>
    </div>
  </div>
  <div class="card" style="margin-top:22px; text-align:center">
    <p style="font-size:19px; color:#e8ecf3">决策一句话：<br>
    临时数据 → <span class="em">emptyDir</span> ｜ 单机折腾 → <span class="em">hostPath</span> ｜ 正经数据 → <span class="ok">NFS 或下篇的 PVC</span></p>
  </div>
</div>
<!-- SECTION 6: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 一句话</div>
  <h2>总结：给容器外接硬盘 💾</h2>
  <p class="sub">容器文件系统是临时的，Volume 是唯一的解耦方案</p>
  <div class="card" style="text-align:center">
    <p style="font-size:23px; line-height:1.6">
      <span class="bad">没 Volume</span>：重启 = 数据清零，迁移 = 东西丢了<br>
      <span class="ok">有 Volume</span>：该临时的临时，该持久的持久
    </p>
    <p class="footer-note" style="margin-top:16px">记忆口诀：emptyDir 草稿纸 · hostPath 本地保险柜 · NFS 网络网盘</p>
  </div>
  <div class="cmd">下集预告：手动管存储太累？PV & PVC —— 像申请工位一样申请存储，K8s 自动分配 🪑</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

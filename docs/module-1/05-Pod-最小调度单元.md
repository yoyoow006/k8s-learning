<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 5 篇</div>
  <h1>Pod：K8s 最小单位的秘密</h1>
  <p class="sub">K8s 调度的不是容器，是"项目小组"。<br>今天拆开宿舍，看看里面住着谁</p>
  <svg viewBox="0 0 900 300">
    <!-- docker side -->
    <rect x="40" y="40" width="380" height="220" rx="20" fill="#1a2334" stroke="#5f7392" stroke-width="2"/>
    <text x="230" y="85" text-anchor="middle" fill="#9fb0c9" font-size="24" font-weight="bold">Docker 眼里 👀</text>
    <rect x="80"  y="120" width="90" height="100" rx="10" fill="#233248"/>
    <rect x="190" y="120" width="90" height="100" rx="10" fill="#233248"/>
    <rect x="300" y="120" width="90" height="100" rx="10" fill="#233248"/>
    <text x="125" y="180" text-anchor="middle" font-size="28">🐘</text>
    <text x="235" y="180" text-anchor="middle" font-size="28">🐘</text>
    <text x="345" y="180" text-anchor="middle" font-size="28">🐘</text>
    <text x="230" y="245" text-anchor="middle" fill="#9fb0c9" font-size="16">一个个独立的员工</text>
    <!-- k8s side -->
    <rect x="480" y="40" width="380" height="220" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="670" y="85" text-anchor="middle" fill="#5dd97c" font-size="24" font-weight="bold">K8s 眼里 👀</text>
    <rect x="540" y="120" width="260" height="100" rx="10" fill="#1e3d2c" stroke="#5dd97c" stroke-dasharray="8 6"/>
    <text x="620" y="180" text-anchor="middle" font-size="28">🐘📝</text>
    <text x="730" y="180" text-anchor="middle" font-size="28">🐘🛡️</text>
    <text x="670" y="245" text-anchor="middle" fill="#5dd97c" font-size="16">一个个完整的小组（Pod）</text>
  </svg>
</div>
<!-- SECTION 2: 宿舍解剖图 -->
<div class="section">
  <div class="tag" style="background:#5dd97c;color:#122b1e">01 · 解剖</div>
  <h2>宿舍解剖图：谁住里面？</h2>
  <p class="sub">一个隐形室友撑起整间屋子的网络</p>
  <svg viewBox="0 0 900 420">
    <!-- pod outline -->
    <rect x="60" y="30" width="780" height="300" rx="22" fill="#1a2334" stroke="#5dd97c" stroke-width="4" stroke-dasharray="12 8"/>
    <text x="100" y="70" fill="#5dd97c" font-size="22" font-weight="bold">Pod 宿舍（共一个 IP）</text>
    <!-- pause -->
    <rect x="100" y="100" width="180" height="190" rx="14" fill="#233248" stroke="#8b5cf6" stroke-width="2"/>
    <text x="190" y="165" text-anchor="middle" font-size="36">👻</text>
    <text x="190" y="205" text-anchor="middle" fill="#8b5cf6" font-size="18" font-weight="bold">Pause 骨架</text>
    <text x="190" y="235" text-anchor="middle" fill="#9fb0c9" font-size="14">隐形 · 几乎不占资源</text>
    <text x="190" y="262" text-anchor="middle" fill="#9fb0c9" font-size="14">持有宿舍的"门牌"（IP）</text>
    <!-- app -->
    <rect x="330" y="100" width="240" height="190" rx="14" fill="#1e3d2c" stroke="#5dd97c" stroke-width="2"/>
    <text x="450" y="165" text-anchor="middle" font-size="36">🐘</text>
    <text x="450" y="205" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">主容器</text>
    <text x="450" y="235" text-anchor="middle" fill="#9fb0c9" font-size="14">你的应用（如 nginx）</text>
    <text x="450" y="262" text-anchor="middle" fill="#9fb0c9" font-size="14">宿舍里的正经室友</text>
    <!-- sidecar -->
    <rect x="620" y="100" width="180" height="190" rx="14" fill="#233248" stroke="#ffd54a" stroke-width="2"/>
    <text x="710" y="165" text-anchor="middle" font-size="36">📝</text>
    <text x="710" y="205" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">Sidecar 副驾</text>
    <text x="710" y="235" text-anchor="middle" fill="#9fb0c9" font-size="14">日志收集 / 代理</text>
    <text x="710" y="262" text-anchor="middle" fill="#9fb0c9" font-size="14">帮主容器打杂</text>
    <!-- shared -->
    <text x="450" y="365" text-anchor="middle" fill="#e8ecf3" font-size="19">共享：<span class="em">同一个 IP</span> · 端口空间 · 存储卷</text>
  </svg>
  <div class="card" style="text-align:center">
    <p style="font-size:19px">室友之间互打电话不用号码 —— 直接喊（<span class="ok">localhost</span>）</p>
  </div>
</div>
<!-- SECTION 3: 生命周期 -->
<div class="section">
  <div class="tag" style="background:#ffd54a;color:#1a2334">02 · 一生</div>
  <h2>Pod 的一生：四种状态</h2>
  <p class="sub">从排队到上岗，还有翻车重修</p>
  <svg viewBox="0 0 900 360">
    <g font-size="17">
      <rect x="40" y="60" width="180" height="110" rx="16" fill="#233248" stroke="#ffd54a" stroke-width="3"/>
      <text x="130" y="100" text-anchor="middle" fill="#ffd54a" font-size="21" font-weight="bold">Pending ⏳</text>
      <text x="130" y="135" text-anchor="middle" fill="#9fb0c9" font-size="15">排队中：等调度 / 拉镜像</text>
      <text x="240" y="120" text-anchor="middle" fill="#5f7392" font-size="30">➜</text>
      <rect x="360" y="60" width="180" height="110" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
      <text x="450" y="100" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">Running 🏃</text>
      <text x="450" y="135" text-anchor="middle" fill="#9fb0c9" font-size="15">上岗了：容器跑起来</text>
      <text x="560" y="120" text-anchor="middle" fill="#5f7392" font-size="30">➜</text>
      <rect x="660" y="30" width="200" height="75" rx="16" fill="#1a2334" stroke="#5dd97c"/>
      <text x="760" y="62" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">Succeeded ✅</text>
      <text x="760" y="88" text-anchor="middle" fill="#9fb0c9" font-size="14">干完收工（任务型）</text>
      <rect x="660" y="130" width="200" height="75" rx="16" fill="#1a2334" stroke="#ff6b6b"/>
      <text x="760" y="162" text-anchor="middle" fill="#ff6b6b" font-size="18" font-weight="bold">Failed ❌</text>
      <text x="760" y="188" text-anchor="middle" fill="#9fb0c9" font-size="14">出师未捷</text>
      <!-- crashloop -->
      <rect x="360" y="240" width="180" height="100" rx="16" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
      <text x="450" y="278" text-anchor="middle" fill="#ff6b6b" font-size="19" font-weight="bold">💀 CrashLoop</text>
      <text x="450" y="308" text-anchor="middle" fill="#9fb0c9" font-size="14">起 → 崩 → 起 → 崩 循环</text>
      <text x="450" y="332" text-anchor="middle" fill="#ff6b6b" font-size="14">新手最常见，查日志！</text>
      <path d="M 450 170 L 450 235" stroke="#ff6b6b" stroke-width="3" stroke-dasharray="7 5" fill="none"/>
      <text x="500" y="210" fill="#ff6b6b" font-size="15">启动即崩</text>
    </g>
  </svg>
  <div class="card" style="text-align:center">
    <p style="font-size:19px">删除 Pod 不 "<span class="bad">秒杀</span>"：先给 30 秒收拾东西（SIGTERM），<br>不走的才强制清场（SIGKILL）—— <span class="em">优雅终止</span></p>
  </div>
</div>
<!-- SECTION 4: Init + Sidecar -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">03 · 队友</div>
  <h2>两种特殊队友</h2>
  <p class="sub">开工前的检查员 + 全程陪同的副驾</p>
  <div class="grid2">
    <div class="card" style="margin-bottom:0">
      <div style="text-align:center;font-size:44px">🕵️</div>
      <b style="font-size:21px;color:#ffd54a">Init Container 开工检查员</b>
      <div class="cmd" style="margin-top:12px;text-align:left">init: 等数据库就绪？✅ 过<br>init: 下载配置文件？✅ 过<br>──────────────<br>主容器这才启动 🚀</div>
      <p style="color:#9fb0c9;font-size:15px;margin-top:10px">按顺序一个个来，<span class="ok">全部通过才放行</span></p>
    </div>
    <div class="card" style="margin-bottom:0">
      <div style="text-align:center;font-size:44px">🛵</div>
      <b style="font-size:21px;color:#ffd54a">Sidecar 全程副驾</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:10px">主容器专心写日志 📝<br>Sidecar 同一目录读走、上传<br><span class="ok">主容器一行代码不用改</span></p>
      <p class="footer-note">其他剧本：网络代理（Istio）、配置热更新、监控代理</p>
    </div>
  </div>
</div>
<!-- SECTION 5: 资源 + 健康检查 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">04 · 管规矩</div>
  <h2>配额 + 体检：不设不行</h2>
  <p class="sub">requests 是"最低工资"，limits 是"消费上限"</p>
  <div class="grid2">
    <div class="card" style="margin-bottom:0">
      <b style="font-size:21px;color:#ffd54a">💰 资源配额</b>
      <div class="cmd" style="margin-top:12px;text-align:left">requests:  cpu 250m / 内存 256Mi<br>    → 调度员按这个找工位<br>limits:    cpu 1 核 / 内存 512Mi<br>    → 超内存？直接 OOM 杀掉 ⚰️</div>
      <p style="color:#9fb0c9;font-size:15px;margin-top:10px">不设 limits = 开空头支票，<span class="bad">会坑死邻居</span></p>
    </div>
    <div class="card" style="margin-bottom:0">
      <b style="font-size:21px;color:#ffd54a">🩺 三种体检（Probe）</b>
      <p style="font-size:16px;line-height:2.1;margin-top:8px">
        ❤️ <span class="em">liveness</span> 还活着吗？→ 挂了就重启<br>
        🚦 <span class="ok">readiness</span> 能接客吗？→ 不行就撤下流量<br>
        🐣 <span class="em">startup</span> 启动好了吗？→ 保护启动慢的大块头（Java）
      </p>
    </div>
  </div>
  <svg viewBox="0 0 900 110" style="margin-top:22px">
    <rect x="30" y="15" width="840" height="80" rx="14" fill="#1a2334"/>
    <text x="450" y="48" text-anchor="middle" fill="#e8ecf3" font-size="17">一个类比：liveness 查"还有气吗"，readiness 查"能干活吗"</text>
    <text x="450" y="80" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">人还在但请病假 = 不该接单（摘出流量，但别重启）</text>
  </svg>
</div>
<!-- SECTION 6: 总结 -->
<div class="section">
  <div class="tag">05 · 总结</div>
  <h2>Pod 速查卡</h2>
  <p class="sub">五条刻进脑子里</p>
  <div class="grid3">
    <div class="pill" style="width:100%"><b>最小单位</b>是 Pod 不是容器</div>
    <div class="pill" style="width:100%"><b>👻 Pause</b>隐形骨架，撑起共享 IP</div>
    <div class="pill" style="width:100%"><b>Sidecar</b>副驾帮打杂，主容器不改码</div>
    <div class="pill" style="width:100%"><b>配额必设</b>不设 limits 会坑邻居</div>
    <div class="pill" style="width:100%"><b>三体检</b>活着 / 能接客 / 启动好了</div>
    <div class="pill" style="width:100%"><b>优雅终止</b>处理 SIGTERM，别等强杀</div>
  </div>
  <div class="card" style="margin-top:24px;text-align:center">
    <p style="font-size:23px;line-height:1.6">排错三板斧：<br><span class="em">get</span> 看状态 → <span class="ok">describe</span> 看事件 → <span class="bad">logs --previous</span> 看崩溃现场</p>
  </div>
  <div class="cmd">下集预告：声明式 API 与控制循环 —— 为什么 apply 一敲，全世界都动了 🔁</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

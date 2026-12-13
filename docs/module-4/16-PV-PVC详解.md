<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 16 篇</div>
  <h1>像申请工位一样申请存储：<br>PV 与 PVC</h1>
  <p class="sub">不写命令，只讲一个故事：<br>开发只管申请，存储细节让行政去操心</p>
  <svg viewBox="0 0 900 330">
    <!-- before -->
    <rect x="20" y="40" width="380" height="250" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="210" y="85" text-anchor="middle" fill="#ff6b6b" font-size="25" font-weight="bold">❌ 以前：员工自己租房</text>
    <text x="210" y="130" text-anchor="middle" fill="#e8ecf3" font-size="17">NFS 地址写死在代码里</text>
    <text x="210" y="165" text-anchor="middle" fill="#e8ecf3" font-size="17">房东电话 · 几平米 · 押一付三</text>
    <text x="210" y="205" text-anchor="middle" fill="#e8ecf3" font-size="17">换房东 = 全员改配置</text>
    <text x="210" y="260" text-anchor="middle" fill="#ff6b6b" font-size="20" font-weight="bold">开发者 ≠ 中介</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- after -->
    <rect x="500" y="40" width="380" height="250" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="690" y="85" text-anchor="middle" fill="#5dd97c" font-size="25" font-weight="bold">✅ 现在：行政统一租楼</text>
    <text x="690" y="130" text-anchor="middle" fill="#e8ecf3" font-size="17">员工只填一张申请单：5Gi</text>
    <text x="690" y="165" text-anchor="middle" fill="#e8ecf3" font-size="17">行政（管理员）提前备好房源</text>
    <text x="690" y="205" text-anchor="middle" fill="#e8ecf3" font-size="17">K8s 自动匹配：申请 ↔ 房源</text>
    <text x="690" y="260" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">申请单 = PVC · 房源 = PV</text>
  </svg>
</div>
<!-- SECTION 2: 三层结构 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 新架构</div>
  <h2>Pod → PVC → PV → 真实存储 🪜</h2>
  <p class="sub">三层解耦，谁也不用认识谁底下的那位</p>
  <svg viewBox="0 0 900 380">
    <rect x="330" y="20" width="240" height="70" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="450" y="52" text-anchor="middle" font-size="20">📦 Pod（应用）</text>
    <text x="450" y="80" text-anchor="middle" fill="#9fb0c9" font-size="14">只说：我要用 mysql-pvc</text>
    <text x="450" y="125" text-anchor="middle" fill="#5f7392" font-size="30">⬇</text>
    <rect x="300" y="140" width="300" height="70" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="450" y="172" text-anchor="middle" font-size="20" fill="#5dd97c" font-weight="bold">📝 PVC（申请单）</text>
    <text x="450" y="200" text-anchor="middle" fill="#9fb0c9" font-size="14">开发者填：我要 5Gi，能读写</text>
    <text x="450" y="245" text-anchor="middle" fill="#5f7392" font-size="30">⬇</text>
    <rect x="300" y="260" width="300" height="70" rx="14" fill="#1a2334" stroke="#ffd54a" stroke-width="3"/>
    <text x="450" y="292" text-anchor="middle" font-size="20" fill="#ffd54a" font-weight="bold">🏢 PV（房源）</text>
    <text x="450" y="320" text-anchor="middle" fill="#9fb0c9" font-size="14">管理员建：10Gi 的 NFS 房源</text>
    <text x="450" y="365" text-anchor="middle" fill="#9fb0c9" font-size="15">⬇ 底下才是真实的 NFS / 云盘 / Ceph</text>
  </svg>
  <p class="footer-note">好处：开发者不用知道存储在哪 · 存储后端随时可换 · 管理员统一管控</p>
</div>
<!-- SECTION 3: 绑定规则 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 怎么配对</div>
  <h2>申请单和房源怎么配上对？💘</h2>
  <p class="sub">三个条件全满足才牵手：楼层对 · 类型对 · 够大</p>
  <svg viewBox="0 0 900 330">
    <rect x="60" y="40" width="300" height="90" rx="14" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="210" y="75" text-anchor="middle" font-size="19" fill="#5dd97c" font-weight="bold">📝 PVC 申请</text>
    <text x="210" y="112" text-anchor="middle" fill="#e8ecf3" font-size="16">楼层 manual-nfs · RWO · 5Gi</text>
    <!-- pv candidates -->
    <g font-size="16">
      <rect x="500" y="30" width="360" height="56" rx="12" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="530" y="65" fill="#5dd97c">✅ PV-2：manual-nfs · RWO · 5Gi</text>
      <rect x="500" y="100" width="360" height="56" rx="12" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="530" y="135" fill="#9fb0c9">✅ PV-1：manual-nfs · RWO · 10Gi（也行）</text>
      <rect x="500" y="170" width="360" height="56" rx="12" fill="#3a1e1e" stroke="#ff6b6b" stroke-width="2"/>
      <text x="530" y="205" fill="#ff6b6b">❌ PV-3：manual-nfs · RWO · 3Gi（太小）</text>
      <rect x="500" y="240" width="360" height="56" rx="12" fill="#3a1e1e" stroke="#ff6b6b" stroke-width="2"/>
      <text x="530" y="275" fill="#ff6b6b">❌ PV-4：manual-fast · RWO · 10Gi（楼层不对）</text>
    </g>
    <text x="450" y="320" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">多个都能满足？选最小的那个 —— 不浪费房源</text>
  </svg>
  <p class="footer-note">三要素：<span class="em">storageClassName 一致</span>（区分大小写！）+ <span class="em">accessMode 兼容</span> + <span class="em">PV 容量 ≥ PVC 容量</span>。注意 PVC 是命名空间级的，Pod 要和它同 namespace</p>
</div>
<!-- SECTION 4: 生命周期 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">03 · 退租之后</div>
  <h2>房源的四种状态与回收政策 ♻️</h2>
  <p class="sub">员工退租（PVC 删了），房子和数据怎么办？</p>
  <svg viewBox="0 0 900 240">
    <g font-size="16">
      <rect x="30" y="40" width="180" height="90" rx="14" fill="#1a2334"/>
      <text x="120" y="75" text-anchor="middle" fill="#9fb0c9" font-weight="bold">🟦 Available</text>
      <text x="120" y="108" text-anchor="middle" fill="#e8ecf3" font-size="14">空房，等申请</text>
      <text x="240" y="90" text-anchor="middle" fill="#5f7392" font-size="26">➜</text>
      <rect x="270" y="40" width="180" height="90" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="360" y="75" text-anchor="middle" fill="#5dd97c" font-weight="bold">🟩 Bound</text>
      <text x="360" y="108" text-anchor="middle" fill="#e8ecf3" font-size="14">已配对，Pod 可用</text>
      <text x="480" y="90" text-anchor="middle" fill="#5f7392" font-size="26">➜</text>
      <rect x="510" y="40" width="180" height="90" rx="14" fill="#1a2334"/>
      <text x="600" y="75" text-anchor="middle" fill="#ffd54a" font-weight="bold">🟨 Released</text>
      <text x="600" y="108" text-anchor="middle" fill="#e8ecf3" font-size="14">退租，等处理</text>
      <text x="720" y="90" text-anchor="middle" fill="#5f7392" font-size="26">➜</text>
      <rect x="740" y="40" width="130" height="90" rx="14" fill="#3a1e1e"/>
      <text x="805" y="75" text-anchor="middle" fill="#ff6b6b" font-weight="bold">🟥 Failed</text>
      <text x="805" y="108" text-anchor="middle" fill="#e8ecf3" font-size="14">回收失败</text>
    </g>
    <text x="450" y="200" text-anchor="middle" fill="#9fb0c9" font-size="17">Released 之后，看回收策略：</text>
  </svg>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🏦</div>
      <b style="font-size:19px;color:#5dd97c">Retain 保留</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">数据和房源都留着，管理员手动处理<br><span class="ok">静态 PV · 重要数据</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🧨</div>
      <b style="font-size:19px;color:#ff6b6b">Delete 删除</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">PV 和底层存储一起消失<br><span class="em">动态 PV · 临时数据</span></p>
    </div>
  </div>
  <p class="footer-note">原则：<span class="em">静态 PV 用 Retain，动态 PV 用 Delete</span>。Recycle 已废弃，别用</p>
</div>
<!-- SECTION 5: 访问模式 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">04 · 使用规则</div>
  <h2>AccessMode：几个人能用？👥</h2>
  <p class="sub">声明这块存储的"使用人数上限"</p>
  <div class="grid3">
    <div class="pill"><b>RWO 单机读写</b>数据库首选 🗄️</div>
    <div class="pill"><b>ROX 多机只读</b>静态资源 📄</div>
    <div class="pill"><b>RWX 多机读写</b>共享文件 NFS 🤝</div>
  </div>
  <div class="card" style="margin-top:24px; text-align:center">
    <p style="font-size:19px;line-height:1.6">扩容：<span class="ok">可以，只能变大不能缩小</span> 📈<br>
    缩容直接报错 —— 没人能把正在用的盘子切掉一角</p>
  </div>
  <p class="footer-note">⚠️ AccessMode 不是底层锁，只是约束调度器的声明——声明 RWO 但底层是 NFS，K8s 不会物理阻止多节点挂载</p>
</div>
<!-- SECTION 6: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 一句话</div>
  <h2>总结：存储也走行政流程 🏢</h2>
  <p class="sub">但凡数据重要，就用 PV/PVC</p>
  <div class="card" style="text-align:center">
    <p style="font-size:23px; line-height:1.6">
      PV = <span class="em">房源</span>（管理员建） ｜ PVC = <span class="em">申请单</span>（开发者填）<br>
      Pod → PVC → PV → 真实存储，<span class="ok">三层解耦</span>
    </p>
    <p class="footer-note" style="margin-top:16px">多写几行 YAML，总比数据丢了强</p>
  </div>
  <div class="cmd">下集预告：还得提前建 PV？太累了 —— StorageClass：说一声就自动建房 🏗️</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

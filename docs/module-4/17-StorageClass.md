<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 17 篇</div>
  <h1>客房自动分配：<br>StorageClass 按需建房</h1>
  <p class="sub">不写命令，只讲一个故事：<br>客人报个数，房间自动变出来</p>
  <svg viewBox="0 0 900 330">
    <!-- static -->
    <rect x="20" y="40" width="380" height="250" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="210" y="85" text-anchor="middle" fill="#ff6b6b" font-size="25" font-weight="bold">❌ 静态供给 = 囤泡面</text>
    <text x="210" y="128" text-anchor="middle" fill="#e8ecf3" font-size="17">提前造好：10 大床 + 5 双床</text>
    <text x="210" y="164" text-anchor="middle" fill="#e8ecf3" font-size="17">来 20 人团？手忙脚乱</text>
    <text x="210" y="200" text-anchor="middle" fill="#e8ecf3" font-size="17">没人住？白白浪费</text>
    <text x="210" y="260" text-anchor="middle" fill="#ff6b6b" font-size="20" font-weight="bold">估多了浪费 · 估少了抓瞎</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- dynamic -->
    <rect x="500" y="40" width="380" height="250" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="690" y="85" text-anchor="middle" fill="#5dd97c" font-size="25" font-weight="bold">✅ 动态供给 = 点外卖</text>
    <text x="690" y="128" text-anchor="middle" fill="#e8ecf3" font-size="17">前台：大床房一间！</text>
    <text x="690" y="164" text-anchor="middle" fill="#e8ecf3" font-size="17">StorageClass 现场施工</text>
    <text x="690" y="200" text-anchor="middle" fill="#e8ecf3" font-size="17">几分钟后房间凭空出现</text>
    <text x="690" y="260" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">PVC 一写 · PV 自动造</text>
  </svg>
</div>
<!-- SECTION 2: 自动流程 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 全自动流水线</div>
  <h2>从申请到入住，全程自动 🛎️</h2>
  <p class="sub">开发者只写一个 PVC，剩下的 K8s + 施工队全包</p>
  <svg viewBox="0 0 900 360">
    <g font-size="16">
      <rect x="40"  y="30" width="250" height="70" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
      <text x="165" y="60"  text-anchor="middle">📝 1. 开发者写 PVC</text>
      <text x="165" y="86"  text-anchor="middle" fill="#9fb0c9" font-size="14">「我要 5Gi，RWX」</text>
      <text x="315" y="65"  text-anchor="middle" fill="#5f7392" font-size="26">➜</text>
      <rect x="340" y="30" width="250" height="70" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="465" y="60"  text-anchor="middle" fill="#5dd97c">🗺️ 2. 查 StorageClass</text>
      <text x="465" y="86"  text-anchor="middle" fill="#9fb0c9" font-size="14">找到对应蓝图纸</text>
      <text x="615" y="65"  text-anchor="middle" fill="#5f7392" font-size="26">➜</text>
      <rect x="640" y="30" width="230" height="70" rx="14" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
      <text x="755" y="60"  text-anchor="middle" fill="#ffd54a">👷 3. 调施工队</text>
      <text x="755" y="86"  text-anchor="middle" fill="#9fb0c9" font-size="14">Provisioner 开工</text>
      <rect x="100" y="180" width="700" height="90" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
      <text x="450" y="215" text-anchor="middle" font-size="18" fill="#5dd97c" font-weight="bold">🏗️ 4. 自动建房 + 自动配对</text>
      <text x="450" y="250" text-anchor="middle" fill="#e8ecf3" font-size="16">后端存储建好 → PV 自动出现（pvc- 开头）→ PVC 状态变 Bound</text>
      <text x="450" y="330" text-anchor="middle" fill="#9fb0c9" font-size="17">全程没人手动创建 PV · 没人 SSH 去服务器建目录</text>
    </g>
  </svg>
</div>
<!-- SECTION 3: 蓝图纸四大字段 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 蓝图纸</div>
  <h2>StorageClass = 存储的蓝图纸 📐</h2>
  <p class="sub">定义：用谁家的材料、谁来施工、用完怎么处理</p>
  <div class="grid2">
    <div class="card">
      <div style="font-size:38px">👷</div>
      <b style="font-size:19px;color:#ffd54a">provisioner 施工队</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">决定用哪种存储：AWS EBS 云盘 / NFS / Ceph…<br>都走 <span class="ok">CSI 标准接口</span> = 存储界的 USB，插上就能用</p>
    </div>
    <div class="card">
      <div style="font-size:38px">🗑️</div>
      <b style="font-size:19px;color:#ffd54a">reclaimPolicy 退房政策</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px"><span class="bad">Delete</span>：退房就拆房（测试环境）<br><span class="ok">Retain</span>：退房留房留数据（生产必选）</p>
    </div>
    <div class="card">
      <div style="font-size:38px">⏳</div>
      <b style="font-size:19px;color:#ffd54a">bindingMode 什么时候建房</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px"><span class="em">Immediate</span>：下单立刻建<br><span class="ok">WaitForFirstConsumer</span>：等客人到了再建</p>
    </div>
    <div class="card">
      <div style="font-size:38px">📈</div>
      <b style="font-size:19px;color:#ffd54a">allowVolumeExpansion 允许扩容</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">设 true 后 PVC 可以追加面积<br>还是那句话：<span class="em">只能扩，不能缩</span></p>
    </div>
  </div>
</div>
<!-- SECTION 4: WaitForFirstConsumer -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">03 · 最容易踩的坑</div>
  <h2>为什么要等客人到了再建房？🏨</h2>
  <p class="sub">云盘不能跨机房搬家 —— 建错楼就白建</p>
  <svg viewBox="0 0 900 340">
    <text x="450" y="35" text-anchor="middle" fill="#ff6b6b" font-size="19" font-weight="bold">❌ Immediate：急着建，建错机房</text>
    <rect x="60" y="60" width="340" height="110" rx="14" fill="#3a1e1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="230" y="95" text-anchor="middle" fill="#e8ecf3" font-size="16">机房 A：先建好了云盘 📦</text>
    <text x="230" y="135" text-anchor="middle" fill="#ff6b6b" font-size="16">结果 Pod 被调度到了机房 B</text>
    <rect x="500" y="60" width="340" height="110" rx="14" fill="#3a1e1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="670" y="95" text-anchor="middle" fill="#e8ecf3" font-size="16">机房 B：Pod 到了 📦</text>
    <text x="670" y="135" text-anchor="middle" fill="#ff6b6b" font-size="16">云盘在隔壁，挂不上 ❌</text>
    <text x="450" y="215" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">✅ WaitForFirstConsumer：人到位再建</text>
    <rect x="60" y="235" width="780" height="80" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="450" y="268" text-anchor="middle" fill="#e8ecf3" font-size="16">PVC 先不绑 → Pod 落到机房 B → 云盘直接建在机房 B</text>
    <text x="450" y="298" text-anchor="middle" fill="#5dd97c" font-size="16">同机房 = 挂载成功 ✅（这叫拓扑感知）</text>
  </svg>
  <p class="footer-note">多 AZ 云环境（AWS/GCP/Azure）<span class="em">必须用 WaitForFirstConsumer</span>；NFS 这类网络存储在哪都能挂，用 Immediate 没问题</p>
</div>
<!-- SECTION 5: 实战效果 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">04 · 见证奇迹</div>
  <h2>写一个 PVC，PV 凭空出现 ✨</h2>
  <p class="sub">NFS 动态供给：配置一次 StorageClass，之后全自动</p>
  <svg viewBox="0 0 900 200">
    <rect x="60" y="30" width="360" height="130" rx="16" fill="#1a2334"/>
    <text x="240" y="68" text-anchor="middle" font-size="20">📝 kubectl apply PVC</text>
    <text x="240" y="105" text-anchor="middle" fill="#9fb0c9" font-size="16">只写了：nfs-csi · 5Gi · RWX</text>
    <text x="240" y="140" text-anchor="middle" fill="#9fb0c9" font-size="16">（没有建任何 PV！）</text>
    <text x="450" y="105" text-anchor="middle" fill="#5f7392" font-size="40">➜</text>
    <rect x="490" y="30" width="360" height="130" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="670" y="68" text-anchor="middle" font-size="20" fill="#5dd97c" font-weight="bold">✅ STATUS: Bound</text>
    <text x="670" y="105" text-anchor="middle" fill="#e8ecf3" font-size="16">PV：pvc-3a4b5c6d（自动生成）</text>
    <text x="670" y="140" text-anchor="middle" fill="#e8ecf3" font-size="16">NFS 上目录也自动建好了</text>
  </svg>
  <p class="footer-note">PVC 名字以 <span class="em">pvc-</span> 开头的 PV，就是动态供给的"出生证明" 🎂</p>
</div>
<!-- SECTION 6: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 一句话</div>
  <h2>总结：存储管理进入自动化 🤖</h2>
  <p class="sub">配置一次，终身自动</p>
  <div class="card" style="text-align:center">
    <p style="font-size:23px; line-height:1.6">
      StorageClass = <span class="em">蓝图纸</span> ｜ PVC 触发自动建房 ｜ CSI = <span class="ok">存储界 USB</span>
    </p>
    <p class="footer-note" style="margin-top:14px">生产 checklist：重要数据 Retain · 多 AZ 用 WaitForFirstConsumer · 想扩容就开 allowVolumeExpansion</p>
  </div>
  <div class="cmd">下集预告：工具都齐了，实战走起 —— 用 PV/PVC + StorageClass 从 0 到 1 搭持久化 MySQL 🗄️</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 20 篇</div>
  <h1>Pod 的身份证<br>与 Token 机制</h1>
  <p class="sub">机器人也要实名制：<br>Token 怎么发、怎么换、什么时候不给发</p>
  <svg viewBox="0 0 900 320">
    <!-- human vs pod -->
    <rect x="60" y="60" width="360" height="200" rx="20" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="240" y="115" text-anchor="middle" font-size="36">🧑‍💻</text>
    <text x="240" y="155" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">人 → 用证书认证</text>
    <text x="240" y="190" text-anchor="middle" fill="#9fb0c9" font-size="16">kubeconfig 里的证件</text>
    <rect x="480" y="60" width="360" height="200" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="660" y="115" text-anchor="middle" font-size="36">🤖</text>
    <text x="660" y="155" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">Pod → 用 SA 认证</text>
    <text x="660" y="190" text-anchor="middle" fill="#9fb0c9" font-size="16">ServiceAccount 身份证</text>
    <text x="450" y="170" text-anchor="middle" fill="#5f7392" font-size="40">vs</text>
    <text x="450" y="290" text-anchor="middle" fill="#e8ecf3" font-size="18">新生儿出生自动上户口 → 每个 namespace 自带一个 <span class="em">default</span> 账户</text>
  </svg>
</div>
<!-- SECTION 2: 三件套 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 卡包里有什么</div>
  <h2>Pod 一出生就带的证件包 🎒</h2>
  <p class="sub">自动挂载到固定目录，三个文件缺一不可</p>
  <svg viewBox="0 0 900 280">
    <!-- folder -->
    <rect x="200" y="40" width="500" height="200" rx="18" fill="#1a2334" stroke="#5f7392" stroke-width="2"/>
    <text x="450" y="72" text-anchor="middle" fill="#9fb0c9" font-size="14">/var/run/secrets/kubernetes.io/serviceaccount/</text>
    <g>
      <rect x="240" y="95" width="130" height="110" rx="12" fill="#233248" stroke="#2f6fed" stroke-width="2"/>
      <text x="305" y="135" text-anchor="middle" font-size="26">🛡️</text>
      <text x="305" y="165" text-anchor="middle" fill="#2f6fed" font-size="17" font-weight="bold">ca.crt</text>
      <text x="305" y="190" text-anchor="middle" fill="#9fb0c9" font-size="13">验对方身份</text>
      <rect x="385" y="95" width="130" height="110" rx="12" fill="#233248" stroke="#ffd54a" stroke-width="2"/>
      <text x="450" y="135" text-anchor="middle" font-size="26">🏠</text>
      <text x="450" y="165" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">namespace</text>
      <text x="450" y="190" text-anchor="middle" fill="#9fb0c9" font-size="13">我在哪个部门</text>
      <rect x="530" y="95" width="130" height="110" rx="12" fill="#233248" stroke="#5dd97c" stroke-width="3"/>
      <text x="595" y="135" text-anchor="middle" font-size="26">🎫</text>
      <text x="595" y="165" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">token</text>
      <text x="595" y="190" text-anchor="middle" fill="#9fb0c9" font-size="13">临时通行证</text>
    </g>
  </svg>
  <p class="footer-note">类比：<span class="em">SA = 身份证</span>（长期），<span class="ok">Token = 临时通行证</span>（有保质期）—— 每次请求都带上它</p>
</div>
<!-- SECTION 3: Token 演变 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 通行证升级</div>
  <h2>从"永久磁卡"到"限时手环" ⌚</h2>
  <p class="sub">1.24 版本前后，Token 机制大换血</p>
  <div class="grid2">
    <div class="card" style="text-align:center; border:2px solid #ff6b6b">
      <svg viewBox="0 0 380 180">
        <text x="190" y="40" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">旧版 · 1.24 之前</text>
        <rect x="115" y="60" width="150" height="70" rx="12" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
        <text x="190" y="95" text-anchor="middle" font-size="26">💳</text>
        <text x="190" y="120" text-anchor="middle" fill="#e8ecf3" font-size="14">永久磁卡</text>
        <text x="190" y="160" text-anchor="middle" fill="#ff6b6b" font-size="15">不过期 · 泄露终身有效 😱</text>
      </svg>
    </div>
    <div class="card" style="text-align:center; border:2px solid #5dd97c">
      <svg viewBox="0 0 380 180">
        <text x="190" y="40" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">新版 · 1.24+</text>
        <rect x="115" y="60" width="150" height="70" rx="12" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
        <text x="190" y="95" text-anchor="middle" font-size="26">⌚</text>
        <text x="190" y="120" text-anchor="middle" fill="#e8ecf3" font-size="14">限时手环</text>
        <text x="190" y="160" text-anchor="middle" fill="#5dd97c" font-size="15">1 小时过期 · 自动续新 ✅</text>
      </svg>
    </div>
  </div>
  <div class="grid3" style="margin-top:10px">
    <div class="pill"><b>aud</b>谁在用（受众）</div>
    <div class="pill"><b>exp</b>何时过期 ⏰</div>
    <div class="pill"><b>jti</b>唯一编号</div>
  </div>
  <p class="footer-note">Kubelet 在过期前自动换新手环 —— 应用<span class="em">每次都重新读文件</span>，千万别缓存 Token</p>
</div>
<!-- SECTION 4: 独立 vs 共享 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 发卡策略</div>
  <h2>一人一卡，还是全组共用？ 🪪</h2>
  <p class="sub">生产环境 vs 开发环境，答案不一样</p>
  <svg viewBox="0 0 900 320">
    <!-- independent -->
    <rect x="40" y="30" width="400" height="250" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="240" y="70" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">✅ 独立 SA（生产推荐）</text>
    <g>
      <rect x="80" y="100" width="80" height="90" rx="10" fill="#1e3d2c" stroke="#5dd97c"/>
      <rect x="200" y="100" width="80" height="90" rx="10" fill="#1e3d2c" stroke="#5dd97c"/>
      <rect x="320" y="100" width="80" height="90" rx="10" fill="#1e3d2c" stroke="#5dd97c"/>
      <text x="120" y="140" text-anchor="middle" font-size="22">🌐</text>
      <text x="240" y="140" text-anchor="middle" font-size="22">⚙️</text>
      <text x="360" y="140" text-anchor="middle" font-size="22">🤖</text>
      <text x="120" y="172" text-anchor="middle" fill="#5dd97c" font-size="13">frontend-sa</text>
      <text x="240" y="172" text-anchor="middle" fill="#5dd97c" font-size="13">backend-sa</text>
      <text x="360" y="172" text-anchor="middle" fill="#5dd97c" font-size="13">worker-sa</text>
    </g>
    <text x="240" y="225" text-anchor="middle" fill="#9fb0c9" font-size="15">权限最小 · 审计清楚 · 各自换卡</text>
    <text x="240" y="258" text-anchor="middle" fill="#5dd97c" font-size="15">一张卡丢了不连坐</text>
    <!-- shared -->
    <rect x="460" y="30" width="400" height="250" rx="18" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="660" y="70" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">⚠️ 共享 SA（仅开发用）</text>
    <g>
      <rect x="500" y="100" width="80" height="90" rx="10" fill="#3a1e1e" stroke="#ff6b6b"/>
      <rect x="620" y="100" width="80" height="90" rx="10" fill="#3a1e1e" stroke="#ff6b6b"/>
      <rect x="740" y="100" width="80" height="90" rx="10" fill="#3a1e1e" stroke="#ff6b6b"/>
      <text x="540" y="140" text-anchor="middle" font-size="22">🌐</text>
      <text x="660" y="140" text-anchor="middle" font-size="22">⚙️</text>
      <text x="780" y="140" text-anchor="middle" font-size="22">🤖</text>
      <text x="660" y="215" text-anchor="middle" fill="#ff6b6b" font-size="14">同一张 shared-sa</text>
    </g>
    <text x="660" y="245" text-anchor="middle" fill="#9fb0c9" font-size="15">省事，但查不了账</text>
    <text x="660" y="268" text-anchor="middle" fill="#ff6b6b" font-size="15">一张卡丢了全员遭殃</text>
  </svg>
  <p class="footer-note">别怕 SA 多 —— 它是轻量级资源，创建成本几乎为零</p>
</div>
<!-- SECTION 5: 不需要就别发 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 最小授权</div>
  <h2>用不到 API？别把通行证发进去 🚫</h2>
  <p class="sub">纯网页应用拿 Token 只是给攻击者送装备</p>
  <svg viewBox="0 0 900 250">
    <!-- with token -->
    <rect x="60" y="40" width="360" height="160" rx="16" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="240" y="85" text-anchor="middle" fill="#ff6b6b" font-size="20" font-weight="bold">❌ 默认挂 Token</text>
    <text x="240" y="120" text-anchor="middle" fill="#e8ecf3" font-size="16">Pod 被攻破 → 攻击者捡到通行证</text>
    <text x="240" y="150" text-anchor="middle" fill="#e8ecf3" font-size="16">拿着 Token 在集群里到处刺探</text>
    <text x="240" y="182" text-anchor="middle" fill="#ff6b6b" font-size="15">白白多一个安全隐患</text>
    <!-- arrow -->
    <text x="450" y="130" text-anchor="middle" fill="#5f7392" font-size="44">➜</text>
    <!-- without -->
    <rect x="490" y="40" width="360" height="160" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="670" y="85" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">✅ 关掉自动挂载</text>
    <text x="670" y="120" text-anchor="middle" fill="#e8ecf3" font-size="16">automountServiceAccountToken: false</text>
    <text x="670" y="150" text-anchor="middle" fill="#e8ecf3" font-size="16">卡包直接不发了，干净</text>
    <text x="670" y="182" text-anchor="middle" fill="#5dd97c" font-size="15">CIS 安全基线的推荐项</text>
  </svg>
  <p class="footer-note">两级开关：SA 级别（管一户口本）+ Pod 级别（管一个 Pod，优先级更高）</p>
</div>
<!-- SECTION 6: 坑 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 踩坑指南</div>
  <h2>身份证的四个坑 🕳️</h2>
  <p class="sub">都是运行半年后突然爆出来的那种</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:38px">😴</div>
      <b style="font-size:18px;color:#ff6b6b">忘了指定 SA</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">默默用了 default<br>权限不够或不明</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">💾</div>
      <b style="font-size:18px;color:#ff6b6b">缓存了 Token</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">启动读一次存内存<br>1 小时后集体 401<br><span class="em">每次请求重新读文件</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">🚧</div>
      <b style="font-size:18px;color:#ff6b6b">跨部门引用</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">SA 只在自家 namespace 有效<br>跨区引用直接报错</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">💀</div>
      <b style="font-size:18px;color:#ff6b6b">先删 SA 后换 Pod</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">Pod 照常跑但悄悄失败<br><span class="em">正确顺序：先切新 SA → 重启 → 最后删旧的</span></p>
    </div>
  </div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>机器人实名制守则 📏</h2>
  <p class="sub">四条铁律记牢</p>
  <div class="grid3">
    <div class="pill"><b>SA = 身份证</b>Token = 限时通行证</div>
    <div class="pill"><b>一人一卡</b>生产环境独立 SA</div>
    <div class="pill"><b>不用就关</b>别白发通行证</div>
  </div>
  <div class="card" style="margin-top:24px; text-align:center">
    <p style="font-size:23px; line-height:1.6">不缓存 Token、不跨部门引用<br>
    换卡先切流量，最后再销户 🎯</p>
  </div>
  <div class="cmd">下集预告：NetworkPolicy 网络策略 —— 默认全通的集群，怎么给流量装门禁？🌐</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 12 篇</div>
  <h1>配方写在手册里，<br>营业时间写在卡片上</h1>
  <p class="sub">连锁奶茶店的经营智慧，<br>就是 K8s 的 ConfigMap & Secret。</p>
  <svg viewBox="0 0 900 320">
    <rect x="20" y="40" width="380" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="210" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">❌ 硬编码</text>
    <text x="210" y="128" text-anchor="middle" fill="#e8ecf3" font-size="18">营业时间印死在手册里</text>
    <text x="210" y="166" text-anchor="middle" fill="#e8ecf3" font-size="18">想改时间？重新印刷 100 本</text>
    <text x="210" y="204" text-anchor="middle" fill="#e8ecf3" font-size="18">改代码 → 重新构建 → 重新发布</text>
    <text x="210" y="250" text-anchor="middle" fill="#ff6b6b" font-size="20" font-weight="bold">改一个数字 = 大动干戈</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <rect x="500" y="40" width="380" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="690" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ 配置卡片</text>
    <text x="690" y="128" text-anchor="middle" fill="#e8ecf3" font-size="18">手册只写流程（代码）</text>
    <text x="690" y="166" text-anchor="middle" fill="#e8ecf3" font-size="18">参数单独写在卡片上（配置）</text>
    <text x="690" y="204" text-anchor="middle" fill="#e8ecf3" font-size="18">要改？换张卡片就行</text>
    <text x="690" y="250" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">代码不动，配置随换</text>
  </svg>
</div>
<!-- SECTION 2: 双剑客分工 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 双剑客</div>
  <h2>公开卡片 vs 保险柜 🔐</h2>
  <p class="sub">同一个镜像跑遍三个环境，换卡片就行</p>
  <svg viewBox="0 0 900 340">
    <rect x="30" y="30" width="400" height="280" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="230" y="75" text-anchor="middle" fill="#5dd97c" font-size="24" font-weight="bold">ConfigMap 🗒️</text>
    <text x="230" y="105" text-anchor="middle" fill="#9fb0c9" font-size="16">贴在墙上的公开卡片</text>
    <g font-size="17" fill="#e8ecf3">
      <text x="80" y="155">📍 营业时间 / 日志等级</text>
      <text x="80" y="190">📍 数据库地址 / 端口</text>
      <text x="80" y="225">📍 最大连接数 / 开关项</text>
    </g>
    <text x="230" y="280" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">谁都可以看，丢了也不心疼</text>
    <rect x="470" y="30" width="400" height="280" rx="18" fill="#2b1a1e" stroke="#ffd54a" stroke-width="3"/>
    <text x="670" y="75" text-anchor="middle" fill="#ffd54a" font-size="24" font-weight="bold">Secret 🔑</text>
    <text x="670" y="105" text-anchor="middle" fill="#9fb0c9" font-size="16">锁进保险柜的卡片</text>
    <g font-size="17" fill="#e8ecf3">
      <text x="520" y="155">🔒 数据库密码</text>
      <text x="520" y="190">🔒 API 密钥</text>
      <text x="520" y="225">🔒 TLS 证书</text>
    </g>
    <text x="670" y="280" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">只有授权的人能碰，权限收紧</text>
  </svg>
  <p class="footer-note">设计原则：地址/端口放 ConfigMap，用户名/密码放 Secret</p>
</div>
<!-- SECTION 3: 四种注入方式 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">02 · 怎么注入</div>
  <h2>卡片递给员工的四种方式 📬</h2>
  <p class="sub">从"塞一张纸条"到"发一整本文件袋"</p>
  <svg viewBox="0 0 900 300">
    <g>
      <rect x="20" y="30" width="200" height="240" rx="16" fill="#1a2334"/>
      <text x="120" y="70" text-anchor="middle" font-size="28">✉️</text>
      <text x="120" y="108" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">env</text>
      <text x="120" y="140" text-anchor="middle" fill="#9fb0c9" font-size="14">塞一张小纸条</text>
      <text x="120" y="172" text-anchor="middle" fill="#9fb0c9" font-size="14">环境变量·单个值</text>
      <text x="120" y="215" text-anchor="middle" fill="#ff6b6b" font-size="14">不可热更新</text>
      <rect x="235" y="30" width="200" height="240" rx="16" fill="#1a2334"/>
      <text x="335" y="70" text-anchor="middle" font-size="28">📮</text>
      <text x="335" y="108" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">envFrom</text>
      <text x="335" y="140" text-anchor="middle" fill="#9fb0c9" font-size="14">一沓纸条全塞给你</text>
      <text x="335" y="172" text-anchor="middle" fill="#9fb0c9" font-size="14">批量注入所有 key</text>
      <text x="335" y="215" text-anchor="middle" fill="#ff6b6b" font-size="14">不可热更新</text>
      <rect x="450" y="30" width="200" height="240" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="550" y="70" text-anchor="middle" font-size="28">📁</text>
      <text x="550" y="108" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">Volume 挂载</text>
      <text x="550" y="140" text-anchor="middle" fill="#9fb0c9" font-size="14">发一个文件夹</text>
      <text x="550" y="172" text-anchor="middle" fill="#9fb0c9" font-size="14">每个 key 是一个文件</text>
      <text x="550" y="215" text-anchor="middle" fill="#5dd97c" font-size="15" font-weight="bold">✅ 唯一能热更新</text>
      <rect x="665" y="30" width="200" height="240" rx="16" fill="#1a2334"/>
      <text x="765" y="70" text-anchor="middle" font-size="28">🎯</text>
      <text x="765" y="108" text-anchor="middle" fill="#8b5cf6" font-size="18" font-weight="bold">SubPath</text>
      <text x="765" y="140" text-anchor="middle" fill="#9fb0c9" font-size="14">只换文件袋里一页</text>
      <text x="765" y="172" text-anchor="middle" fill="#9fb0c9" font-size="14">精确覆盖单个文件</text>
      <text x="765" y="215" text-anchor="middle" fill="#ff6b6b" font-size="14">不可热更新</text>
    </g>
    <text x="450" y="290" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">⚠️ Volume 挂载会覆盖目录原有内容 —— 只想换一个文件，用 SubPath</text>
  </svg>
</div>
<!-- SECTION 4: 热更新 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">03 · 热更新</div>
  <h2>只有 Volume 挂载能"改卡片不换人" 🔥</h2>
  <p class="sub">环境变量是出生时烙在身上的，改不了</p>
  <svg viewBox="0 0 900 240">
    <rect x="60" y="50" width="180" height="90" rx="14" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="150" y="90" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">ConfigMap 改了</text>
    <text x="150" y="120" text-anchor="middle" fill="#9fb0c9" font-size="14">卡片更新</text>
    <text x="270" y="95" text-anchor="middle" fill="#5f7392" font-size="30">→</text>
    <rect x="300" y="50" width="180" height="90" rx="14" fill="#1a2334"/>
    <text x="390" y="90" text-anchor="middle" fill="#e8ecf3" font-size="17">Kubelet 每 60~90 秒</text>
    <text x="390" y="120" text-anchor="middle" fill="#9fb0c9" font-size="14">巡逻同步一次</text>
    <text x="510" y="95" text-anchor="middle" fill="#5f7392" font-size="30">→</text>
    <rect x="540" y="50" width="180" height="90" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="630" y="90" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">容器内文件变化</text>
    <text x="630" y="120" text-anchor="middle" fill="#9fb0c9" font-size="14">不用重启 Pod</text>
    <text x="450" y="200" text-anchor="middle" fill="#8496b3" font-size="15">但应用要自己"注意到"变化：Nginx 要 reload，Go 程序要监听文件</text>
  </svg>
</div>
<!-- SECTION 5: Base64 骗局 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">04 · 最大的误会</div>
  <h2>Base64 ≠ 加密 🚨</h2>
  <p class="sub">它只是"换了个字体"，谁都能一眼读回来</p>
  <svg viewBox="0 0 900 300">
    <rect x="60" y="30" width="780" height="100" rx="16" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="450" y="70" text-anchor="middle" fill="#e8ecf3" font-size="17" font-family="monospace">UEBzc3cwcmQxMjM=  ──(base64 -d)──▶  P@ssw0rd123!</text>
    <text x="450" y="110" text-anchor="middle" fill="#ff6b6b" font-size="16" font-weight="bold">任何人一条命令就还原，0.1 秒</text>
    <g>
      <rect x="60" y="170" width="370" height="100" rx="16" fill="#2b1a1e"/>
      <text x="245" y="210" text-anchor="middle" fill="#ff6b6b" font-size="18" font-weight="bold">❌ 没开加密：etcd 存明文</text>
      <text x="245" y="245" text-anchor="middle" fill="#9fb0c9" font-size="15">拿到 etcd 权限 = 全部密码裸奔</text>
      <rect x="470" y="170" width="370" height="100" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="655" y="210" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">✅ 开了 Encryption at Rest</text>
      <text x="655" y="245" text-anchor="middle" fill="#9fb0c9" font-size="15">落盘前真加密（AES-256 / KMS）</text>
    </g>
    <text x="450" y="295" text-anchor="middle" fill="#ffd54a" font-size="16" font-weight="bold">生产环境必须开 Encryption at Rest + RBAC 只给 get 权限</text>
  </svg>
</div>
<!-- SECTION 6: 踩坑 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">05 · 避坑指南</div>
  <h2>四个经典大坑 🕳️</h2>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:38px">📦</div>
      <b style="font-size:18px;color:#ffd54a">超过 1MB</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">ConfigMap 上限 1MB<br>大文件拆分或用 PVC</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">🧊</div>
      <b style="font-size:18px;color:#ffd54a">改了没反应</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">env 不热更新<br>用 Volume 或 rollout restart</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">💥</div>
      <b style="font-size:18px;color:#ffd54a">目录被清空</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">Volume 挂载覆盖一切<br>只想换一个文件用 SubPath</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">📝</div>
      <b style="font-size:18px;color:#ffd54a">多一个换行符</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">手动 base64 忘了 -n<br>认证失败，直接用 stringData</p>
    </div>
  </div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">06 · 一图总结</div>
  <h2>配置和代码，永远分手 💔</h2>
  <div class="grid3">
    <div class="pill"><b>ConfigMap</b>公开配置：地址、开关、参数</div>
    <div class="pill"><b>Secret</b>敏感信息：密码、密钥、证书</div>
    <div class="pill"><b>热更新</b>只有 Volume 挂载支持</div>
  </div>
  <div class="card" style="margin-top:24px; text-align:center">
    <p style="font-size:24px; line-height:1.5">一句话总结：<br>
    手册只写<span class="ok">流程</span>（代码），参数写在<span class="em">卡片</span>上（配置）<br>换环境 = 换卡片，代码一行不动</p>
  </div>
  <div class="cmd">下集预告：Pod 的 IP 天天变，服务互相怎么找？外部流量怎么进？Service 登场 📮</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

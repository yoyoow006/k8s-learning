<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 35 篇</div>
  <h1>凌晨 3 点别叫醒我，<br>交给管家</h1>
  <p class="sub">Operator：把运维知识写进软件，<br>数据库的事 K8s 自动打理</p>
  <svg viewBox="0 0 900 320">
    <!-- manual -->
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">❌ 手动养数据库</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">15 个 YAML + 3 个脚本</text>
    <text x="225" y="158" text-anchor="middle" fill="#e8ecf3" font-size="18">主从配置 · 故障切换 · 备份</text>
    <text x="225" y="191" text-anchor="middle" fill="#e8ecf3" font-size="18">主节点凌晨挂了 ☎️</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">人肉值班 7×24 😱</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- operator -->
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ Operator 管家</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">你只说：我要 1 主 2 从</text>
    <text x="675" y="158" text-anchor="middle" fill="#e8ecf3" font-size="18">部署 · 选主 · 备份全自动</text>
    <text x="675" y="191" text-anchor="middle" fill="#e8ecf3" font-size="18">主挂了？管家秒切从库</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">睡到天亮 😴</text>
  </svg>
</div>
<!-- SECTION 2: Operator = CRD + Controller -->
<div class="section">
  <div class="tag">01 · 是什么</div>
  <h2>一张订单 + 一个管家 = Operator 🤵</h2>
  <p class="sub">CRD 负责「你要什么」，Controller 负责「怎么做」</p>
  <svg viewBox="0 0 900 300">
    <!-- CRD -->
    <rect x="60" y="70" width="280" height="170" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="200" y="115" text-anchor="middle" font-size="34">📄</text>
    <text x="200" y="155" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">CRD 订单表格</text>
    <text x="200" y="185" text-anchor="middle" fill="#9fb0c9" font-size="14">发明新资源类型</text>
    <text x="200" y="212" text-anchor="middle" fill="#9fb0c9" font-size="14">如 MySQLCluster</text>
    <!-- CR -->
    <rect x="390" y="70" width="170" height="170" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="475" y="115" text-anchor="middle" font-size="34">✍️</text>
    <text x="475" y="155" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">CR 订单</text>
    <text x="475" y="185" text-anchor="middle" fill="#9fb0c9" font-size="14">「1 主 2 从」</text>
    <text x="475" y="212" text-anchor="middle" fill="#9fb0c9" font-size="14">具体一张单</text>
    <!-- controller -->
    <rect x="610" y="70" width="240" height="170" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="730" y="115" text-anchor="middle" font-size="34">🤵</text>
    <text x="730" y="155" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">Controller 管家</text>
    <text x="730" y="185" text-anchor="middle" fill="#9fb0c9" font-size="14">看到订单就开工</text>
    <text x="730" y="212" text-anchor="middle" fill="#9fb0c9" font-size="14">7×24 常驻监听</text>
    <!-- arrows -->
    <path d="M 340 155 L 385 155" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 385 155 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 560 155 L 605 155" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 605 155 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="450" y="280" text-anchor="middle" fill="#9fb0c9" font-size="17">本质上：<span class="em">一位编码的运维工程师</span>，住在你集群里</text>
  </svg>
</div>
<!-- SECTION 3: 快递员 vs 管家 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 对比</div>
  <h2>Helm 是快递员，Operator 是管家 📦</h2>
  <p class="sub">都是把东西交给你，区别在走不走</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📦</div>
      <b style="font-size:20px;color:#2f6fed">Helm = 快递员</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:10px">一键把整套配置送到<br><span class="bad">送到就走，不回头看</span><br>数据库挂了？快递员不管<br>适合：一次性的静态部署</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🤵</div>
      <b style="font-size:20px;color:#5dd97c">Operator = 管家</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:10px">住在你家，全天盯着<br><span class="ok">坏了就修，缺了就补</span><br>备份、切换、升级全包<br>适合：有状态应用全生命周期</p>
    </div>
  </div>
  <p class="footer-note">StatefulSet 只会「按顺序造 Pod」，<span class="em">不会配主从、不会选主、不会定时备份</span> —— 这些正是管家的工作</p>
</div>
<!-- SECTION 4: 调谐循环 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 调谐循环</div>
  <h2>管家每天只做一件事：对齐期望 ⚙️</h2>
  <p class="sub">Reconciliation Loop：观察 → 对比 → 修复，无限循环</p>
  <svg viewBox="0 0 900 300">
    <!-- observe -->
    <rect x="80" y="90" width="200" height="120" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="180" y="135" text-anchor="middle" font-size="30">👀</text>
    <text x="180" y="172" text-anchor="middle" fill="#2f6fed" font-size="18" font-weight="bold">观察现状</text>
    <text x="180" y="196" text-anchor="middle" fill="#9fb0c9" font-size="13">实际有几个实例？</text>
    <!-- diff -->
    <rect x="350" y="90" width="200" height="120" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="135" text-anchor="middle" font-size="30">⚖️</text>
    <text x="450" y="172" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">对比差异</text>
    <text x="450" y="196" text-anchor="middle" fill="#9fb0c9" font-size="13">期望 3 个 vs 实际 2 个</text>
    <!-- fix -->
    <rect x="620" y="90" width="200" height="120" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="720" y="135" text-anchor="middle" font-size="30">🔧</text>
    <text x="720" y="172" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">执行修复</text>
    <text x="720" y="196" text-anchor="middle" fill="#9fb0c9" font-size="13">补 1 个，继续巡逻</text>
    <!-- arrows -->
    <path d="M 280 150 L 345 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 345 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 550 150 L 615 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 615 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 720 90 C 720 30 180 30 180 85" stroke="#8b5cf6" stroke-width="3" fill="none" stroke-dasharray="9 7"/>
    <path d="M 180 85 l -4 -13 l 12 3 z" fill="#8b5cf6"/>
    <text x="450" y="55" text-anchor="middle" fill="#8b5cf6" font-size="15" font-weight="bold">修完接着看，永不下班 🔁</text>
    <text x="450" y="262" text-anchor="middle" fill="#9fb0c9" font-size="17">关键特性 <span class="em">幂等</span>：跑 100 遍结果都一样，不会越修越乱</text>
  </svg>
</div>
<!-- SECTION 5: 第一个 CRD -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 定义新资源</div>
  <h2>给 K8s 发明一张新表格：WebApp 📄</h2>
  <p class="sub">CRD 是表结构，CR 是表里的一行数据</p>
  <div class="grid2">
    <div class="card">
      <b style="font-size:18px;color:#2f6fed">📋 CRD = 表结构</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:8px">声明字段和类型：<br>镜像、副本数、端口、域名<br><span class="em">注册后 kubectl 就认识它了</span></p>
    </div>
    <div class="card">
      <b style="font-size:18px;color:#ffd54a">✍️ CR = 一行数据</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:8px">my-site：nginx 镜像 × 3 副本<br>域名 my-site.example.com<br><span class="em">用户只管填单，别的不管</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:20px">spec:                    # 一张 WebApp 订单
  image: nginx:1.25
  replicas: 3
  host: my-site.example.com</div>
  <div class="cmd" style="margin-top:14px">kubectl get wa
# NAME      IMAGE       REPLICAS   READY   AGE
# my-site   nginx:1.25  3          0       5s
# READY=0 ← 管家还没上岗，单子没人接 ⏳</div>
</div>
<!-- SECTION 6: 编写 Controller -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 管家上岗</div>
  <h2>管家的工作日志：Reconcile 📝</h2>
  <p class="sub">Kubebuilder 搭好骨架，你只写核心的 Reconcile 方法</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div class="big-num">1</div>
      <b style="font-size:18px;color:#2f6fed">读订单</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">拿到 WebApp<br>看用户要什么</p>
    </div>
    <div class="card" style="text-align:center">
      <div class="big-num">2</div>
      <b style="font-size:18px;color:#ffd54a">备齐物料</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">确保 Deployment<br>Service / Ingress 就位</p>
    </div>
    <div class="card" style="text-align:center">
      <div class="big-num">3</div>
      <b style="font-size:18px;color:#5dd97c">汇报进度</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">更新 Status<br>没达标？30 秒后再来</p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px">kubebuilder create api --group webapp --kind WebApp
# 脚手架生成 CRD + 控制器骨架，填 Reconcile 就行 ✍️</div>
  <p class="footer-note">CR 删除时，管家建的资源<span class="em">自动跟着清理</span>（OwnerReference 父子关系）</p>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>一句话记住 Operator 🎯</h2>
  <p class="sub">订单写期望，管家来实现</p>
  <div class="card" style="text-align:center">
    <p style="font-size:24px; line-height:1.6">
    <span style="color:#2f6fed;font-weight:700">CRD</span> = 发明一张新表格 📄<br>
    <span style="color:#ffd54a;font-weight:700">CR</span> = 填一张订单 ✍️<br>
    <span style="color:#5dd97c;font-weight:700">Controller</span> = 全天候自动实现 🤵</p>
    <p class="footer-note" style="margin-top:16px">调谐循环三板斧：观察 👀 → 对比 ⚖️ → 修复 🔧，幂等不乱套</p>
  </div>
  <div class="grid2" style="margin-top:22px">
    <div class="card" style="text-align:center">
      <b style="color:#ffd54a;font-size:18px">⭐ Prometheus Operator</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">监控界的事实标准<br>自动发现服务、管配置</p>
    </div>
    <div class="card" style="text-align:center">
      <b style="color:#5dd97c;font-size:18px">🐬 MySQL Operator</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">选主、备份、升级全自动<br>从此主库挂了不用起床</p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px">下集预告：K8s 多集群管理 —— 一个集群不够用了怎么办 🌐</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 6 篇</div>
  <h1>K8s 大脑：<br>永不放弃的恒温器</h1>
  <p class="sub">不写一行命令，只讲一个道理：<br>你只说"我要什么"，剩下的它永远盯着</p>
  <svg viewBox="0 0 900 320">
    <!-- remote control -->
    <rect x="20" y="40" width="380" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="210" y="85" text-anchor="middle" fill="#ff6b6b" font-size="28" font-weight="bold">❌ 遥控器模式</text>
    <text x="210" y="125" text-anchor="middle" fill="#e8ecf3" font-size="19">按一下，动一下</text>
    <text x="210" y="160" text-anchor="middle" fill="#e8ecf3" font-size="19">你不按，就停</text>
    <text x="210" y="195" text-anchor="middle" fill="#e8ecf3" font-size="19">半夜挂了？没人知道</text>
    <text x="210" y="240" text-anchor="middle" fill="#ff6b6b" font-size="22" font-weight="bold">命令式：管过程</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- thermostat -->
    <rect x="500" y="40" width="380" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="690" y="85" text-anchor="middle" fill="#5dd97c" font-size="28" font-weight="bold">✅ 恒温器模式</text>
    <text x="690" y="125" text-anchor="middle" fill="#e8ecf3" font-size="19">设定 26 度，转身走人</text>
    <text x="690" y="160" text-anchor="middle" fill="#e8ecf3" font-size="19">热了制冷，冷了制热</text>
    <text x="690" y="195" text-anchor="middle" fill="#e8ecf3" font-size="19">7×24 盯着，永不松手</text>
    <text x="690" y="240" text-anchor="middle" fill="#5dd97c" font-size="22" font-weight="bold">声明式：只管结果</text>
  </svg>
</div>
<!-- SECTION 2: 点餐的艺术 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">01 · 点餐的艺术</div>
  <h2>命令式 = 教厨师做菜<br>声明式 = 直接点菜</h2>
  <p class="sub">两种点餐方式，决定了你的生活质量</p>
  <svg viewBox="0 0 900 320">
    <!-- imperative chef -->
    <rect x="30" y="30" width="400" height="260" rx="18" fill="#1a2334" stroke="#ff6b6b" stroke-width="2"/>
    <text x="230" y="70" text-anchor="middle" fill="#ff6b6b" font-size="22" font-weight="bold">命令式 🗣️</text>
    <g font-size="17" fill="#e8ecf3">
      <text x="60" y="115">"预热烤箱 200 度"</text>
      <text x="60" y="155">"取 300 克牛排"</text>
      <text x="60" y="195">"每面煎 2 分钟…"</text>
    </g>
    <text x="230" y="255" text-anchor="middle" fill="#9fb0c9" font-size="15">一步都不能错，错一步全重来</text>
    <!-- declarative -->
    <rect x="470" y="30" width="400" height="260" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="670" y="70" text-anchor="middle" fill="#5dd97c" font-size="22" font-weight="bold">声明式 🍽️</text>
    <text x="670" y="140" text-anchor="middle" fill="#e8ecf3" font-size="20" font-weight="bold">"一份五分熟黑椒牛排"</text>
    <text x="670" y="185" text-anchor="middle" fill="#9fb0c9" font-size="17">怎么做？厨师自己懂</text>
    <text x="670" y="255" text-anchor="middle" fill="#5dd97c" font-size="15">说一遍结果，永远有效</text>
  </svg>
  <p class="footer-note">K8s 就是那个厨师：你说 <span class="em">"我要 3 个副本"</span>，从 0 变 3、挂了补货，全部它搞定</p>
</div>
<!-- SECTION 3: 命令式的痛 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">02 · 脚本时代的痛</div>
  <h2>为什么"命令"不可靠？</h2>
  <p class="sub">分布式系统里，机器会挂、网络会断——只有"状态"靠得住</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:42px">📶</div>
      <b style="font-size:19px;color:#ff6b6b">脚本跑一半断网</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">重跑？从头来过<br><span class="bad">不幂等</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">❄️</div>
      <b style="font-size:19px;color:#ff6b6b">有人偷偷改配置</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">集群变成"雪花服务器"<br><span class="bad">状态漂移</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🌙</div>
      <b style="font-size:19px;color:#ff6b6b">凌晨三点崩了</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">没人跑脚本去恢复<br><span class="bad">无法自愈</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🔍</div>
      <b style="font-size:19px;color:#ff6b6b">出了事查无对证</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">谁改的？改了啥？<br><span class="bad">无法审计</span></p>
    </div>
  </div>
  <div class="card" style="text-align:center; margin-top:10px">
    <p style="font-size:22px">根源一句话：<br>命令式关注<span class="bad">过程</span>，声明式关注<span class="ok">结果</span></p>
  </div>
</div>
<!-- SECTION 4: 控制循环 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">03 · 恒温器怎么工作</div>
  <h2>控制循环：对比 → 行动 → 再对比</h2>
  <p class="sub">所有 K8s 控制器的核心，就这四步无限循环</p>
  <svg viewBox="0 0 900 400">
    <!-- circle flow -->
    <circle cx="450" cy="200" r="130" fill="none" stroke="#2f6fed" stroke-width="5" stroke-dasharray="14 10"/>
    <polygon points="450,58 434,86 466,86" fill="#2f6fed"/>
    <!-- 4 steps -->
    <g>
      <rect x="360" y="40" width="180" height="56" rx="14" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
      <text x="450" y="75" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">① 我要 3 个 🎯</text>
      <rect x="590" y="170" width="190" height="60" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
      <text x="685" y="197" text-anchor="middle" fill="#e8ecf3" font-size="18">② 看一眼实际</text>
      <text x="685" y="220" text-anchor="middle" fill="#9fb0c9" font-size="15">现在有几个？</text>
      <rect x="360" y="305" width="180" height="56" rx="14" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
      <text x="450" y="340" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">③ 差啥补啥 🔧</text>
      <rect x="120" y="170" width="190" height="60" rx="14" fill="#1a2334" stroke="#8496b3" stroke-width="2"/>
      <text x="215" y="197" text-anchor="middle" fill="#e8ecf3" font-size="18">④ 接着盯 👀</text>
      <text x="215" y="220" text-anchor="middle" fill="#9fb0c9" font-size="15">回到第②步</text>
    </g>
    <text x="450" y="205" text-anchor="middle" fill="#e8ecf3" font-size="24" font-weight="bold">Reconcile</text>
    <text x="450" y="232" text-anchor="middle" fill="#9fb0c9" font-size="15">协调循环</text>
  </svg>
  <div class="card" style="text-align:center">
    <p style="font-size:20px">期望状态 <span class="em">3 个</span> − 实际状态 <span class="em">2 个</span> = 差 1 个 → <span class="ok">立刻补 1 个</span></p>
    <p class="footer-note">空调：设定 26 度 − 室温 30 度 = 差 4 度 → 开制冷。一模一样。</p>
  </div>
</div>
<!-- SECTION 5: 自愈演示 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">04 · 见证自愈</div>
  <h2>半夜挂了一个？秒补</h2>
  <p class="sub">无人值守，控制循环自己发现、自己修</p>
  <svg viewBox="0 0 900 340">
    <!-- step 1: healthy -->
    <rect x="30" y="40" width="380" height="110" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="60" y="75" fill="#5dd97c" font-size="17" font-weight="bold">✅ 凌晨 2:58 一切正常</text>
    <g>
      <rect x="70" y="95" width="70" height="40" rx="8" fill="#1e3d2c" stroke="#5dd97c"/>
      <rect x="170" y="95" width="70" height="40" rx="8" fill="#1e3d2c" stroke="#5dd97c"/>
      <rect x="270" y="95" width="70" height="40" rx="8" fill="#1e3d2c" stroke="#5dd97c"/>
      <text x="105" y="121" text-anchor="middle" font-size="20">📦</text>
      <text x="205" y="121" text-anchor="middle" font-size="20">📦</text>
      <text x="305" y="121" text-anchor="middle" font-size="20">📦</text>
    </g>
    <!-- step 2: crash -->
    <rect x="490" y="40" width="380" height="110" rx="16" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="520" y="75" fill="#ff6b6b" font-size="17" font-weight="bold">💥 3:00 挂了一个</text>
    <g>
      <rect x="530" y="95" width="70" height="40" rx="8" fill="#1e3d2c" stroke="#5dd97c"/>
      <rect x="630" y="95" width="70" height="40" rx="8" fill="#3a1e1e" stroke="#ff6b6b"/>
      <rect x="730" y="95" width="70" height="40" rx="8" fill="#1e3d2c" stroke="#5dd97c"/>
      <text x="565" y="121" text-anchor="middle" font-size="20">📦</text>
      <text x="665" y="121" text-anchor="middle" font-size="20">💀</text>
      <text x="765" y="121" text-anchor="middle" font-size="20">📦</text>
    </g>
    <!-- loop label -->
    <text x="450" y="195" text-anchor="middle" fill="#2f6fed" font-size="34">🔄 控制循环发现：期望 3，实际 2</text>
    <!-- step 3: healed -->
    <rect x="230" y="220" width="440" height="100" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="450" y="255" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">✨ 3:01 自动补齐，回到 3 个</text>
    <g>
      <rect x="330" y="265" width="70" height="40" rx="8" fill="#1e3d2c" stroke="#5dd97c"/>
      <rect x="430" y="265" width="70" height="40" rx="8" fill="#1e3d2c" stroke="#5dd97c"/>
      <rect x="530" y="265" width="70" height="40" rx="8" fill="#1e3d2c" stroke="#5dd97c"/>
      <text x="365" y="291" text-anchor="middle" font-size="20">📦</text>
      <text x="465" y="291" text-anchor="middle" font-size="20">📦</text>
      <text x="565" y="291" text-anchor="middle" font-size="20">📦</text>
    </g>
  </svg>
  <p class="footer-note">关键：事件丢了也没关系。循环随时<span class="em">全量对账</span>，状态不一致就持续修 —— 这叫 Level-Triggered</p>
</div>
<!-- SECTION 6: CRD 与 Operator -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">05 · 招个领域专家</div>
  <h2>CRD + Controller = Operator</h2>
  <p class="sub">K8s 只认识 Pod？教它认识"MySQL"，它就能管 MySQL</p>
  <svg viewBox="0 0 900 320">
    <!-- CRD = job description -->
    <rect x="40" y="50" width="360" height="220" rx="18" fill="#1a2334" stroke="#8b5cf6" stroke-width="2"/>
    <text x="220" y="95" text-anchor="middle" fill="#c4a6ff" font-size="22" font-weight="bold">CRD = 岗位说明书 📋</text>
    <g font-size="17" fill="#e8ecf3">
      <text x="220" y="145" text-anchor="middle">"数据库长这样：</text>
      <text x="220" y="180" text-anchor="middle">引擎、版本、副本数"</text>
    </g>
    <text x="220" y="240" text-anchor="middle" fill="#9fb0c9" font-size="15">只定义"什么"，不管"怎么做"</text>
    <!-- plus -->
    <text x="450" y="170" text-anchor="middle" fill="#5f7392" font-size="50">➕</text>
    <!-- Controller = expert -->
    <rect x="500" y="50" width="360" height="220" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="680" y="95" text-anchor="middle" fill="#5dd97c" font-size="22" font-weight="bold">Controller = 专家 🧑‍⚕️</text>
    <g font-size="17" fill="#e8ecf3">
      <text x="680" y="145" text-anchor="middle">懂主从复制、备份、扩容</text>
      <text x="680" y="180" text-anchor="middle">盯着说明书，自动干活</text>
    </g>
    <text x="680" y="240" text-anchor="middle" fill="#9fb0c9" font-size="15">把运维知识编码进去</text>
  </svg>
  <div class="grid3" style="margin-top:10px">
    <div class="pill"><b>MySQL Operator</b>自动搭主从 🔧</div>
    <div class="pill"><b>Kafka Operator</b>自动分区平衡 📬</div>
    <div class="pill"><b>Prometheus Op.</b>自动管采集 📊</div>
  </div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">06 · 一图记住</div>
  <h2>声明式 + 控制循环 = K8s 的灵魂</h2>
  <p class="sub">传统运维 vs K8s，就差这一步思维转换</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">📜</div>
      <b style="font-size:19px;color:#ff6b6b">传统运维</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">写脚本启动<br>挂了等告警手动救<br>知识在人脑子里</p>
    </div>
    <div class="card" style="text-align:center; border:2px solid #5dd97c">
      <div style="font-size:40px">☸️</div>
      <b style="font-size:19px;color:#5dd97c">K8s 声明式</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">写 YAML 声明期望<br>挂了循环自动修<br>知识编码进 Operator</p>
    </div>
  </div>
  <div class="card" style="text-align:center; margin-top:10px">
    <p style="font-size:22px; line-height:1.6">你负责<span class="em">说出期望</span>，<br>K8s 负责<span class="ok">永远兑现</span> 🎯</p>
  </div>
  <div class="cmd" style="margin-top:22px">下集预告：K8s 怎么给 Pod "分宿舍"——调度器的过滤与打分 🏨</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

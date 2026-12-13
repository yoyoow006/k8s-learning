<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 34 篇</div>
  <h1>大促不崩？<br>Istio 保命五招</h1>
  <p class="sub">流量拆分 · 熔断限流 · 故障注入<br>五重挑战，零行代码</p>
  <svg viewBox="0 0 900 320">
    <!-- challenges -->
    <rect x="30" y="40" width="840" height="240" rx="20" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="450" y="85" text-anchor="middle" fill="#e8ecf3" font-size="23" font-weight="bold">🔥 618 大促，五个要命的瞬间</text>
    <text x="165" y="140" text-anchor="middle" fill="#ff6b6b" font-size="17">💳 银行接口抽风</text>
    <text x="385" y="140" text-anchor="middle" fill="#ff6b6b" font-size="17">🛒 推荐服务挂了</text>
    <text x="600" y="140" text-anchor="middle" fill="#ff6b6b" font-size="17">⚡ QPS 涨 10 倍</text>
    <text x="790" y="140" text-anchor="middle" fill="#ff6b6b" font-size="17">🧪 新版想试水</text>
    <text x="300" y="200" text-anchor="middle" fill="#ff6b6b" font-size="17">🌪️ 要模拟网络故障做演练</text>
    <text x="620" y="200" text-anchor="middle" fill="#ff6b6b" font-size="17">📊 改代码？开发集体抗议</text>
    <text x="450" y="260" text-anchor="middle" fill="#5dd97c" font-size="22" font-weight="bold">✅ 全部用配置搞定，不用改一行代码</text>
  </svg>
</div>
<!-- SECTION 2: 权重路由 -->
<div class="section">
  <div class="tag">01 · 流量拆分</div>
  <h2>三个版本的菜单：80 / 15 / 5 🥧</h2>
  <p class="sub">稳定版主打，候选版试水，实验版尝鲜</p>
  <svg viewBox="0 0 900 280">
    <!-- bar -->
    <rect x="60" y="60" width="640" height="70" rx="12" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <rect x="60" y="60" width="512" height="70" rx="12" fill="#1d4a30"/>
    <text x="300" y="102" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">v1 稳定版 80%</text>
    <rect x="576" y="60" width="70" height="70" fill="#6b561d"/>
    <text x="611" y="102" text-anchor="middle" fill="#ffd54a" font-size="15" font-weight="bold">15%</text>
    <rect x="650" y="60" width="50" height="70" fill="#3a2350"/>
    <text x="675" y="102" text-anchor="middle" fill="#b79aff" font-size="13" font-weight="bold">5%</text>
    <text x="130" y="170" fill="#5dd97c" font-size="16">🍜 v1 稳定版 · 绝不出错</text>
    <text x="450" y="170" fill="#ffd54a" font-size="16">🥗 v2 候选版 · 慢慢加量</text>
    <text x="690" y="170" fill="#b79aff" font-size="16">🌶️ v3 实验版 · 极少数人</text>
    <rect x="60" y="205" width="740" height="50" rx="10" fill="#233248"/>
    <text x="430" y="237" text-anchor="middle" fill="#9fb0c9" font-size="17">VirtualService 按比例分单 · weight 加起来必须 = 100 ⚖️</text>
  </svg>
  <div class="cmd" style="margin-top:20px">route: v1→80 · v2→15 · v3→5    # 比例随时改，随时回滚</div>
</div>
<!-- SECTION 3: 按人分流 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 按人分流</div>
  <h2>VIP 走专属通道 🎫</h2>
  <p class="sub">不光按比例，还能按「你是谁」分单</p>
  <svg viewBox="0 0 900 300">
    <!-- entry -->
    <rect x="40" y="115" width="170" height="80" rx="14" fill="#1a2334" stroke="#e8ecf3" stroke-width="2"/>
    <text x="125" y="150" text-anchor="middle" font-size="24">🧑‍💻</text>
    <text x="125" y="180" text-anchor="middle" fill="#e8ecf3" font-size="15">请求进来</text>
    <!-- rules -->
    <rect x="280" y="30" width="300" height="70" rx="12" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="430" y="60" text-anchor="middle" fill="#ffd54a" font-size="16" font-weight="bold">内部测试员工？</text>
    <text x="430" y="86" text-anchor="middle" fill="#e8ecf3" font-size="14">→ 全部走 v2 新版本 🧪</text>
    <rect x="280" y="120" width="300" height="70" rx="12" fill="#1a2e3a" stroke="#2f6fed" stroke-width="2"/>
    <text x="430" y="150" text-anchor="middle" fill="#2f6fed" font-size="16" font-weight="bold">手机用户（iOS/Android）？</text>
    <text x="430" y="176" text-anchor="middle" fill="#e8ecf3" font-size="14">→ 全部走 v3 📱</text>
    <rect x="280" y="210" width="300" height="70" rx="12" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="430" y="240" text-anchor="middle" fill="#5dd97c" font-size="16" font-weight="bold">其他所有人</text>
    <text x="430" y="266" text-anchor="middle" fill="#e8ecf3" font-size="14">→ 稳定 v1 ✅</text>
    <!-- arrows -->
    <path d="M 210 155 L 275 80" stroke="#5f7392" stroke-width="2" stroke-dasharray="6 5"/>
    <path d="M 210 155 L 275 155" stroke="#5f7392" stroke-width="2" stroke-dasharray="6 5"/>
    <path d="M 210 155 L 275 235" stroke="#5f7392" stroke-width="2" stroke-dasharray="6 5"/>
    <text x="640" y="75" fill="#ffd54a" font-size="22" font-weight="bold">🥗 v2</text>
    <text x="640" y="165" fill="#2f6fed" font-size="22" font-weight="bold">📱 v3</text>
    <text x="640" y="255" fill="#5dd97c" font-size="22" font-weight="bold">🍜 v1</text>
  </svg>
  <p class="footer-note">规则自上而下匹配，<span class="em">最具体的放前面，兜底的放最后</span> —— 像门卫查证件，一张张对</p>
</div>
<!-- SECTION 4: 流量镜像 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 流量镜像</div>
  <h2>影分身：真实流量免费彩排 👥</h2>
  <p class="sub">把请求复制一份发给新版本，回复直接扔掉</p>
  <svg viewBox="0 0 900 300">
    <!-- user -->
    <rect x="40" y="110" width="180" height="90" rx="14" fill="#1a2334" stroke="#e8ecf3" stroke-width="2"/>
    <text x="130" y="148" text-anchor="middle" font-size="24">🧑‍🦱</text>
    <text x="130" y="182" text-anchor="middle" fill="#9fb0c9" font-size="14">真实用户</text>
    <!-- envoy -->
    <rect x="300" y="105" width="180" height="100" rx="14" fill="#2a1f3a" stroke="#8b5cf6" stroke-width="2"/>
    <text x="390" y="145" text-anchor="middle" font-size="26">💼</text>
    <text x="390" y="180" text-anchor="middle" fill="#8b5cf6" font-size="16" font-weight="bold">秘书 Envoy</text>
    <!-- v1 -->
    <rect x="600" y="40" width="260" height="90" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="730" y="78" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">🍜 v1 正常干活</text>
    <text x="730" y="108" text-anchor="middle" fill="#e8ecf3" font-size="15">响应原路返回用户 ✅</text>
    <!-- v3 -->
    <rect x="600" y="180" width="260" height="90" rx="14" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="730" y="218" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">🌶️ v3 收到复印件</text>
    <text x="730" y="248" text-anchor="middle" fill="#9fb0c9" font-size="15">响应直接丢弃 🗑️ 用户无感</text>
    <!-- arrows -->
    <path d="M 220 145 L 295 145" stroke="#5f7392" stroke-width="3"/>
    <path d="M 295 145 l -12 -7 l 0 14 z" fill="#5f7392"/>
    <path d="M 480 130 L 595 95" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 595 95 l -13 -4 l 4 13 z" fill="#5dd97c"/>
    <path d="M 480 175 L 595 215" stroke="#ffd54a" stroke-width="3" stroke-dasharray="8 6"/>
    <path d="M 595 215 l -13 4 l 4 -13 z" fill="#ffd54a"/>
    <text x="530" y="95" fill="#5dd97c" font-size="13" font-weight="bold">原件 →</text>
    <text x="530" y="210" fill="#ffd54a" font-size="13" font-weight="bold">复印件 →</text>
  </svg>
  <p class="footer-note">⚠️ v3 若会<span class="bad">写数据库</span>要小心 —— 复印件也会产生数据，先想好隔离方案</p>
</div>
<!-- SECTION 5: 熔断限流 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 熔断限流</div>
  <h2>坏摊子自动下架，进门先取号 🔢</h2>
  <p class="sub">三个保命机制，防止大促被挤塌</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🏪</div>
      <b style="font-size:18px;color:#2f6fed">连接池</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:8px">店里最多 50 人<br>满了就在门外等<br><span class="em">防止挤爆柜台</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">📉</div>
      <b style="font-size:18px;color:#ff6b6b">异常检测</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:8px">连吃 5 个差评<br>自动下架 30 秒<br><span class="em">屡犯加时：30s→60s→90s</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🎟️</div>
      <b style="font-size:18px;color:#5dd97c">全局限流</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:8px">结账每分钟发 100 个号<br>没抢到号返回 429<br><span class="em">保住核心业务</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px">consecutive5xxErrors: 5   # 连错 5 次 → 下架
baseEjectionTime: 30s     # 先关 30 秒禁闭
# 每个秘书独立计数，不是全楼总账</div>
</div>
<!-- SECTION 6: 故障注入 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 故障注入</div>
  <h2>消防演习：故意拉闸试抗压 🚒</h2>
  <p class="sub">只给测试流量放假故障，生产用户毫发无损</p>
  <svg viewBox="0 0 900 280">
    <!-- prod -->
    <rect x="40" y="40" width="390" height="200" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="235" y="85" text-anchor="middle" fill="#5dd97c" font-size="24" font-weight="bold">😊 真实用户</text>
    <text x="235" y="130" text-anchor="middle" fill="#e8ecf3" font-size="17">一切正常，秒回</text>
    <text x="235" y="170" text-anchor="middle" fill="#9fb0c9" font-size="15">不注入任何故障</text>
    <text x="235" y="215" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">完全无感知 ✅</text>
    <!-- test -->
    <rect x="470" y="40" width="390" height="200" rx="18" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="665" y="85" text-anchor="middle" fill="#ff6b6b" font-size="24" font-weight="bold">🧪 测试人员</text>
    <text x="665" y="130" text-anchor="middle" fill="#e8ecf3" font-size="17">请求被故意拖慢 5 秒 ⏳</text>
    <text x="665" y="170" text-anchor="middle" fill="#e8ecf3" font-size="17">30% 直接收到 500 💥</text>
    <text x="665" y="215" text-anchor="middle" fill="#ff6b6b" font-size="17" font-weight="bold">系统扛得住吗？演习开始</text>
    <text x="450" y="150" text-anchor="middle" fill="#5f7392" font-size="40">⚡</text>
  </svg>
  <p class="footer-note">执行顺序：<span class="em">先延迟，再报错</span>。搭配超时和重试，验证系统能不能自愈 —— 这就是混沌测试</p>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>一张表记住保命五招 🎯</h2>
  <p class="sub">VirtualService 管去哪，DestinationRule 管到了怎么选</p>
  <div class="card">
    <div class="grid2" style="gap:14px">
      <div class="pill" style="display:block"><b>🥧 流量拆分</b>VirtualService + weight</div>
      <div class="pill" style="display:block"><b>📉 熔断</b>DestinationRule 异常检测</div>
      <div class="pill" style="display:block"><b>🎟️ 限流</b>RateLimit Service 全局 QPS</div>
      <div class="pill" style="display:block"><b>🚒 故障注入</b>VirtualService fault 演练</div>
    </div>
    <p class="footer-note" style="margin-top:16px">层层设防 = 纵深防御：门口限流 → 店内连接池 → 坏摊子下架</p>
  </div>
  <div class="cmd">istioctl analyze -A   # 配置出问题？先问它，你最好的朋友 🩺</div>
  <div class="cmd" style="margin-top:14px">下集预告：Operator —— 让 K8s 自己管数据库的专业管家 🤵</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>

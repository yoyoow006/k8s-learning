<div class="eli5-esp32 eli5-e06">
<div class="wrap">
<h1>🤖🐦 桌面 AI 宠物</h1>
<div class="sub">用一块 ESP32-S3 开发板，造一只会听、会说、会卖萌的小宠物</div>
<!-- 1 它是什么 -->
<div class="section">
  <h2>① 它长什么样？</h2>
  <svg viewBox="0 0 760 340" width="100%">
    <!-- 屏幕 身体 -->
    <rect x="240" y="60" width="280" height="220" rx="28" fill="#2b3563" stroke="#4fc3f7" stroke-width="5"/>
    <!-- 屏幕 -->
    <rect x="270" y="90" width="220" height="130" rx="12" fill="#0b0e1c"/>
    <!-- 表情：眼睛 -->
    <circle cx="330" cy="150" r="22" fill="#7cf29c" class="pulse"/>
    <circle cx="430" cy="150" r="22" fill="#7cf29c" class="pulse"/>
    <path d="M355 190 q25 18 50 0" stroke="#7cf29c" stroke-width="6" fill="none" stroke-linecap="round"/>
    <!-- 底部按钮 -->
    <circle cx="360" cy="250" r="10" fill="#4fc3f7"/>
    <circle cx="400" cy="250" r="10" fill="#4fc3f7"/>
    <circle cx="440" cy="250" r="10" fill="#4fc3f7"/>
    <!-- 麦克风 -->
    <circle cx="180" cy="170" r="26" fill="#22294a" stroke="#ff6b8a" stroke-width="4"/>
    <text x="180" y="178" font-size="26" text-anchor="middle">🎤</text>
    <text x="180" y="230" font-size="16" text-anchor="middle" fill="#eef1ff">麦克风</text>
    <!-- 喇叭 -->
    <circle cx="580" cy="170" r="26" fill="#22294a" stroke="#ffd166" stroke-width="4"/>
    <text x="580" y="178" font-size="26" text-anchor="middle">🔊</text>
    <text x="580" y="230" font-size="16" text-anchor="middle" fill="#eef1ff">喇叭</text>
    <line x1="210" y1="170" x2="235" y2="170" stroke="#4fc3f7" stroke-width="4"/>
    <line x1="525" y1="170" x2="550" y2="170" stroke="#4fc3f7" stroke-width="4"/>
    <text x="380" y="315" font-size="18" text-anchor="middle" fill="#9aa3c7">一块屏幕 + 耳朵(麦克风) + 嘴(喇叭) + 心脏(ESP32-S3)</text>
  </svg>
</div>
<!-- 2 硬件清单 -->
<div class="section">
  <h2>② 要买哪些零件？（约 ¥100~150）</h2>
  <div class="flex">
    <div class="card"><div class="icon">🧠</div><div class="name">ESP32-S3 开发板</div><div class="desc">带 WiFi + 麦克风的大脑<br>¥50 左右</div></div>
    <div class="card"><div class="icon">🖥️</div><div class="name">1.9寸 LCD 屏</div><div class="desc">显示表情动画<br>¥25 左右</div></div>
    <div class="card"><div class="icon">🔊</div><div class="name">MAX98357 喇叭</div><div class="desc">让它发出声音<br>¥10 左右</div></div>
    <div class="card"><div class="icon">🎤</div><div class="name">INMP441 麦克风</div><div class="desc">听你说话<br>¥10 左右</div></div>
    <div class="card"><div class="icon">🔋</div><div class="name">电池 + 外壳</div><div class="desc">3D打印一个壳更像宠物<br>¥30 左右</div></div>
  </div>
</div>
<!-- 3 工作原理 -->
<div class="section">
  <h2>③ 它是怎么"思考"的？</h2>
  <svg viewBox="0 0 760 420" width="100%">
    <defs>
      <marker id="ah" markerWidth="10" markerHeight="10" refX="8" refY="4" orient="auto">
        <path d="M0,0 L8,4 L0,8" fill="#4fc3f7"/>
      </marker>
    </defs>
    <!-- step boxes -->
    <g>
      <rect x="20" y="30" width="150" height="90" rx="16" fill="#22294a"/>
      <text x="95" y="68" font-size="30" text-anchor="middle">🎤</text>
      <text x="95" y="100" font-size="16" text-anchor="middle" fill="#eef1ff">1. 你说话</text>
      <rect x="305" y="30" width="150" height="90" rx="16" fill="#22294a"/>
      <text x="380" y="68" font-size="30" text-anchor="middle">📡</text>
      <text x="380" y="100" font-size="16" text-anchor="middle" fill="#eef1ff">2. WiFi 发给云端AI</text>
      <rect x="590" y="30" width="150" height="90" rx="16" fill="#22294a"/>
      <text x="665" y="68" font-size="30" text-anchor="middle">🧠</text>
      <text x="665" y="100" font-size="16" text-anchor="middle" fill="#eef1ff">3. AI 听懂+想回复</text>
      <rect x="590" y="300" width="150" height="90" rx="16" fill="#22294a"/>
      <text x="665" y="338" font-size="30" text-anchor="middle">🔊</text>
      <text x="665" y="370" font-size="16" text-anchor="middle" fill="#eef1ff">4. 说给你听</text>
      <rect x="305" y="300" width="150" height="90" rx="16" fill="#22294a"/>
      <text x="380" y="338" font-size="30" text-anchor="middle">😳</text>
      <text x="380" y="370" font-size="16" text-anchor="middle" fill="#eef1ff">5. 屏幕做表情</text>
      <rect x="20" y="300" width="150" height="90" rx="16" fill="#22294a"/>
      <text x="95" y="338" font-size="30" text-anchor="middle">😴</text>
      <text x="95" y="370" font-size="16" text-anchor="middle" fill="#eef1ff">6. 回到待机</text>
    </g>
    <!-- arrows -->
    <line x1="175" y1="75" x2="295" y2="75" class="loop-arrow"/>
    <line x1="460" y1="75" x2="580" y2="75" class="loop-arrow"/>
    <line x1="665" y1="125" x2="665" y2="290" class="loop-arrow"/>
    <line x1="580" y1="345" x2="465" y2="345" class="loop-arrow"/>
    <line x1="295" y1="345" x2="180" y2="345" class="loop-arrow"/>
    <line x1="95" y1="290" x2="95" y2="130" class="loop-arrow"/>
    <text x="380" y="230" font-size="18" text-anchor="middle" fill="#9aa3c7">小脑(ESP32)管动作，大脑(云端AI)管对话 —— 分工合作</text>
  </svg>
</div>
<!-- 4 为什么选S3 -->
<div class="section">
  <h2>④ 为什么必须是 ESP32-<span style="color:#7cf29c">S3</span>？</h2>
  <svg viewBox="0 0 760 260" width="100%">
    <rect x="30" y="40" width="330" height="180" rx="18" fill="#3a2430" stroke="#ff6b8a" stroke-width="4"/>
    <text x="195" y="85" font-size="24" text-anchor="middle" fill="#ff6b8a">普通 ESP32</text>
    <text x="195" y="135" font-size="18" text-anchor="middle" fill="#eef1ff">❌ 没有语音加速指令</text>
    <text x="195" y="175" font-size="18" text-anchor="middle" fill="#eef1ff">❌ 识别慢、回声大</text>
    <rect x="400" y="40" width="330" height="180" rx="18" fill="#1e3328" stroke="#7cf29c" stroke-width="4"/>
    <text x="565" y="85" font-size="24" text-anchor="middle" fill="#7cf29c">ESP32-S3 ✅</text>
    <text x="565" y="135" font-size="18" text-anchor="middle" fill="#eef1ff">✅ 内置 AI 语音加速器</text>
    <text x="565" y="175" font-size="18" text-anchor="middle" fill="#eef1ff">✅ 回声消除，边说边听</text>
  </svg>
</div>
<!-- 5 制作路线 -->
<div class="section">
  <h2>⑤ 动手路线：一周搞定</h2>
  <svg viewBox="0 0 760 180" width="100%">
    <defs>
      <marker id="ah2" markerWidth="10" markerHeight="10" refX="8" refY="4" orient="auto">
        <path d="M0,0 L8,4 L0,8" fill="#ffd166"/>
      </marker>
    </defs>
    <g>
      <rect x="15" y="40" width="150" height="90" rx="14" fill="#22294a"/>
      <text x="90" y="80" font-size="26" text-anchor="middle">📦</text>
      <text x="90" y="112" font-size="14" text-anchor="middle" fill="#eef1ff">Day1 买板子点亮屏幕</text>
      <rect x="215" y="40" width="150" height="90" rx="14" fill="#22294a"/>
      <text x="290" y="80" font-size="26" text-anchor="middle">🤝</text>
      <text x="290" y="112" font-size="14" text-anchor="middle" fill="#eef1ff">Day2 接喇叭麦克风</text>
      <rect x="415" y="40" width="150" height="90" rx="14" fill="#22294a"/>
      <text x="490" y="80" font-size="26" text-anchor="middle">☁️</text>
      <text x="490" y="112" font-size="14" text-anchor="middle" fill="#eef1ff">Day3 连上大模型对话</text>
      <rect x="615" y="40" width="130" height="90" rx="14" fill="#22294a"/>
      <text x="680" y="80" font-size="26" text-anchor="middle">🎨</text>
      <text x="680" y="112" font-size="14" text-anchor="middle" fill="#eef1ff">Day4+ 加表情和外壳</text>
    </g>
    <line x1="170" y1="85" x2="208" y2="85" stroke="#ffd166" stroke-width="5" marker-end="url(#ah2)"/>
    <line x1="370" y1="85" x2="408" y2="85" stroke="#ffd166" stroke-width="5" marker-end="url(#ah2)"/>
    <line x1="570" y1="85" x2="608" y2="85" stroke="#ffd166" stroke-width="5" marker-end="url(#ah2)"/>
    <text x="380" y="168" font-size="17" text-anchor="middle" fill="#9aa3c7"> firmware 可直接用开源项目：xiaozhi-esp32（GitHub 上几千颗⭐）</text>
  </svg>
</div>
<div class="center" style="color:#9aa3c7;font-size:.95em;">
  一句话总结：<b style="color:#ffd166">ESP32-S3 是耳朵和手，云端大模型是大脑</b>，加一块屏幕就是宠物 🐣
</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多图解技术内容

</div>

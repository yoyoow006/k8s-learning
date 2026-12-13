---
title: 模块十·ESP32 与智能硬件
---

<div class="eli5-esp32 eli5-eidx">
<div class="wrap">
<header>
  <h1>🎮 ESP32 从入门到精通</h1>
  <p class="sub">一路打怪升级 ⚡ 最终造出一只<strong>能帮你指挥 AI 的桌面宠物</strong></p>
</header>
<!-- 什么是 ESP32 -->
<section class="stage">
  <h2>ESP32 是什么？</h2>
  <span class="tag">第 0 关 · 认识主角</span>
  <div class="grid">
    <div class="box"><div class="ico">🧠</div><div class="t">小电脑</div><div class="d">一块饼干大小的芯片<br>会思考、能跑程序</div></div>
    <div class="box"><div class="ico">📶</div><div class="t">自带 WiFi</div><div class="d">天生会联网<br>还能蓝牙对话</div></div>
    <div class="box"><div class="ico">✋</div><div class="t">能感觉</div><div class="d">接上传感器<br>能看、能听、能摸</div></div>
    <div class="box"><div class="ico">💪</div><div class="t">能动</div><div class="d">驱动屏幕、马达、灯<br>让东西动起来</div></div>
  </div>
  <p class="hint">一句话：便宜、超强、会联网的「电子积木大脑」</p>
</section>
<div class="arrow"><span>⬇️</span></div>
<!-- 学习路线 -->
<section class="stage">
  <h2>学习路线：五步登顶</h2>
  <span class="tag">第 1~5 关 · 闯关地图</span>
  <div class="steps">
    <div class="step s1"><span class="n">1</span>点亮<br>灯和屏幕</div>
    <div class="step s2"><span class="n">2</span>连 WiFi<br>上网传数据</div>
    <div class="step s3"><span class="n">3</span>接传感器<br>看懂世界</div>
    <div class="step s4"><span class="n">4</span>语音+屏幕<br>有脸有声音</div>
    <div class="step s5"><span class="n">5</span>AI 宠物<br>指挥电脑 🏆</div>
  </div>
</section>
<div class="arrow"><span>⬇️</span></div>
<!-- 终极项目：宠物指挥AI -->
<section class="stage">
  <h2>终极关卡：AI 桌面宠物 🏆</h2>
  <span class="tag">毕业作品 · 它会帮你控制电脑里的 AI</span>
  <p class="hint">宠物坐在电脑旁，你说一句话 → 它听懂 → 指挥电脑里的 AI Agent 干活 → 实时把进展演给你看</p>
  <!-- 循环图 -->
  <svg viewBox="0 0 900 340" width="900">
    <defs>
      <marker id="ah" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto">
        <path d="M0,0 L8,3 L0,6 Z" fill="#4fc3f7"/>
      </marker>
    </defs>
    <!-- 你 -->
    <g transform="translate(60,120)">
      <circle cx="35" cy="30" r="34" fill="#2e5c8a"/>
      <text x="35" y="42" text-anchor="middle" font-size="34">🧑</text>
      <text x="35" y="95" text-anchor="middle" font-size="18" fill="#e8eef7" font-weight="bold">你</text>
      <text x="35" y="118" text-anchor="middle" font-size="13" fill="#9fb3cc">说一句话</text>
    </g>
    <!-- 宠物ESP32 -->
    <g transform="translate(330,100)">
      <g class="pet">
        <rect x="10" y="10" rx="26" width="130" height="120" fill="#19b5a3"/>
        <circle cx="52" cy="55" r="12" fill="#0e1420"/>
        <circle cx="100" cy="55" r="12" fill="#0e1420"/>
        <circle cx="55" cy="58" r="4" fill="#fff"/>
        <circle cx="103" cy="58" r="4" fill="#fff"/>
        <path d="M55 92 Q75 110 95 92" stroke="#0e1420" stroke-width="6" fill="none" stroke-linecap="round"/>
        <rect x="42" y="112" rx="8" width="66" height="14" fill="#0e1420"/>
        <text x="75" y="123" text-anchor="middle" font-size="10" fill="#ffd54f" font-family="monospace">AI Working…</text>
      </g>
      <text x="75" y="160" text-anchor="middle" font-size="18" fill="#e8eef7" font-weight="bold">桌面宠物</text>
      <text x="75" y="183" text-anchor="middle" font-size="13" fill="#9fb3cc">ESP32 = 耳朵+嘴+脸</text>
    </g>
    <!-- 电脑AI -->
    <g transform="translate(660,110)">
      <rect x="0" y="0" rx="14" width="170" height="115" fill="#2a7ab0"/>
      <text x="85" y="45" text-anchor="middle" font-size="42">💻</text>
      <text x="85" y="85" text-anchor="middle" font-size="17" fill="#fff" font-weight="bold">AI Agent</text>
      <text x="85" y="108" text-anchor="middle" font-size="13" fill="#d7ecff">帮你干活的电脑助手</text>
      <text x="85" y="148" text-anchor="middle" font-size="18" fill="#e8eef7" font-weight="bold">电脑里的 AI</text>
    </g>
    <!-- 箭头1: 你->宠物 -->
    <line class="flowline" x1="140" y1="150" x2="320" y2="150" stroke="#4fc3f7" stroke-width="4" marker-end="url(#ah)"/>
    <text x="230" y="138" text-anchor="middle" font-size="14" fill="#7fd0ff">🎤 说话</text>
    <!-- 箭头2: 宠物->电脑 -->
    <line class="flowline" x1="480" y1="150" x2="648" y2="150" stroke="#4fc3f7" stroke-width="4" marker-end="url(#ah)"/>
    <text x="565" y="138" text-anchor="middle" font-size="14" fill="#7fd0ff">WiFi 下命令 📶</text>
    <!-- 箭头3: 电脑->宠物 回报 -->
    <path class="flowline" d="M745,235 L745,290 L400,290 L400,240" stroke="#ffd54f" stroke-width="4" fill="none" marker-end="url(#ah)"/>
    <text x="575" y="312" text-anchor="middle" font-size="14" fill="#ffd54f">实时汇报进展 📢 宠物的表情和文字跟着变</text>
  </svg>
</section>
<!-- 宠物的三种表情 -->
<section class="stage">
  <h2>宠物怎么「实时反馈」？</h2>
  <span class="tag">它会变脸</span>
  <div class="grid">
    <div class="box">
      <div class="ico">😀</div>
      <div class="t">收到任务</div>
      <div class="d">眼睛发光 + 摇耳朵<br>「收到！马上去办」</div>
    </div>
    <div class="box">
      <div class="ico">🤔</div>
      <div class="t">AI 干活中</div>
      <div class="d">屏幕滚动进度<br>「正在写代码 40%…」</div>
    </div>
    <div class="box">
      <div class="ico">🎉</div>
      <div class="t">任务完成</div>
      <div class="d">开心表情 + 提示音<br>「搞定！报告在这里」</div>
    </div>
  </div>
</section>
<div class="arrow"><span>⬇️</span></div>
<!-- 你将学到 -->
<section class="stage">
  <h2>一路学下来，你会点亮这些技能</h2>
  <span class="tag">通关奖励</span>
  <div class="grid">
    <div class="box"><div class="ico">⚡</div><div class="t">硬件入门</div><div class="d">接线、烧录、点灯</div></div>
    <div class="box"><div class="ico">🌐</div><div class="t">物联网</div><div class="d">WiFi、MQTT、和电脑通信</div></div>
    <div class="box"><div class="ico">🎤</div><div class="t">语音交互</div><div class="d">听懂人话、开口说话</div></div>
    <div class="box"><div class="ico">🖥️</div><div class="t">屏幕 UI</div><div class="d">给宠物画表情和进度条</div></div>
    <div class="box"><div class="ico">🤖</div><div class="t">AI Agent</div><div class="d">让 AI 听宠物指挥干活</div></div>
  </div>
</section>
<footer>ESP32 系列 · 从一块小板子，到你的 AI 桌面伙伴 🐾</footer>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多图解技术内容

</div>

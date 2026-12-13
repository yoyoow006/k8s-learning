<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 24 篇</div>
  <h1>车有仪表盘，生意呢？<br>给业务装表</h1>
  <p class="sub">Prometheus = 抄表员 + 烟雾报警器 🚨<br>指标自己报，超标它就响</p>
  <svg viewBox="0 0 900 320">
    <!-- left: k8s dashboard only -->
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">🚗 只有车自带的仪表盘</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">节点 CPU：看得见 ✅</text>
    <text x="225" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">Pod 重启：看得见 ✅</text>
    <text x="225" y="195" text-anchor="middle" fill="#ff6b6b" font-size="18">今天成交多少单？❌</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">车速表 ≠ 生意报表</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- right -->
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">📊 业务自己的仪表盘</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">订单量、在线人数：自己报</text>
    <text x="675" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">接口延迟 P99：Histogram</text>
    <text x="675" y="195" text-anchor="middle" fill="#e8ecf3" font-size="18">抄表员每 30 秒上门抄一次</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">超标自动拉警报 🚨</text>
  </svg>
</div>
<!-- SECTION 2: 暴露指标 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 让代码吐数字</div>
  <h2>一块小黑板，挂在 /metrics 📋</h2>
  <p class="sub">应用把数字写黑板上，谁来抄都行</p>
  <div class="cmd">http_requests_total{method="GET", status="200"} 1027
# 指标名{标签} 数值 —— 就这么简单</div>
  <div class="grid3" style="margin-top:22px">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🔢</div>
      <b style="font-size:19px;color:#ffd54a">Counter 只涨不跌</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">外卖累计接单数<br>错误累计次数<br><span class="em">看"速度"才有意义</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🌡️</div>
      <b style="font-size:19px;color:#2f6fed">Gauge 可涨可跌</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">体温计：现在的温度<br>在线人数、内存占用<br><span class="em">看"当下"的值</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📊</div>
      <b style="font-size:19px;color:#5dd97c">Histogram 分桶</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">延迟按快慢分桶<br>算出 P95 / P99<br><span class="em">"99% 的人等多久"</span></p>
    </div>
  </div>
  <p class="footer-note">Java 加个 <span class="em">Micrometer</span> 依赖、Python 装 <span class="em">prometheus-client</span>，几十个指标自动上黑板 —— 一行业务代码不用写</p>
</div>
<!-- SECTION 3: ServiceMonitor -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 定时抄表</div>
  <h2>ServiceMonitor：抄表员的门牌 🧑‍💼</h2>
  <p class="sub">告诉抄表员：去哪栋楼、敲哪个门、多久来一次</p>
  <svg viewBox="0 0 900 300">
    <!-- app -->
    <rect x="40" y="70" width="240" height="160" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="160" y="115" text-anchor="middle" font-size="30">📋</text>
    <text x="160" y="150" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">你的应用</text>
    <text x="160" y="178" text-anchor="middle" fill="#9fb0c9" font-size="14">门口挂着 /metrics 小黑板</text>
    <!-- prometheus -->
    <rect x="330" y="70" width="240" height="160" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="115" text-anchor="middle" font-size="30">🧑‍💼</text>
    <text x="450" y="150" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">Prometheus</text>
    <text x="450" y="178" text-anchor="middle" fill="#9fb0c9" font-size="14">抄表员 · 每 30 秒来抄</text>
    <!-- tsdb -->
    <rect x="620" y="70" width="240" height="160" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="740" y="115" text-anchor="middle" font-size="30">🗄️</text>
    <text x="740" y="150" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">时间序列仓库</text>
    <text x="740" y="178" text-anchor="middle" fill="#9fb0c9" font-size="14">每个数字 + 时间戳存档</text>
    <!-- arrows -->
    <path d="M 280 150 L 325 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 325 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 570 150 L 615 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 615 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="450" y="272" text-anchor="middle" fill="#9fb0c9" font-size="17">抄表员找不到你？大概率是这三个问题 ↓</text>
  </svg>
  <div class="grid3" style="margin-top:18px">
    <div class="pill"><b>门牌没对上</b>label 和 selector 不匹配</div>
    <div class="pill"><b>走错了门</b>端口号 / 端口名写错</div>
    <div class="pill"><b>门被锁了</b>NetworkPolicy 挡住了</div>
  </div>
</div>
<!-- SECTION 4: PromQL -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 问仓库要答案</div>
  <h2>PromQL：跟抄表记录聊天 🔍</h2>
  <p class="sub">数字存了一堆，怎么问出有用的话？</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">⚡</div>
      <b style="font-size:19px;color:#ffd54a">rate() = 看速度，别看总数</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">Counter 是"累计卖了 1027 单"<br>你关心的是"最近 5 分钟每秒几单"<br><span class="em">先 rate 再 sum，顺序别反</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🎯</div>
      <b style="font-size:19px;color:#ff6b6b">P99 = 99% 的人等多久</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">平均延迟会骗人<br>P99 才暴露"最惨的那 1%"<br><span class="em">histogram_quantile 算出来</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px">rate(http_requests_total[5m])          # 每秒涨多少
topk(10, rate(...))                    # 最能吃的 10 个
histogram_quantile(0.99, ...)          # 99% 的请求多快</div>
  <p class="footer-note">常用查询太慢？写进 <span class="em">Recording Rule</span> 预先算好，直接抄结果</p>
</div>
<!-- SECTION 5: 告警分级 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 烟雾报警器分级</div>
  <h2>不是所有烟都值得半夜打电话 🚨</h2>
  <p class="sub">报警器也分音量：P0 到 P3</p>
  <svg viewBox="0 0 900 300">
    <rect x="30" y="30" width="195" height="230" rx="14" fill="#3a1e1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="127" y="78" text-anchor="middle" font-size="28">🔥</text>
    <text x="127" y="112" text-anchor="middle" fill="#ff6b6b" font-size="19" font-weight="bold">P0 着火了</text>
    <text x="127" y="142" text-anchor="middle" fill="#e8ecf3" font-size="15">系统不可用</text>
    <text x="127" y="168" text-anchor="middle" fill="#9fb0c9" font-size="14">节点全挂</text>
    <text x="127" y="205" text-anchor="middle" fill="#ff6b6b" font-size="15" font-weight="bold">电话轰炸 24×7 ☎️</text>
    <rect x="250" y="30" width="195" height="230" rx="14" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="347" y="78" text-anchor="middle" font-size="28">💨</text>
    <text x="347" y="112" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">P1 浓烟滚滚</text>
    <text x="347" y="142" text-anchor="middle" fill="#e8ecf3" font-size="15">错误率 > 10%</text>
    <text x="347" y="168" text-anchor="middle" fill="#9fb0c9" font-size="14">P99 延迟 > 2s</text>
    <text x="347" y="205" text-anchor="middle" fill="#ffd54a" font-size="15">15 分钟内 @全员</text>
    <rect x="470" y="30" width="195" height="230" rx="14" fill="#1a2e3a" stroke="#2f6fed" stroke-width="2"/>
    <text x="567" y="78" text-anchor="middle" font-size="28">🌫️</text>
    <text x="567" y="112" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">P2 有点烟味</text>
    <text x="567" y="142" text-anchor="middle" fill="#e8ecf3" font-size="15">磁盘 > 85%</text>
    <text x="567" y="168" text-anchor="middle" fill="#9fb0c9" font-size="14">部分用户受影响</text>
    <text x="567" y="205" text-anchor="middle" fill="#2f6fed" font-size="15">1 小时内群消息</text>
    <rect x="690" y="30" width="180" height="230" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="780" y="78" text-anchor="middle" font-size="28">🍃</text>
    <text x="780" y="112" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">P3 邻居炒菜</text>
    <text x="780" y="142" text-anchor="middle" fill="#e8ecf3" font-size="15">磁盘 > 70%</text>
    <text x="780" y="168" text-anchor="middle" fill="#9fb0c9" font-size="14">需要关注</text>
    <text x="780" y="205" text-anchor="middle" fill="#5dd97c" font-size="15" font-weight="bold">4 小时内不@ ✅</text>
  </svg>
  <p class="footer-note">规则里写 <span class="em">for: 3m</span> = 烟持续 3 分钟才响 —— 报警器不能一炒菜就尖叫，防误报</p>
</div>
<!-- SECTION 6: 坑 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 踩坑指南</div>
  <h2>报警器装不好的三种翻车 🕳️</h2>
  <p class="sub">都是凌晨三点被短信轰炸换来的教训</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🗄️</div>
      <b style="font-size:18px;color:#ff6b6b">高基数标签</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">给每个顾客单独一个抽屉<br>10 万用户 = 10 万抽屉<br><span class="em">内存直接爆炸 💥</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">📱</div>
      <b style="font-size:18px;color:#ff6b6b">告警风暴</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">一个节点挂了<br>全楼报警器齐响 200 条<br><span class="em">要分组 + 抑制 🤝</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">⏱️</div>
      <b style="font-size:18px;color:#ff6b6b">抄得太勤</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">抄表员 1 秒来一次<br>店都被烦死了<br><span class="em">30-60 秒刚刚好 ✅</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:20px"># 怀疑抽屉太多？数一数谁家的抽屉最多：
topk(10, count by (__name__)({__name__=~".*"}))</div>
  <p class="footer-note">经验值：一个标签的不同取值超过 <span class="bad">100 种</span>就要警惕，用户 ID、trace ID 永远别做标签</p>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>一句话记住 Prometheus 🎯</h2>
  <p class="sub">自己写黑板，抄表员上门，烟大了报警</p>
  <div class="card" style="text-align:center">
    <p style="font-size:24px; line-height:1.6">
    <span style="color:#2f6fed;font-weight:700">/metrics</span> = 自己的小黑板 📋<br>
    <span style="color:#ffd54a;font-weight:700">ServiceMonitor</span> = 抄表员的门牌 🧑‍💼<br>
    <span style="color:#5dd97c;font-weight:700">PromQL</span> = 问仓库要答案 🔍<br>
    <span style="color:#ff6b6b;font-weight:700">Alert</span> = 分级烟雾报警器 🚨</p>
    <p class="footer-note" style="margin-top:16px">标签少而精，告警分好级 —— 报警器是叫你救火的，不是叫你失眠的</p>
  </div>
  <div class="cmd">下集预告：日志管理 —— Pod 一重启，日志去哪了？📹</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>
